"""Verificação da Fase 4: instrumentação, stack de observabilidade, alertas e self-healing.

As checagens estáticas não dependem de nada no ar. As de ponta a ponta usam o cluster kind com a
stack instalada (make kind-up e make kind-obs) e ficam como aviso se ele não estiver no ar.
"""

from __future__ import annotations

import base64
import json
import os
import re
import socket
import subprocess
import time
import urllib.parse
import uuid
from contextlib import contextmanager
from pathlib import Path

import yaml
from common import ROOT, Report, http, output, run, wait_until

OBS = ROOT / "gitops" / "observability"
APPS = ROOT / "gitops" / "argocd" / "primary" / "observability.yaml"
SERVICES = ["ngo-service", "donation-service", "volunteer-service"]
ALERT_TIMEOUT = 300
DENY_POSTGRES = """
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: verify-postgres-fora
  namespace: solidarytech-deps
spec:
  podSelector:
    matchLabels:
      app: postgres
  policyTypes: [Ingress]
"""


def kustomize(path: Path) -> list[dict]:
    proc = run(["kubectl", "kustomize", str(path)])
    if proc.returncode != 0:
        raise RuntimeError(output(proc))
    return [d for d in yaml.safe_load_all(proc.stdout) if d]


def rules(docs: list[dict]) -> list[dict]:
    return [rule for d in docs if d["kind"] == "PrometheusRule" for g in d["spec"]["groups"] for rule in g["rules"]]


