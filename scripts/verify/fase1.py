"""Verificação da Fase 1: estrutura, dependências, testes e testes ponta a ponta."""

from __future__ import annotations

import json
import re
import tempfile
import time
from pathlib import Path

from common import ROOT, Report, Service, all_json_lines, free_port, http, output, run, wait_until, which_container_cli

DON = ROOT / "donation-service"
NGO = ROOT / "ngo-service"
VOL = ROOT / "volunteer-service"

PG_IMAGE = "docker.io/library/postgres:16-alpine"
PG_CONTAINER = "solidarytech-verify-pg"

MIN_COVERAGE = {"donation-service": 60.0, "ngo-service": 80.0, "volunteer-service": 80.0}

AWS_TEST_ENV = {
    "AWS_ACCESS_KEY_ID": "test",
    "AWS_SECRET_ACCESS_KEY": "test",
    "AWS_REGION": "us-east-1",
    "AWS_DEFAULT_REGION": "us-east-1",
}


def version_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def static_checks(r: Report) -> None:
    r.header("Estrutura e documentação")

    required = [
        ".gitignore",
        ".editorconfig",
        "ruff.toml",
        "donation-service/.env.example",
        "ngo-service/.env.example",
        "volunteer-service/.env.example",
    ]
    missing = [f for f in required if not (ROOT / f).is_file()]
    r.check("Repositório", "Arquivos de higiene do repositório presentes", not missing, ", ".join(missing) or "6/6")

    tracked = output(run(["git", "ls-files"])).splitlines()
    env_files = [f for f in tracked if re.search(r"(^|/)\.env$", f)]
    r.check("Repositório", "Nenhum .env versionado no Git", not env_files, ", ".join(env_files) or "ok")
    ignored = run(["git", "check-ignore", "-q", "donation-service/.env"]).returncode == 0
    r.check("Repositório", ".env é ignorado pelo .gitignore", ignored)

    arch = ROOT / "docs/arquitetura/README.md"
    arch_text = arch.read_text() if arch.exists() else ""
    diagrams = arch_text.count("```mermaid")
    r.check(
        "Documentação",
        "Documento de arquitetura com diagramas (C4 + sequência)",
        diagrams >= 3,
        f"{diagrams} diagramas",
    )
    adrs = sorted((ROOT / "docs/arquitetura/adr").glob("[0-9][0-9][0-9][0-9]-*.md"))
    r.check("Documentação", "ADRs registradas (mínimo 7)", len(adrs) >= 7, f"{len(adrs)} ADRs")
    no_status = [
        a.name
        for a in adrs
        if not all(k in a.read_text() for k in ("Status:", "## Contexto", "## Decisão", "## Consequências"))
    ]
    r.check(
        "Documentação",
        "Toda ADR tem Status/Contexto/Decisão/Consequências",
        not no_status,
        ", ".join(no_status) or "ok",
    )

    readme = (ROOT / "README.md").read_text()
    sections = ["## Microsserviços", "## Executando localmente", "## Testes", "## Andamento"]
    missing_sec = [s for s in sections if s not in readme]
    r.check(
        "Documentação",
        "README com visão geral, execução local, testes e andamento",
        not missing_sec,
        ", ".join(missing_sec),
    )

    r.header("Migrações de banco")
    for svc, expected in (("donation-service", 3), ("ngo-service", 3)):
        files = sorted((ROOT / svc / "db/migrations").glob("*.sql"))
        r.check("Migrações", f"{svc}: migrações versionadas", len(files) >= expected, f"{len(files)} arquivos")
        r.check("Migrações", f"{svc}: init.sql manual removido", not (ROOT / svc / "db/init.sql").exists())
    don_sql = " ".join(p.read_text() for p in (DON / "db/migrations").glob("*.sql"))
    for needle, desc in [
        ("CHECK (amount > 0)", "constraint amount > 0"),
        ("donation_outbox", "tabela de outbox"),
        ("uq_donations_idempotency_key", "índice único de idempotência"),
        ("idx_donations_ngo_id_id", "índice para consultas por ONG"),
    ]:
        r.check("Migrações", f"donation-service: {desc}", needle in don_sql)

    r.header("Dependências atualizadas")
    gomod = (DON / "go.mod").read_text()
    go_ver = re.search(r"^go (\S+)", gomod, re.M)
    r.check(
        "Dependências",
        "Go >= 1.25 no go.mod",
        bool(go_ver) and version_tuple(go_ver.group(1)) >= (1, 25),
        go_ver and go_ver.group(1),
    )
    r.check(
        "Dependências",
        "aws-sdk-go v1 removido (usa aws-sdk-go-v2)",
        "github.com/aws/aws-sdk-go " not in gomod and "aws-sdk-go-v2" in gomod,
    )
    r.check("Dependências", "pgx v5", "github.com/jackc/pgx/v5" in gomod)
    for svc in ("ngo-service", "volunteer-service"):
        reqs = dict(re.findall(r"^([a-z0-9_.-]+)==(\S+)", (ROOT / svc / "requirements.txt").read_text(), re.M | re.I))
        flask_ok = version_tuple(reqs.get("flask", "0")) >= (3,)
        guni_ok = version_tuple(reqs.get("gunicorn", "0")) >= (23,)
        r.check(
            "Dependências",
            f"{svc}: Flask >= 3 e gunicorn >= 23 (CVE-2024-1135/6827)",
            flask_ok and guni_ok,
            f"flask {reqs.get('flask')}, gunicorn {reqs.get('gunicorn')}",
        )

    r.header("Qualidade de código")
    unformatted = output(run(["gofmt", "-l", "."], cwd=DON)).strip()
    r.check("Qualidade", "donation-service: gofmt", not unformatted, unformatted or "ok")
    vet = run(["go", "vet", "./..."], cwd=DON)
    r.check("Qualidade", "donation-service: go vet", vet.returncode == 0, output(vet).strip()[:200])
    ruff = str(NGO / ".venv/bin/ruff")
    lint = run([ruff, "check", "ngo-service", "volunteer-service", "scripts"])
    r.check(
        "ngo",
        "Python: ruff check (inclui regras de segurança S/bandit)",
        lint.returncode == 0,
        output(lint).strip()[-200:],
    )
    fmt = run([ruff, "format", "--check", "ngo-service", "volunteer-service", "scripts"])
    r.check("Qualidade", "Python: ruff format", fmt.returncode == 0, output(fmt).strip()[-200:])