def static_checks(r: Report) -> None:
    r.header("Instrumentação")
    go = (ROOT / "donation-service" / "go.mod").read_text()
    for dep in [
        "go.opentelemetry.io/otel/sdk",
        "go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp",
        "github.com/XSAM/otelsql",
        "go.opentelemetry.io/contrib/bridges/otelslog",
    ]:
        r.check("Traces", f"donation-service usa {dep.rsplit('/', 1)[-1]}", dep in go)
    for svc, lib in [("ngo-service", "psycopg2"), ("volunteer-service", "botocore")]:
        req = (ROOT / svc / "requirements.txt").read_text()
        r.check(
            "Traces",
            f"{svc}: SDK, Flask e {lib} instrumentados",
            all(
                p in req
                for p in [
                    "opentelemetry-sdk",
                    "opentelemetry-instrumentation-flask",
                    f"opentelemetry-instrumentation-{lib}",
                ]
            ),
        )
    outbox = (ROOT / "donation-service" / "db" / "migrations" / "004_outbox_trace_context.sql").exists()
    r.check("Traces", "outbox guarda o contexto do trace para o worker continuar", outbox)
    sqs = (ROOT / "donation-service" / "sqs.go").read_text()
    r.check("Traces", "traceparent vai nos atributos da mensagem do SQS", "propagation" in sqs or "Inject" in sqs)
    for svc in ["ngo-service", "volunteer-service"]:
        text = (ROOT / svc / "logging_setup.py").read_text()
        r.check("Logs", f"{svc}: logs com trace_id", "TraceContextFilter" in text)
    r.check(
        "Logs",
        "donation-service: logs com trace_id",
        "trace_id" in (ROOT / "donation-service" / "telemetry.go").read_text(),
    )

    r.header("Stack no GitOps")
    apps = [d for d in yaml.safe_load_all(APPS.read_text()) if d]
    names = {a["metadata"]["name"] for a in apps}
    for app in [
        "kube-prometheus-stack",
        "loki",
        "tempo",
        "otel-collector",
        "cloudwatch-exporter",
        "observability-config",
    ]:
        r.check("ArgoCD", f"Application {app}", app in names)
    pinned = all(
        re.fullmatch(r"\d+\.\d+\.\d+", s.get("targetRevision", ""))
        for a in apps
        for s in a["spec"].get("sources", [])
        if "chart" in s
    )
    r.check("ArgoCD", "charts com versão fixa", pinned)
    kustomization = (ROOT / "gitops" / "argocd" / "primary" / "kustomization.yaml").read_text()
    r.check("ArgoCD", "app-of-apps inclui a observabilidade", "observability.yaml" in kustomization)
    argocd_tf = (ROOT / "terraform" / "modules" / "argocd" / "main.tf").read_text()
    r.check("ArgoCD", "projeto observability separado do projeto dos serviços", "observability = {" in argocd_tf)

    collector = yaml.safe_load((OBS / "values" / "otel-collector-newrelic.yaml").read_text())
    exporters = collector["config"]["exporters"]
    r.check(
        "New Relic",
        "coletor de produção exporta para o New Relic por OTLP",
        any("nr-data.net" in str(e.get("endpoint", "")) for e in exporters.values()),
    )
    r.check(
        "New Relic",
        "license key vem de Secret, não do Git",
        "NEW_RELIC_LICENSE_KEY" in json.dumps(collector) and "secretKeyRef" in json.dumps(collector),
    )

    r.header("Dashboards e alertas")
    try:
        docs = kustomize(OBS / "config" / "overlays" / "production")
        local = kustomize(OBS / "config" / "overlays" / "local")
    except RuntimeError as exc:
        r.check("Kustomize", "overlays de observabilidade renderizam", False, str(exc)[:200])
        return
    r.check("Kustomize", "overlays local e production renderizam", True, f"{len(docs)} e {len(local)} objetos")
    board = next((d for d in docs if d["metadata"]["name"] == "dashboard-solidarytech"), None)
    if r.check(
        "Dashboard",
        "dashboard versionado e carregado pelo sidecar do Grafana",
        board is not None and board["metadata"]["labels"].get("grafana_dashboard") == "1",
    ):
        dash = json.loads(next(iter(board["data"].values())))
        exprs = " ".join(t["expr"] for p in dash["panels"] for t in p.get("targets", []))
        for metric in [
            "http_server_request_duration_seconds",
            "donations_created_total",
            "outbox_pending",
            "kube_deployment_status_replicas_available",
            "aws_sqs_",
        ]:
            r.check("Dashboard", f"painel com {metric}", metric in exprs)

    all_rules = rules(docs)
    r.check("Alertas", "regras de alerta definidas", len(all_rules) >= 8, f"{len(all_rules)} regras")
    missing = []
    for rule in all_rules:
        url = rule.get("annotations", {}).get("runbook_url", "")
        name = url.rsplit("/", 1)[-1]
        if not (ROOT / "docs" / "runbooks" / name).exists():
            missing.append(rule["alert"])
    r.check("Alertas", "todo alerta aponta para um runbook que existe", not missing, ", ".join(missing))
    r.check(
        "Alertas",
        "ao menos um alerta dispara o self-healing",
        any(rule.get("labels", {}).get("remediation") == "restart" for rule in all_rules),
    )

    kps = yaml.safe_load((OBS / "values" / "kube-prometheus-stack.yaml").read_text())
    am = kps["alertmanager"]["config"]
    receivers = {rc["name"]: rc for rc in am["receivers"]}
    r.check(
        "Alertas",
        "Alertmanager entrega no canal (Discord) com URL vinda de Secret",
        any("webhook_url_file" in json.dumps(rc.get("discord_configs", [])) for rc in receivers.values()),
    )
    r.check(
        "Alertas",
        "restart suprimido quando as réplicas já estão indisponíveis",
        any("SolidaryTechReplicasIndisponiveis" in json.dumps(i) for i in am.get("inhibit_rules", [])),
    )

    r.header("Self-healing")
    roles = [
        d
        for d in kustomize(ROOT / "gitops" / "apps" / "platform" / "overlays" / "production")
        if d["kind"] == "Role" and d["metadata"]["name"] == "self-healing-rollout-restart"
    ]
    if r.check("RBAC", "Role do self-healing no namespace dos serviços", bool(roles)):
        rule = roles[0]["rules"]
        verbs = {v for x in rule for v in x["verbs"]}
        names_ok = all(set(x.get("resourceNames", [])) <= set(SERVICES) and x.get("resourceNames") for x in rule)
        r.check(
            "RBAC",
            "permissão mínima: get e patch só nos três Deployments",
            verbs <= {"get", "patch"} and names_ok,
            ", ".join(sorted(verbs)),
        )
    proc = run(
        [
            "uv",
            "run",
            "-q",
            "--no-project",
            "--with",
            "pytest",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            str(OBS / "config" / "base" / "self-healing"),
        ]
    )
    r.check(
        "Testes",
        "testes do self-healing",
        proc.returncode == 0,
        output(proc).strip().splitlines()[-1:][0] if output(proc).strip() else "",
    )