def security_checks(r: Report) -> None:
    r.header("Vulnerabilidades conhecidas (SCA)")
    gv = run(["go", "run", "golang.org/x/vuln/cmd/govulncheck@latest", "./..."], cwd=DON, timeout=600)
    text = output(gv)
    r.attach("govulncheck (donation-service)", text)
    if gv.returncode == 0:
        r.check(
            "Dependências", "donation-service: govulncheck sem vulnerabilidades alcançáveis", True, "0 vulnerabilidades"
        )
    elif gv.returncode == 3:
        found = len(set(re.findall(r"GO-\d{4}-\d+", text)))
        r.check(
            "Dependências",
            "donation-service: govulncheck sem vulnerabilidades alcançáveis",
            False,
            f"{found} vulnerabilidades",
        )
    else:
        r.warn("Dependências", "donation-service: govulncheck não executou", text.strip()[-150:])

    for svc in ("ngo-service", "volunteer-service"):
        pa = run(
            ["uvx", "pip-audit", "-r", "requirements.txt", "--progress-spinner", "off"], cwd=ROOT / svc, timeout=600
        )
        text = output(pa)
        r.attach(f"pip-audit ({svc})", text)
        if pa.returncode == 0:
            r.check("Dependências", f"{svc}: pip-audit sem vulnerabilidades", True, "0 vulnerabilidades")
        elif "Found" in text or re.search(r"(CVE|GHSA|PYSEC)-", text):
            vulns = len(set(re.findall(r"(?:CVE|GHSA|PYSEC)-[\w-]+", text)))
            r.check("Dependências", f"{svc}: pip-audit sem vulnerabilidades", False, f"{vulns} vulnerabilidades")
        else:
            r.warn("Dependências", f"{svc}: pip-audit não executou", text.strip()[-150:])


class Postgres:
    def __init__(self, cli: str):
        self.cli = cli
        self.port = free_port()

    def start(self) -> bool:
        run([self.cli, "rm", "-f", PG_CONTAINER])
        started = run(
            [
                self.cli,
                "run",
                "-d",
                "--name",
                PG_CONTAINER,
                "-e",
                "POSTGRES_PASSWORD=postgres",
                "-p",
                f"127.0.0.1:{self.port}:5432",
                PG_IMAGE,
            ],
            timeout=300,
        )
        if started.returncode != 0:
            print(output(started))
            return False
        return self.wait_ready()

    def wait_ready(self) -> bool:
        ok = wait_until(
            lambda: run([self.cli, "exec", PG_CONTAINER, "pg_isready", "-U", "postgres", "-q"]).returncode == 0, 60
        )
        # o pg_isready responde antes do init terminar, então confirma com uma query
        return bool(ok) and bool(wait_until(lambda: self.sql("postgres", "SELECT 1") == "1", 30))

    def sql(self, db: str, query: str) -> str:
        res = run([self.cli, "exec", PG_CONTAINER, "psql", "-U", "postgres", "-d", db, "-tAc", query])
        return res.stdout.strip()

    def create_db(self, name: str) -> None:
        self.sql("postgres", f"CREATE DATABASE {name}")

    def url(self, db: str) -> str:
        return f"postgres://postgres:postgres@127.0.0.1:{self.port}/{db}?sslmode=disable"

    def stop(self) -> None:
        run([self.cli, "stop", "-t", "2", PG_CONTAINER])

    def resume(self) -> bool:
        run([self.cli, "start", PG_CONTAINER])
        return self.wait_ready()

    def remove(self) -> None:
        run([self.cli, "rm", "-f", PG_CONTAINER])


def ensure_venv(svc_dir: Path, extra: list[str] | None = None) -> bool:
    py = svc_dir / ".venv/bin/python"
    if not py.exists() and run(["uv", "venv", "-q", "--python", "3.13", ".venv"], cwd=svc_dir).returncode != 0:
        return False
    pkgs = ["-r", "requirements-dev.txt", *(extra or [])]
    return run(["uv", "pip", "install", "-q", "--python", str(py), *pkgs], cwd=svc_dir).returncode == 0


def test_suites(r: Report, pg: Postgres) -> None:
    r.header("Testes automatizados (unitários + integração)")
    pg.create_db("donation_test")
    pg.create_db("ngo_test")

    prof = Path(tempfile.gettempdir()) / "verify-fase1-cover.out"
    go = run(
        ["go", "test", "-race", "-count=1", "-p", "1", "-v", f"-coverprofile={prof}", "./..."],
        cwd=DON,
        env={"TEST_DATABASE_URL": pg.url("donation_test")},
    )
    text = output(go)
    r.attach("go test (donation-service)", text)
    passed = len(re.findall(r"^--- PASS", text, re.M))
    skipped = len(re.findall(r"^--- SKIP", text, re.M))
    r.check("Testes", "donation-service: testes passam (com -race)", go.returncode == 0, f"{passed} testes")
    r.check(
        "Testes",
        "donation-service: testes de integração com PostgreSQL executados (não pulados)",
        skipped == 0,
        f"{skipped} pulados",
    )
    cov = re.search(
        r"total:\s+\(statements\)\s+([\d.]+)%", output(run(["go", "tool", "cover", f"-func={prof}"], cwd=DON))
    )
    pct = float(cov.group(1)) if cov else 0.0
    r.check(
        "Testes",
        f"donation-service: cobertura >= {MIN_COVERAGE['donation-service']:.0f}%",
        pct >= MIN_COVERAGE["donation-service"],
        f"{pct:.1f}%",
    )

    for svc, svc_dir, env in (
        ("ngo-service", NGO, {"TEST_DATABASE_URL": pg.url("ngo_test")}),
        ("volunteer-service", VOL, {}),
    ):
        py = run([str(svc_dir / ".venv/bin/pytest"), "-rs", "--cov=.", "--cov-report=term"], cwd=svc_dir, env=env)
        text = output(py)
        r.attach(f"pytest ({svc})", text)
        counts = re.search(r"(\d+) passed", text)
        skipped = re.search(r"(\d+) skipped", text)
        r.check("Testes", f"{svc}: testes passam", py.returncode == 0, f"{counts.group(1) if counts else 0} testes")
        if svc == "ngo-service":
            r.check(
                "Testes",
                f"{svc}: testes de integração com PostgreSQL executados",
                not skipped,
                f"{skipped.group(1) if skipped else 0} pulados",
            )
        cov = re.search(r"^TOTAL\s+.*?(\d+)%", text, re.M)
        pct = float(cov.group(1)) if cov else 0.0
        r.check("Testes", f"{svc}: cobertura >= {MIN_COVERAGE[svc]:.0f}%", pct >= MIN_COVERAGE[svc], f"{pct:.0f}%")