@contextmanager
def port_forward(namespace: str, target: str, port: int):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        local = s.getsockname()[1]
    proc = subprocess.Popen(
        ["kubectl", "-n", namespace, "port-forward", target, f"{local}:{port}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:

        def ready():
            with socket.socket() as s:
                return s.connect_ex(("127.0.0.1", local)) == 0

        wait_until(ready, timeout=20)
        yield f"http://127.0.0.1:{local}"
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def kubectl(*args: str, timeout: int = 120):
    return run(["kubectl", *args], timeout=timeout)


def stack_up() -> bool:
    proc = kubectl("-n", "observability", "get", "deploy", "self-healing", "-o", "name")
    return proc.returncode == 0


def prom_query(base: str, query: str) -> list:
    resp = http("GET", f"{base}/api/v1/query?{urllib.parse.urlencode({'query': query})}")
    return resp.json.get("data", {}).get("result", []) if resp.status == 200 else []


def end_to_end(r: Report) -> None:
    r.header("Ponta a ponta no kind")
    if not stack_up():
        r.warn("kind", "cluster kind com a observabilidade fora do ar", "rode make kind-up e make kind-obs")
        return

    ok = kubectl("-n", "observability", "wait", "--for=condition=Ready", "pod", "--all", "--timeout=180s")
    r.check("Stack", "pods da observabilidade prontos", ok.returncode == 0, output(ok).strip()[-200:])
    r.attach("Pods da observabilidade", output(kubectl("-n", "observability", "get", "pods")))

    key = f"verify-{uuid.uuid4()}"
    with (
        port_forward("solidarytech", "svc/ngo-service", 80) as ngo,
        port_forward("solidarytech", "svc/donation-service", 80) as don,
    ):
        resp = http(
            "POST",
            f"{ngo}/ngos",
            {"name": "ONG Verificação", "email": f"{key}@example.org", "cause": "Educação", "city": "São Paulo"},
        )
        r.check("Fluxo", "ONG cadastrada no cluster", resp.status == 201, f"HTTP {resp.status}")
        ngo_id = resp.json.get("id") if resp.status == 201 else None
        resp = http(
            "POST",
            f"{don}/donations",
            {"ngo_id": ngo_id or 1, "donor_name": "Verificação", "amount": 42.5},
            headers={"Idempotency-Key": key},
        )
        r.check("Fluxo", "doação criada no cluster", resp.status == 201, f"HTTP {resp.status}")

    with port_forward("observability", "svc/tempo", 3200) as tempo:

        def find_trace():
            q = urllib.parse.urlencode(
                {
                    "q": '{resource.service.name="donation-service" && name="POST /donations"}',
                    "limit": 20,
                    "start": int(time.time()) - 600,
                    "end": int(time.time()) + 60,
                }
            )
            res = http("GET", f"{tempo}/api/search?{q}")
            traces = res.json.get("traces", []) if res.status == 200 else []
            for t in traces:
                full = http("GET", f"{tempo}/api/traces/{t['traceID']}")
                if full.status != 200:
                    continue
                spans = [
                    s
                    for b in full.json.get("batches", [])
                    for ss in b.get("scopeSpans", [])
                    for s in ss.get("spans", [])
                ]
                names = {s["name"] for s in spans}
                if "send DonationCreated" in names:
                    return t["traceID"], sorted(names)
            return None

        found = wait_until(find_trace, timeout=90, interval=5)
        if r.check(
            "Traces",
            "doação vira um único trace: HTTP, PostgreSQL e publicação no SQS",
            bool(found),
            ", ".join(found[1])[:200] if found else "",
        ):
            trace_id = found[0]
            r.attach("Spans do trace da doação", "\n".join(found[1]))

    if found:
        with port_forward("observability", "svc/loki", 3100) as loki:

            def logs_for_trace():
                q = urllib.parse.urlencode(
                    {
                        "query": f'{{service_name="donation-service"}} | trace_id="{trace_id}"',
                        "start": int((time.time() - 900) * 1e9),
                        "limit": 20,
                    }
                )
                res = http("GET", f"{loki}/loki/api/v1/query_range?{q}")
                streams = res.json.get("data", {}).get("result", []) if res.status == 200 else []
                return [v[1] for s in streams for v in s["values"]] or None

            lines = wait_until(logs_for_trace, timeout=90, interval=5)
            r.check("Logs", "log da doação no Loki com o mesmo trace_id", bool(lines), (lines or [""])[0][:160])

    with port_forward("observability", "svc/kps-prometheus", 9090) as prom:
        for metric in [
            "http_server_request_duration_seconds_count",
            "donations_created_total",
            "outbox_pending",
            "ngos_created_total",
        ]:
            res = wait_until(lambda m=metric: prom_query(prom, m) or None, timeout=60, interval=5)
            r.check("Métricas", f"{metric} no Prometheus", bool(res))
        rules_res = http("GET", f"{prom}/api/v1/rules")
        groups = [g["name"] for g in rules_res.json["data"]["groups"]] if rules_res.status == 200 else []
        r.check(
            "Alertas",
            "regras da SolidaryTech carregadas no Prometheus",
            "solidarytech.servicos" in groups,
            ", ".join(g for g in groups if "solidarytech" in g),
        )

    db_outage(r)
    self_healing(r)


def db_outage(r: Report) -> None:
    deps = kubectl("-n", "solidarytech-deps", "get", "deploy", "postgres", "-o", "name")
    if deps.returncode != 0:
        r.warn("Incidente", "Postgres do kind não encontrado", output(deps).strip()[:120])
        return
    # Bloqueia o acesso ao banco em vez de derrubá-lo: o Postgres do kind usa emptyDir e voltaria vazio.
    # O restart do processo derruba as conexões abertas, que a NetworkPolicy não corta.
    start = time.time()
    subprocess.run(["kubectl", "apply", "-f", "-"], input=DENY_POSTGRES, text=True, capture_output=True, check=False)
    kubectl("-n", "solidarytech-deps", "exec", "deploy/postgres", "--", "kill", "-INT", "1")
    try:
        with port_forward("observability", "svc/kps-alertmanager", 9093) as am:

            def firing():
                res = http("GET", f"{am}/api/v2/alerts?active=true")
                alerts = res.json if res.status == 200 else []
                return [
                    a
                    for a in alerts
                    if a["labels"].get("alertname") == "SolidaryTechReplicasIndisponiveis"
                    and a["labels"].get("deployment") in ("ngo-service", "donation-service")
                ] or None

            alerts = wait_until(firing, timeout=ALERT_TIMEOUT, interval=10)
            elapsed = time.time() - start
            r.check(
                "Incidente",
                "banco fora dispara alerta no Alertmanager em menos de 5 minutos",
                bool(alerts),
                f"{elapsed:.0f}s" if alerts else f"sem alerta em {ALERT_TIMEOUT}s",
            )
            if alerts:
                r.attach("Alerta disparado com o banco fora", json.dumps(alerts[0]["labels"], indent=2))
                r.check("Incidente", "alerta traz o link do runbook", "runbook_url" in alerts[0].get("annotations", {}))
    finally:
        kubectl("-n", "solidarytech-deps", "delete", "networkpolicy", "verify-postgres-fora", "--ignore-not-found")
        kubectl("-n", "solidarytech-deps", "rollout", "status", "deploy", "postgres", "--timeout=120s")
        for svc in ["ngo-service", "donation-service"]:
            kubectl("-n", "solidarytech", "rollout", "status", "deploy", svc, "--timeout=180s")
    recovered = all(
        kubectl("-n", "solidarytech", "rollout", "status", "deploy", s, "--timeout=120s").returncode == 0
        for s in SERVICES
    )
    r.check("Incidente", "serviços voltam sozinhos quando o banco volta", recovered)


def self_healing(r: Report) -> None:
    # o cooldown fica em memória; reiniciar o self-healing permite rodar a verificação de novo em seguida
    kubectl("-n", "observability", "rollout", "restart", "deploy/self-healing")
    kubectl("-n", "observability", "rollout", "status", "deploy/self-healing", "--timeout=120s")
    token = kubectl("-n", "observability", "get", "secret", "self-healing-token", "-o", "jsonpath={.data.token}")
    if token.returncode != 0:
        r.check("Self-healing", "Secret do token existe", False)
        return
    secret = base64.b64decode(token.stdout).decode()
    before = kubectl(
        "-n",
        "solidarytech",
        "get",
        "deploy",
        "volunteer-service",
        "-o",
        "jsonpath={.spec.template.metadata.annotations}",
    ).stdout
    payload = {
        "status": "firing",
        "alerts": [
            {
                "status": "firing",
                "labels": {
                    "alertname": "SolidaryTechAltaTaxaDeErros",
                    "deployment": "volunteer-service",
                    "service": "volunteer-service",
                },
            }
        ],
    }
    with port_forward("observability", "svc/self-healing", 8080) as sh:
        denied = http("POST", f"{sh}/alert", payload)
        r.check("Self-healing", "recusa chamada sem token", denied.status in (401, 403), f"HTTP {denied.status}")
        resp = http("POST", f"{sh}/alert", payload, headers={"Authorization": f"Bearer {secret}"}, timeout=240)
        r.check(
            "Self-healing",
            "alerta com remediation=restart reinicia o Deployment",
            resp.status in (200, 202),
            f"HTTP {resp.status}",
        )
    after = wait_until(
        lambda: (lambda a: a if "restartedAt" in a and a != before else None)(
            kubectl(
                "-n",
                "solidarytech",
                "get",
                "deploy",
                "volunteer-service",
                "-o",
                "jsonpath={.spec.template.metadata.annotations}",
            ).stdout
        ),
        timeout=60,
        interval=3,
    )
    r.check("Self-healing", "rollout restart aplicado no volunteer-service", bool(after))
    logs = kubectl("-n", "observability", "logs", "deploy/self-healing", "--tail=20").stdout
    r.attach("Log do self-healing", logs)
    kubectl("-n", "solidarytech", "rollout", "status", "deploy", "volunteer-service", "--timeout=180s")


def main(quick: bool = False) -> int:
    r = Report("fase4", "Fase 4: observabilidade, APM e resposta a incidentes")
    static_checks(r)
    if not quick and not os.environ.get("VERIFY_SKIP_KIND"):
        end_to_end(r)
    return r.summary(persist=not quick)