class Moto:
    # emulador local de SQS e DynamoDB

    def __init__(self, log_dir: Path):
        self.port = free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        self.svc = Service("moto", [str(VOL / ".venv/bin/moto_server"), "-p", str(self.port)], VOL, {}, log_dir)

    def aws(self, code: str) -> str:
        res = run([str(VOL / ".venv/bin/python"), "-c", code], env={**AWS_TEST_ENV, "AWS_ENDPOINT_URL": self.url})
        if res.returncode != 0:
            raise RuntimeError(output(res))
        return res.stdout.strip()

    def setup(self) -> str:
        wait_until(lambda: http("GET", self.url + "/moto-api/").status == 200, 30)
        return self.aws(
            "import boto3\n"
            "d = boto3.client('dynamodb')\n"
            "d.create_table(TableName='SolidaryTechVolunteers', BillingMode='PAY_PER_REQUEST',\n"
            "  AttributeDefinitions=[{'AttributeName':'volunteer_id','AttributeType':'S'},{'AttributeName':'ngo_id','AttributeType':'N'}],\n"  # noqa: E501
            "  KeySchema=[{'AttributeName':'volunteer_id','KeyType':'HASH'}],\n"
            "  GlobalSecondaryIndexes=[{'IndexName':'ngo_id-index','KeySchema':[{'AttributeName':'ngo_id','KeyType':'HASH'}],'Projection':{'ProjectionType':'ALL'}}])\n"  # noqa: E501
            "print(boto3.client('sqs').create_queue(QueueName='solidary-donations')['QueueUrl'])"
        )

    def receive(self, queue_url: str) -> list[dict]:
        out = self.aws(
            "import boto3, json\n"
            f"m = boto3.client('sqs').receive_message(QueueUrl='{queue_url}', MaxNumberOfMessages=10,\n"
            "    MessageAttributeNames=['All'], WaitTimeSeconds=1).get('Messages', [])\n"
            "print(json.dumps([{'body': x['Body'], 'attrs': {k: v.get('StringValue') for k, v in x.get('MessageAttributes', {}).items()}} for x in m]))"  # noqa: E501
        )
        return json.loads(out or "[]")


def e2e_donation(r: Report, pg: Postgres, moto: Moto, queue_url: str, log_dir: Path, binary: Path) -> Service:
    db = "donation_e2e"
    pg.create_db(db)
    base_env = {"DATABASE_URL": pg.url(db), "OUTBOX_POLL_INTERVAL": "200ms", "AWS_SQS_URL": "", "AWS_REGION": ""}

    r.header("donation-service ponta a ponta")
    mig = run([str(binary), "migrate"], env=base_env)
    applied = pg.sql(db, "SELECT count(*) FROM schema_migrations")
    r.check(
        "Migrações",
        "Comando `migrate` aplica as migrações",
        mig.returncode == 0 and applied == "3",
        f"{applied} versões",
    )
    run([str(binary), "migrate"], env=base_env)
    r.check(
        "Migrações",
        "Migrações são idempotentes (2ª execução não reaplica)",
        pg.sql(db, "SELECT count(*) FROM schema_migrations") == "3",
    )

    port = free_port()
    base = f"http://127.0.0.1:{port}"
    svc = Service("donation-A", [str(binary)], DON, {**base_env, "PORT": str(port)}, log_dir)
    up = wait_until(lambda: http("GET", base + "/health/live").status == 200, 20)
    r.check("donation", "Serviço sobe e responde /health/live", bool(up))
    r.check(
        "Health checks", "/health/ready = 200 com banco disponível", http("GET", base + "/health/ready").status == 200
    )
    r.check(
        "Health checks", "/health (compatibilidade com o original) = 200", http("GET", base + "/health").status == 200
    )

    payload = {"ngo_id": 1, "amount": 150.75, "donor_name": "Maria Verificação"}
    first = http("POST", base + "/donations", payload, {"Idempotency-Key": "verify-key-1"})
    ok_body = first.json or {}
    r.check(
        "donation",
        "POST /donations válido: 201 com id e status APPROVED",
        first.status == 201 and ok_body.get("status") == "APPROVED",
        f"HTTP {first.status}",
    )
    replay = http("POST", base + "/donations", payload, {"Idempotency-Key": "verify-key-1"})
    count = pg.sql(db, "SELECT count(*) FROM donations WHERE idempotency_key = 'verify-key-1'")
    r.check(
        "Idempotência",
        "Mesma Idempotency-Key: 200, mesma doação, 1 linha no banco",
        replay.status == 200 and (replay.json or {}).get("id") == ok_body.get("id") and count == "1",
        f"HTTP {replay.status}, {count} linha(s), Idempotent-Replayed={replay.headers.get('Idempotent-Replayed')}",
    )
    conflict = http("POST", base + "/donations", {**payload, "amount": 1}, {"Idempotency-Key": "verify-key-1"})
    r.check("Idempotência", "Mesma chave com payload diferente: 409", conflict.status == 409, f"HTTP {conflict.status}")

    invalid_cases = {
        "amount negativo": {"ngo_id": 1, "amount": -10, "donor_name": "x"},
        "amount zero": {"ngo_id": 1, "amount": 0, "donor_name": "x"},
        "amount com 3 casas": {"ngo_id": 1, "amount": 1.234, "donor_name": "x"},
        "donor_name vazio": {"ngo_id": 1, "amount": 10, "donor_name": "  "},
        "ngo_id ausente": {"amount": 10, "donor_name": "x"},
    }
    bad = {k: http("POST", base + "/donations", v).status for k, v in invalid_cases.items()}
    bad["JSON malformado"] = http("POST", base + "/donations", raw="{quebrado").status
    wrong = {k: v for k, v in bad.items() if v != 400}
    r.check(
        "Validação", "Payloads inválidos: 400 (nunca 500)", not wrong, f"{len(bad)} casos" if not wrong else str(wrong)
    )

    for i in range(4):
        http("POST", base + "/donations", {"ngo_id": 2, "amount": 10 + i, "donor_name": f"Doador {i}"})
    page = http("GET", base + "/donations?limit=2")
    cursor = page.headers.get("X-Next-Before-Id")
    page2 = http("GET", base + f"/donations?limit=2&before_id={cursor}") if cursor else None
    ids1 = [d["id"] for d in page.json or []]
    ids2 = [d["id"] for d in (page2.json if page2 else []) or []]
    r.check(
        "Paginação",
        "Paginação por cursor (limit + X-Next-Before-Id)",
        len(ids1) == 2 and len(ids2) == 2 and max(ids2) < min(ids1),
        f"página 1 {ids1}: página 2 {ids2}",
    )
    r.check("Paginação", "limit acima do máximo (101): 400", http("GET", base + "/donations?limit=101").status == 400)

    pending = wait_until(
        lambda: pg.sql(db, "SELECT count(*) FROM donation_outbox WHERE published_at IS NULL") == "0", 10
    )
    total = pg.sql(db, "SELECT count(*) FROM donation_outbox")
    r.check(
        "Outbox/SQS",
        "Cada doação gera 1 evento no outbox e o worker o processa",
        bool(pending) and total == "5",
        f"{total} eventos, 0 pendentes",
    )

    code = svc.stop()
    log = svc.log()
    r.check(
        "Shutdown",
        "Graceful shutdown no SIGTERM (exit 0 + log de finalização)",
        code == 0 and "donation-service finalizado" in log,
        f"exit {code}",
    )
    ok, detail = all_json_lines(log)
    r.check("Logs", "Logs estruturados: 100% das linhas em JSON", ok, detail)
    r.attach("log donation-service (instância A)", log)

    # SQS fora do ar
    r.header("Outbox: resiliência a falha do SQS")
    port_b = free_port()
    sqs_env = {**base_env, **AWS_TEST_ENV, "AWS_SQS_URL": queue_url, "PORT": str(port_b)}
    svc_b = Service(
        "donation-B-sqs-fora", [str(binary)], DON, {**sqs_env, "AWS_ENDPOINT_URL": "http://127.0.0.1:9"}, log_dir
    )
    wait_until(lambda: http("GET", f"http://127.0.0.1:{port_b}/health/live").status == 200, 20)
    created = http(
        "POST", f"http://127.0.0.1:{port_b}/donations", {"ngo_id": 3, "amount": 99.9, "donor_name": "Com SQS fora"}
    )
    don_id = int((created.json or {}).get("id") or 0)
    r.check(
        "Outbox/SQS",
        "Com SQS fora, a doação continua sendo aceita (201)",
        created.status == 201,
        f"HTTP {created.status}",
    )
    failed = wait_until(
        lambda: (
            pg.sql(
                db,
                f"SELECT attempts > 0 AND published_at IS NULL AND last_error IS NOT NULL FROM donation_outbox WHERE donation_id = {don_id}",  # noqa: E501
            )
            == "t"
        ),
        20,
    )
    attempts = pg.sql(db, f"SELECT attempts FROM donation_outbox WHERE donation_id = {don_id}")
    r.check(
        "Outbox/SQS",
        "Evento fica pendente no outbox com erro registrado e retry agendado",
        bool(failed),
        f"{attempts} tentativa(s)",
    )
    svc_b.stop()
    r.attach("log donation-service (instância B, SQS fora)", svc_b.log())

    # SQS de volta
    pg.sql(db, "UPDATE donation_outbox SET next_attempt_at = now() WHERE published_at IS NULL")  # pula o backoff
    port_c = free_port()
    svc_c = Service(
        "donation-C-sqs-ok", [str(binary)], DON, {**sqs_env, "PORT": str(port_c), "AWS_ENDPOINT_URL": moto.url}, log_dir
    )
    published = wait_until(
        lambda: pg.sql(db, f"SELECT published_at IS NOT NULL FROM donation_outbox WHERE donation_id = {don_id}") == "t",
        20,
    )
    msgs = wait_until(lambda: moto.receive(queue_url), 10) or []
    match = [m for m in msgs if json.loads(m["body"]).get("id") == don_id]
    r.check("Outbox/SQS", "SQS volta: evento pendente é publicado automaticamente", bool(published))
    r.check(
        "Outbox/SQS",
        "Mensagem na fila com o corpo original e atributos event_id/event_type",
        bool(match)
        and match[0]["attrs"].get("event_type") == "DonationCreated"
        and bool(match[0]["attrs"].get("event_id")),
        f"{len(msgs)} mensagem(ns) recebida(s)",
    )
    svc_c.base = f"http://127.0.0.1:{port_c}"
    return svc_c


def e2e_ngo(r: Report, pg: Postgres, log_dir: Path) -> Service:
    db = "ngo_e2e"
    pg.create_db(db)
    env = {"DATABASE_URL": pg.url(db)}
    r.header("ngo-service ponta a ponta")
    mig = run([str(NGO / ".venv/bin/python"), "migrate.py"], cwd=NGO, env=env)
    r.check(
        "Migrações",
        "migrate.py aplica migrações (inclui seed idempotente)",
        mig.returncode == 0 and pg.sql(db, "SELECT count(*) FROM ngos") == "2",
    )
    run([str(NGO / ".venv/bin/python"), "migrate.py"], cwd=NGO, env=env)
    r.check("Migrações", "2ª execução não duplica o seed", pg.sql(db, "SELECT count(*) FROM ngos") == "2")

    port = free_port()
    base = f"http://127.0.0.1:{port}"
    svc = Service(
        "ngo",
        [str(NGO / ".venv/bin/gunicorn"), "-c", "gunicorn.conf.py", "app:app"],
        NGO,
        {**env, "PORT": str(port)},
        log_dir,
    )
    svc.base = base
    r.check(
        "ngo",
        "gunicorn sobe e /health/ready = 200",
        bool(wait_until(lambda: http("GET", base + "/health/ready").status == 200, 20)),
    )

    created = http(
        "POST", base + "/ngos", {"name": " Teto ", "email": "Contato@Teto.org", "cause": "Moradia", "city": "SP"}
    )
    body = created.json or {}
    r.check(
        "ngo",
        "POST /ngos: 201 com campos normalizados (trim, e-mail minúsculo)",
        created.status == 201 and body.get("name") == "Teto" and body.get("email") == "contato@teto.org",
        f"HTTP {created.status}",
    )
    r.check(
        "ngo",
        "Datas em ISO 8601",
        bool(re.match(r"\d{4}-\d{2}-\d{2}T", str(body.get("created_at")))),
        str(body.get("created_at")),
    )
    dup = http("POST", base + "/ngos", {"name": "Teto", "email": "CONTATO@teto.org", "cause": "Moradia", "city": "SP"})
    r.check("Validação", "E-mail duplicado (case-insensitive): 409", dup.status == 409, f"HTTP {dup.status}")
    bad = [
        http("POST", base + "/ngos", {"name": "", "email": "x", "cause": 1, "city": "y" * 101}).status,
        http("POST", base + "/ngos", raw="nada").status,
        http("POST", base + "/ngos", [1]).status,
    ]
    r.check("Validação", "Payloads inválidos: 400 (nunca 500)", bad == [400, 400, 400], str(bad))
    page = http("GET", base + "/ngos?limit=2&offset=1")
    r.check("Paginação", "Paginação limit/offset", page.status == 200 and len(page.json or []) == 2)
    r.check("Paginação", "limit fora do intervalo: 400", http("GET", base + "/ngos?limit=0").status == 400)
    r.check(
        "ngo",
        "GET /ngos/{id}: 200 e inexistente: 404",
        http("GET", base + "/ngos/1").status == 200 and http("GET", base + "/ngos/999").status == 404,
    )
    r.check(
        "ngo",
        "Rota/método inexistente: erro JSON",
        (http("DELETE", base + "/ngos").json or {}).get("error") is not None,
    )
    return svc


def e2e_volunteer(r: Report, moto: Moto, log_dir: Path) -> None:
    r.header("volunteer-service ponta a ponta (DynamoDB emulado)")
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    env = {
        **AWS_TEST_ENV,
        "AWS_ENDPOINT_URL": moto.url,
        "AWS_DYNAMODB_TABLE": "SolidaryTechVolunteers",
        "PORT": str(port),
    }
    svc = Service(
        "volunteer", [str(VOL / ".venv/bin/gunicorn"), "-c", "gunicorn.conf.py", "app:app"], VOL, env, log_dir
    )
    try:
        r.check(
            "volunteer",
            "gunicorn sobe e /health/ready = 200 (DescribeTable)",
            bool(wait_until(lambda: http("GET", base + "/health/ready").status == 200, 20)),
        )
        created = http("POST", base + "/volunteers", {"name": "Ana", "email": "Ana@Mail.com", "ngo_id": 1})
        r.check("volunteer", "POST /volunteers: 201", created.status == 201, f"HTTP {created.status}")
        dup = http("POST", base + "/volunteers", {"name": "Ana", "email": "ana@mail.com", "ngo_id": "1"})
        r.check(
            "Duplicidade",
            "Mesmo e-mail na mesma ONG: 409 (PutItem condicional)",
            dup.status == 409,
            f"HTTP {dup.status}",
        )
        bad = {
            v: http("POST", base + "/volunteers", {"name": "A", "email": "a@b.co", "ngo_id": v}).status
            for v in ("abc", -1, 0, True)
        }
        r.check("Validação", "ngo_id inválido: 400 (antes era 500)", set(bad.values()) == {400}, str(bad))
        for i in range(4):
            http("POST", base + "/volunteers", {"name": f"V{i}", "email": f"v{i}@mail.com", "ngo_id": 7})
        http("POST", base + "/volunteers", {"name": "Outra", "email": "o@mail.com", "ngo_id": 8})
        p1 = http("GET", base + "/volunteers/7?limit=3")
        token = p1.headers.get("X-Next-Page-Token")
        p2 = http("GET", base + f"/volunteers/7?limit=3&page_token={token}") if token else None
        all_items = (p1.json or []) + ((p2.json or []) if p2 else [])
        r.check(
            "DynamoDB",
            "Consulta por ONG via GSI com paginação (page_token)",
            len(all_items) == 4 and {v["ngo_id"] for v in all_items} == {7},
            f"{len(p1.json or [])} + {len((p2.json if p2 else []) or [])} itens",
        )
        r.check(
            "DynamoDB",
            "ngo_id numérico retornado como inteiro (sem Decimal)",
            all(isinstance(v["ngo_id"], int) for v in all_items),
        )
        r.check("DynamoDB", "page_token inválido: 400", http("GET", base + "/volunteers/7?page_token=@@").status == 400)
        code = svc.stop()
        r.check("volunteer", "Graceful shutdown no SIGTERM (exit 0)", code == 0, f"exit {code}")
        ok, detail = all_json_lines(svc.log())
        r.check("Logs", "Logs estruturados: 100% das linhas em JSON (app + gunicorn)", ok, detail)
    finally:
        svc.stop()


def e2e_database_outage(r: Report, pg: Postgres, donation: Service, ngo: Service) -> None:
    r.header("Queda e retorno do banco (readiness e auto-recuperação)")
    pg.stop()
    don_ready = wait_until(lambda: http("GET", donation.base + "/health/ready").status == 503, 15)
    ngo_ready = wait_until(lambda: http("GET", ngo.base + "/health/ready").status == 503, 15)
    r.check("Health checks", "Banco fora: donation /health/ready = 503", bool(don_ready))
    r.check("Health checks", "Banco fora: ngo /health/ready = 503", bool(ngo_ready))
    live = [http("GET", donation.base + "/health/live").status, http("GET", ngo.base + "/health/live").status]
    r.check(
        "Health checks",
        "Banco fora: /health/live continua 200 (sem restart desnecessário)",
        live == [200, 200],
        str(live),
    )
    err = http("POST", donation.base + "/donations", {"ngo_id": 1, "amount": 1, "donor_name": "x"})
    r.check(
        "donation",
        "Banco fora: erro 500 genérico, sem vazar detalhes",
        err.status == 500 and err.json == {"error": "Erro interno"},
        f"HTTP {err.status}",
    )

    r.check("Health checks", "Banco reinicia", pg.resume())
    don_back = wait_until(lambda: http("GET", donation.base + "/health/ready").status == 200, 30)
    ngo_back = wait_until(lambda: http("GET", ngo.base + "/health/ready").status == 200, 30)
    r.check(
        "Resiliência",
        "Banco volta: serviços se recuperam sozinhos (ready = 200, sem restart)",
        bool(don_back) and bool(ngo_back),
    )
    ok = http("POST", donation.base + "/donations", {"ngo_id": 1, "amount": 5, "donor_name": "Após recuperação"})
    r.check("Resiliência", "Doações voltam a ser aceitas após a recuperação", ok.status == 201, f"HTTP {ok.status}")


def main(quick: bool = False) -> int:
    r = Report("fase1", "Fase 1: Cultura DevOps, Cloud e Arquitetura")
    print("\033[1m[Fase 1] Verificação: Cultura DevOps, Cloud e Arquitetura\033[0m")

    r.header("Pré-requisitos")
    cli = which_container_cli()
    r.check("Ambiente", "Docker ou Podman disponível", bool(cli), cli or "instale docker ou podman")
    envs_ok = ensure_venv(NGO) and ensure_venv(VOL, ["moto[server]"])
    r.check("Ambiente", "Ambientes Python (uv) prontos", envs_ok)
    if not cli or not envs_ok:
        return r.summary()

    static_checks(r)
    if quick:
        r.warn("Ambiente", "Modo --quick: segurança, testes e ponta a ponta não executados")
        return r.summary(persist=False)
    security_checks(r)

    log_dir = Path(tempfile.mkdtemp(prefix="verify-fase1-"))
    binary = log_dir / "donation-service"
    pg = Postgres(cli)
    moto = Moto(log_dir)
    services: list[Service] = [moto.svc]
    try:
        r.header("Infra de teste")
        r.check("Ambiente", f"PostgreSQL 16 descartável ({cli})", pg.start(), f"porta {pg.port}")
        queue_url = moto.setup()
        r.check("Ambiente", "Emulador AWS (moto: SQS + DynamoDB com GSI)", bool(queue_url), moto.url)
        build = run(["go", "build", "-o", str(binary), "."], cwd=DON)
        r.check("donation", "donation-service compila", build.returncode == 0, output(build).strip()[:200])

        test_suites(r, pg)
        donation = e2e_donation(r, pg, moto, queue_url, log_dir, binary)
        ngo = e2e_ngo(r, pg, log_dir)
        services += [donation, ngo]
        e2e_volunteer(r, moto, log_dir)
        e2e_database_outage(r, pg, donation, ngo)
    finally:
        for s in services:
            s.stop()
        pg.remove()
    print(f"\033[2mLogs dos serviços: {log_dir}\033[0m")
    time.sleep(0)
    return r.summary()
