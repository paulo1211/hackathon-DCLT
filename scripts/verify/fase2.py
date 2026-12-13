"""Verificação da Fase 2: imagens, compose, manifestos Kubernetes e deploy num cluster kind."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import yaml
from common import ROOT, Report, free_port, http, output, run, wait_until, which_container_cli

SERVICES = {"ngo-service": 8081, "donation-service": 8082, "volunteer-service": 8083}
MAX_IMAGE_MB = {"ngo-service": 250, "donation-service": 30, "volunteer-service": 250}

TRIVY_IMAGE = "docker.io/aquasec/trivy:0.77.0"
KIND = ["go", "run", "sigs.k8s.io/kind@v0.33.0"]
KUBECONFORM = ["go", "run", "github.com/yannh/kubeconform/cmd/kubeconform@v0.8.0"]
KIND_CLUSTER = "solidarytech-verify"
COMPOSE_PROJECT = "solidarytech-verify"
QUEUE_URL = "http://moto:5000/123456789012/solidary-donations"


def image(svc: str) -> str:
    return f"localhost/solidarytech/{svc}:dev"


def kustomize(path: Path) -> list[dict]:
    proc = run(["kubectl", "kustomize", str(path)])
    if proc.returncode != 0:
        raise RuntimeError(output(proc))
    return [d for d in yaml.safe_load_all(proc.stdout) if d]


def find(docs: list[dict], kind: str, name: str | None = None) -> list[dict]:
    return [d for d in docs if d["kind"] == kind and (name is None or d["metadata"]["name"] == name)]


def static_checks(r: Report) -> None:
    r.header("Dockerfiles")
    for svc in SERVICES:
        dockerfile = ROOT / svc / "Dockerfile"
        ignore = ROOT / svc / ".dockerignore"
        if not r.check("Imagens", f"{svc}: Dockerfile e .dockerignore", dockerfile.exists() and ignore.exists()):
            continue
        text = dockerfile.read_text()
        stages = re.findall(r"^FROM\s+(\S+)", text, re.M)
        r.check("Imagens", f"{svc}: build multi-stage", len(stages) >= 2, " -> ".join(stages))
        r.check(
            "Imagens",
            f"{svc}: imagens base com versão fixa (sem latest)",
            all(":" in s and not s.endswith(":latest") for s in stages),
        )
        users = re.findall(r"^USER\s+(\S+)", text, re.M)
        r.check(
            "Imagens",
            f"{svc}: roda como usuário sem privilégios",
            bool(users) and users[-1].split(":")[0] not in ("0", "root"),
            users[-1] if users else "sem USER",
        )
        ignored = ignore.read_text()
        r.check(
            "Imagens",
            f"{svc}: .dockerignore deixa testes e .env fora da imagem",
            ignored.lstrip().startswith("*") or ("tests" in ignored and ".env" in ignored),
        )
    go_final = re.findall(r"^FROM\s+(\S+)", (ROOT / "donation-service/Dockerfile").read_text(), re.M)[-1]
    r.check("Imagens", "donation-service: imagem final distroless (sem shell)", "distroless" in go_final, go_final)

    r.header("Ambiente local (compose)")
    compose_file = ROOT / "compose.yaml"
    if r.check("Compose", "compose.yaml presente", compose_file.exists()):
        compose = yaml.safe_load(compose_file.read_text())["services"]
        expected = {"postgres", "moto", "aws-init", "ngo-migrate", "donation-migrate", *SERVICES}
        r.check(
            "Compose",
            "PostgreSQL, emulador AWS, migrações e os três serviços",
            expected <= set(compose),
            ", ".join(sorted(set(compose))),
        )
        r.check(
            "Compose",
            "Healthcheck em todos os serviços de longa duração",
            all("healthcheck" in compose[s] for s in ("postgres", "moto", *SERVICES)),
        )
        r.check(
            "Compose",
            "Serviços esperam as dependências (depends_on com condição)",
            all(
                any(isinstance(v, dict) and "condition" in v for v in compose[s].get("depends_on", {}).values())
                for s in SERVICES
            ),
        )
        r.check(
            "Compose",
            "Serviços com sistema de arquivos somente leitura e sem capabilities",
            all(compose[s].get("read_only") and compose[s].get("cap_drop") == ["ALL"] for s in SERVICES),
        )
    r.check("Compose", "Script de smoke test", os.access(ROOT / "scripts/smoke-test.sh", os.X_OK))

    r.header("Manifestos Kubernetes")
    overlays = sorted((ROOT / "gitops/apps").glob("*/overlays/*"))
    r.check(
        "Manifestos",
        "Overlays local e production para cada app",
        {f"{o.parent.parent.name}/{o.name}" for o in overlays}
        >= {f"{a}/{e}" for a in [*SERVICES, "platform"] for e in ("local", "production")},
        f"{len(overlays)} overlays",
    )
    built: dict[str, list[dict]] = {}
    for o in overlays:
        key = f"{o.parent.parent.name}/{o.name}"
        try:
            built[key] = kustomize(o)
        except RuntimeError as exc:
            r.check("Manifestos", f"kustomize build {key}", False, str(exc)[:200])
    r.check("Manifestos", "kustomize build de todos os overlays", len(built) == len(overlays))

    all_yaml = "\n---\n".join(run(["kubectl", "kustomize", str(o)]).stdout for o in [*overlays, ROOT / "local"])
    conform = subprocess.run(
        [*KUBECONFORM, "-strict", "-summary", "-kubernetes-version", "1.34.0", "-"],
        input=all_yaml,
        capture_output=True,
        text=True,
        cwd=ROOT,
        timeout=600,
    )
    r.check(
        "Manifestos",
        "kubeconform (schema estrito, Kubernetes 1.34)",
        conform.returncode == 0,
        output(conform).strip().splitlines()[-1][:160] if output(conform).strip() else "",
    )

    for svc in SERVICES:
        docs = built.get(f"{svc}/production", [])
        dep = find(docs, "Deployment", svc)
        if not r.check("Manifestos", f"{svc}: Deployment no overlay production", bool(dep)):
            continue
        spec = dep[0]["spec"]
        pod = spec["template"]["spec"]
        c = pod["containers"][0]
        csc = c.get("securityContext", {})
        psc = pod.get("securityContext", {})
        probes = {
            p: c.get(p, {}).get("httpGet", {}).get("path") for p in ("startupProbe", "livenessProbe", "readinessProbe")
        }
        r.check(
            "Probes",
            f"{svc}: startup, liveness (/health/live) e readiness (/health/ready)",
            probes
            == {"startupProbe": "/health/live", "livenessProbe": "/health/live", "readinessProbe": "/health/ready"},
            str(probes),
        )
        res = c.get("resources", {})
        r.check(
            "Recursos",
            f"{svc}: requests e limits de CPU e memória",
            all(k in res.get(t, {}) for t in ("requests", "limits") for k in ("cpu", "memory")),
            f"requests {res.get('requests')} limits {res.get('limits')}",
        )
        r.check(
            "Segurança",
            f"{svc}: runAsNonRoot, seccomp RuntimeDefault, sem token da API",
            psc.get("runAsNonRoot") is True
            and psc.get("seccompProfile", {}).get("type") == "RuntimeDefault"
            and pod.get("automountServiceAccountToken") is False,
        )
        r.check(
            "Segurança",
            f"{svc}: root somente leitura, sem escalada de privilégio, capabilities removidas",
            csc.get("readOnlyRootFilesystem") is True
            and csc.get("allowPrivilegeEscalation") is False
            and csc.get("capabilities", {}).get("drop") == ["ALL"],
        )
        ru = spec.get("strategy", {}).get("rollingUpdate", {})
        r.check(
            "Disponibilidade",
            f"{svc}: RollingUpdate sem indisponibilidade (maxUnavailable 0)",
            spec.get("strategy", {}).get("type") == "RollingUpdate" and ru.get("maxUnavailable") == 0,
        )
        keys = {t["topologyKey"] for t in pod.get("topologySpreadConstraints", [])}
        r.check(
            "Disponibilidade",
            f"{svc}: pods espalhados por zona e por nó",
            {"topology.kubernetes.io/zone", "kubernetes.io/hostname"} <= keys,
        )
        pre = c.get("lifecycle", {}).get("preStop", {})
        r.check(
            "Disponibilidade",
            f"{svc}: preStop e terminationGracePeriodSeconds para o graceful shutdown",
            bool(pre) and pod.get("terminationGracePeriodSeconds", 30) >= 25,
            f"grace {pod.get('terminationGracePeriodSeconds')}s",
        )
        hpa = find(docs, "HorizontalPodAutoscaler", svc)
        r.check(
            "Escalabilidade",
            f"{svc}: HPA por CPU com no mínimo 2 réplicas",
            bool(hpa) and hpa[0]["spec"]["minReplicas"] >= 2,
            f"{hpa[0]['spec']['minReplicas']}-{hpa[0]['spec']['maxReplicas']}" if hpa else "sem HPA",
        )
        r.check("Disponibilidade", f"{svc}: PodDisruptionBudget", bool(find(docs, "PodDisruptionBudget", svc)))
        netpol = find(docs, "NetworkPolicy", svc)
        r.check(
            "Rede",
            f"{svc}: NetworkPolicy de entrada e saída",
            bool(netpol) and set(netpol[0]["spec"].get("policyTypes", [])) == {"Ingress", "Egress"},
        )
        svc_doc = find(docs, "Service", svc)
        r.check(
            "Manifestos",
            f"{svc}: Service ClusterIP na porta 80",
            bool(svc_doc) and svc_doc[0]["spec"]["ports"][0]["port"] == 80,
        )
        r.check("Manifestos", f"{svc}: imagem de produção no ECR", ".dkr.ecr." in c["image"], c["image"])
        r.check("Segurança", f"{svc}: nenhum Secret versionado no overlay production", not find(docs, "Secret"))
        if svc != "volunteer-service":
            job = find(docs, "Job", f"{svc}-migrate")
            ann = job[0]["metadata"].get("annotations", {}) if job else {}
            r.check(
                "Migrações",
                f"{svc}: Job de migração como hook de Sync antes do Deployment",
                ann.get("argocd.argoproj.io/hook") == "Sync" and ann.get("argocd.argoproj.io/sync-wave") == "-1",
            )

    platform = built.get("platform/production", [])
    # na AWS o namespace é criado pelo Terraform; o overlay local traz o mesmo manifesto
    ns = find(built.get("platform/local", []), "Namespace", "solidarytech")
    r.check(
        "Segurança",
        "Namespace com Pod Security Admission restricted",
        bool(ns) and ns[0]["metadata"].get("labels", {}).get("pod-security.kubernetes.io/enforce") == "restricted",
    )
    deny = find(platform, "NetworkPolicy", "default-deny")
    r.check(
        "Rede",
        "NetworkPolicy default-deny no namespace",
        bool(deny) and deny[0]["spec"]["podSelector"] == {} and "ingress" not in deny[0]["spec"],
    )
    ingress = find(platform, "Ingress")
    paths = {
        p["path"]: p["backend"]["service"]["name"]
        for i in ingress
        for rule in i["spec"]["rules"]
        for p in rule["http"]["paths"]
    }
    r.check(
        "Exposição",
        "Ingress (ALB) com rotas para os três serviços",
        paths == {"/ngos": "ngo-service", "/donations": "donation-service", "/volunteers": "volunteer-service"},
        str(paths),
    )


def build_and_scan(r: Report, cli: str, work: Path) -> bool:
    r.header("Build e varredura das imagens")
    all_ok = True
    for svc in SERVICES:
        build = run([cli, "build", "-q", "-t", image(svc), "."], cwd=ROOT / svc, timeout=900)
        if not r.check("Imagens", f"{svc}: build", build.returncode == 0, output(build).strip()[-200:]):
            all_ok = False
            continue
        info = json.loads(run([cli, "image", "inspect", image(svc)]).stdout)[0]
        size_mb = info["Size"] / 1e6
        r.check(
            "Imagens", f"{svc}: tamanho até {MAX_IMAGE_MB[svc]} MB", size_mb <= MAX_IMAGE_MB[svc], f"{size_mb:.1f} MB"
        )
        user = info["Config"].get("User", "")
        r.check(
            "Imagens",
            f"{svc}: usuário da imagem não é root",
            user not in ("", "0", "root") and not user.startswith("0:"),
            user,
        )
    if not all_ok:
        return False

    cache = Path.home() / ".cache/trivy"
    cache.mkdir(parents=True, exist_ok=True)
    tars = work / "images"
    tars.mkdir(exist_ok=True)
    report = []
    for svc in SERVICES:
        tar = tars / f"{svc}.tar"
        tar.unlink(missing_ok=True)
        run([cli, "save", "-o", str(tar), image(svc)], timeout=300)
        scan = run(
            [
                cli,
                "run",
                "--rm",
                "-v",
                f"{cache}:/root/.cache/trivy:Z",
                "-v",
                f"{tars}:/img:ro,Z",
                TRIVY_IMAGE,
                "image",
                "--quiet",
                "--input",
                f"/img/{svc}.tar",
                "--severity",
                "HIGH,CRITICAL",
                "--ignore-unfixed",
                "--format",
                "json",
            ],
            timeout=900,
        )
        try:
            vulns = [
                f"{v['PkgName']} {v['VulnerabilityID']}"
                for res in json.loads(scan.stdout).get("Results", [])
                for v in res.get("Vulnerabilities") or []
            ]
            ok = scan.returncode == 0
        except json.JSONDecodeError:
            vulns, ok = [output(scan)[-200:]], False
        r.check(
            "Segurança",
            f"{svc}: Trivy sem HIGH/CRITICAL com correção disponível",
            ok and not vulns,
            "; ".join(sorted(set(vulns)))[:300] or "limpo",
        )
        report.append(f"{svc}: {len(vulns)} vulnerabilidades HIGH/CRITICAL corrigíveis")
    r.attach(f"Trivy ({TRIVY_IMAGE})", "\n".join(report))
    return True


def compose_cmd() -> list[str] | None:
    for cmd in (["docker", "compose"], ["podman", "compose"], ["uvx", "podman-compose"]):
        if run([*cmd, "version"], timeout=120).returncode == 0:
            return cmd
    return None


def compose_container(base: list[str], service: str) -> str:
    # podman-compose nomeia os contêineres projeto_serviço_1; o docker compose usa projeto-serviço-1
    if base[-1] == "podman-compose":
        return f"{COMPOSE_PROJECT}_{service}_1"
    return f"{COMPOSE_PROJECT}-{service}-1"


def compose_checks(r: Report, cli: str) -> None:
    r.header("Ambiente local com compose")
    base = compose_cmd()
    if not r.check("Compose", "Ferramenta de compose disponível", base is not None):
        return
    cmd = [*base, "-p", COMPOSE_PROJECT, "-f", str(ROOT / "compose.yaml")]
    busy = [p for p in SERVICES.values() if http("GET", f"http://127.0.0.1:{p}/health/live", timeout=1).status]
    if not r.check("Compose", "Portas 8081-8083 livres", not busy, f"em uso: {busy}" if busy else ""):
        return
    try:
        up = run([*cmd, "up", "-d"], timeout=600)
        r.check("Compose", "compose up", up.returncode == 0, output(up).strip()[-200:] if up.returncode else "")
        ready = wait_until(
            lambda: all(http("GET", f"http://127.0.0.1:{p}/health/ready").status == 200 for p in SERVICES.values()),
            120,
            2,
        )
        r.check("Compose", "Os três serviços ficam prontos (/health/ready)", bool(ready))
        smoke = run([str(ROOT / "scripts/smoke-test.sh")], timeout=120)
        r.check(
            "Compose",
            "Smoke test: ONG, doação idempotente e voluntário",
            smoke.returncode == 0,
            output(smoke).strip().splitlines()[-1] if output(smoke).strip() else "",
        )
        r.attach("Smoke test no compose", output(smoke))

        moto = compose_container(base, "moto")
        receive = (
            "import boto3, json\n"
            "q = boto3.client('sqs', endpoint_url='http://127.0.0.1:5000', region_name='us-east-1',"
            " aws_access_key_id='test', aws_secret_access_key='test')\n"
            f"m = q.receive_message(QueueUrl='{QUEUE_URL}', MaxNumberOfMessages=10,"
            " MessageAttributeNames=['All'], WaitTimeSeconds=5).get('Messages', [])\n"
            "print(json.dumps([x['MessageAttributes']['event_type']['StringValue'] for x in m]))\n"
        )
        msgs = wait_until(lambda: json.loads(run([cli, "exec", moto, "python", "-c", receive]).stdout or "[]"), 20, 1)
        r.check(
            "Compose",
            "Evento DonationCreated chega na fila SQS do emulador",
            bool(msgs) and "DonationCreated" in msgs,
            str(msgs),
        )
        ro = run(
            [
                cli,
                "inspect",
                "-f",
                "{{.HostConfig.ReadonlyRootfs}}",
                *(compose_container(base, s) for s in SERVICES),
            ]
        )
        r.check(
            "Compose",
            "Contêineres dos serviços com root somente leitura",
            ro.returncode == 0 and set(ro.stdout.split()) == {"true"},
            ro.stdout.strip().replace("\n", " "),
        )
    finally:
        run([*cmd, "down", "-v"], timeout=300)


class Kind:
    def __init__(self, cli: str, work: Path):
        self.cli = cli
        self.kubeconfig = work / "kubeconfig"
        self.env = {"KUBECONFIG": str(self.kubeconfig), "CLUSTER": KIND_CLUSTER, "ENGINE": cli}
        if cli == "podman":
            self.env["KIND_EXPERIMENTAL_PROVIDER"] = "podman"
        self.forwards: list[subprocess.Popen] = []

    def kubectl(self, *args: str, timeout: int = 120, stdin: str | None = None):
        if stdin is None:
            return run(["kubectl", *args], env=self.env, timeout=timeout)
        return subprocess.run(
            ["kubectl", *args],
            input=stdin,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, **self.env},
        )

    def up(self):
        return run([str(ROOT / "scripts/kind-up.sh")], env=self.env, timeout=1500)

    def port_forward(self, svc: str) -> str:
        port = free_port()
        self.forwards.append(
            subprocess.Popen(
                ["kubectl", "-n", "solidarytech", "port-forward", f"svc/{svc}", f"{port}:80"],
                env={**os.environ, **self.env},
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        )
        url = f"http://127.0.0.1:{port}"
        wait_until(lambda: http("GET", f"{url}/health/live", timeout=1).status == 200, 20, 0.5)
        return url

    def down(self) -> None:
        for p in self.forwards:
            p.terminate()
        run([*KIND, "delete", "cluster", "--name", KIND_CLUSTER], env=self.env, timeout=300)


def kind_checks(r: Report, cli: str, work: Path) -> None:
    r.header("Deploy num cluster kind")
    k = Kind(cli, work)
    try:
        up = k.up()
        r.attach("kind-up.sh", output(up))
        if not r.check(
            "Kubernetes",
            "Cluster kind criado e overlay local aplicado (scripts/kind-up.sh)",
            up.returncode == 0,
            output(up).strip()[-300:] if up.returncode else "",
        ):
            return
        pods = json.loads(k.kubectl("-n", "solidarytech", "get", "pods", "-o", "json").stdout)["items"]
        api = [p for p in pods if p["metadata"]["labels"].get("app.kubernetes.io/component") == "api"]
        ready = [p for p in api if all(c.get("ready") for c in p["status"].get("containerStatuses", []))]
        r.check(
            "Kubernetes",
            "Pods dos três serviços Running e Ready",
            len(api) >= 6 and len(ready) == len(api),
            f"{len(ready)}/{len(api)} prontos",
        )
        jobs = json.loads(k.kubectl("-n", "solidarytech", "get", "jobs", "-o", "json").stdout)["items"]
        r.check(
            "Migrações",
            "Jobs de migração concluídos",
            len(jobs) == 2 and all(j["status"].get("succeeded") == 1 for j in jobs),
        )
        restarts = sum(c.get("restartCount", 0) for p in api for c in p["status"].get("containerStatuses", []))
        r.check("Kubernetes", "Nenhum restart de contêiner", restarts == 0, f"{restarts} restarts")
        nodes = json.loads(k.kubectl("get", "nodes", "-o", "json").stdout)["items"]
        zone_of = {n["metadata"]["name"]: n["metadata"]["labels"].get("topology.kubernetes.io/zone") for n in nodes}
        spread = {}
        for p in api:
            spread.setdefault(p["metadata"]["labels"]["app.kubernetes.io/name"], set()).add(
                zone_of.get(p["spec"].get("nodeName"))
            )
        r.check(
            "Disponibilidade",
            "Réplicas de cada serviço em duas zonas",
            all(len(z) >= 2 for z in spread.values()),
            ", ".join(f"{s}: {sorted(z)}" for s, z in sorted(spread.items())),
        )
        r.attach("kubectl get pods -o wide", k.kubectl("-n", "solidarytech", "get", "pods", "-o", "wide").stdout)

        privileged = (
            "apiVersion: v1\nkind: Pod\nmetadata:\n  name: privilegiado\n  namespace: solidarytech\nspec:\n"
            f"  containers:\n    - name: x\n      image: {image('volunteer-service')}\n"
            "      securityContext:\n        privileged: true\n"
        )
        denied = k.kubectl("apply", "--dry-run=server", "-f", "-", stdin=privileged)
        r.check(
            "Segurança",
            "Pod Security Admission recusa pod privilegiado",
            denied.returncode != 0 and "forbidden" in output(denied).lower(),
            output(denied).strip()[:160],
        )

        ngo_pod = k.kubectl(
            "-n",
            "solidarytech",
            "get",
            "pod",
            "-l",
            "app.kubernetes.io/name=ngo-service,app.kubernetes.io/component=api",
            "-o",
            "jsonpath={.items[0].metadata.name}",
        ).stdout
        don_ip = k.kubectl(
            "-n",
            "solidarytech",
            "get",
            "pod",
            "-l",
            "app.kubernetes.io/name=donation-service,app.kubernetes.io/component=api",
            "-o",
            "jsonpath={.items[0].status.podIP}",
        ).stdout
        probe = (
            "import socket, json\n"
            "def t(h, p):\n"
            "    s = socket.socket(); s.settimeout(3)\n"
            "    try:\n        s.connect((h, p)); return True\n"
            "    except OSError:\n        return False\n"
            f"print(json.dumps({{'postgres': t('postgres.solidarytech-deps', 5432), 'donation': t('{don_ip}', 8082),"
            " 'internet': t('1.1.1.1', 443)}))\n"
        )
        net = json.loads(k.kubectl("-n", "solidarytech", "exec", ngo_pod, "--", "python", "-c", probe).stdout or "{}")
        r.check("Rede", "ngo-service alcança o PostgreSQL", net.get("postgres") is True)
        r.check("Rede", "NetworkPolicy bloqueia ngo-service -> donation-service", net.get("donation") is False)
        r.check("Rede", "NetworkPolicy bloqueia saída para a internet", net.get("internet") is False)

        urls = [k.port_forward(s) for s in SERVICES]
        smoke = run([str(ROOT / "scripts/smoke-test.sh"), *urls], timeout=120)
        r.check(
            "Kubernetes",
            "Smoke test pelo Service de cada app",
            smoke.returncode == 0,
            output(smoke).strip().splitlines()[-1] if output(smoke).strip() else "",
        )

        metrics = wait_until(
            lambda: (
                "cpu:" in k.kubectl("-n", "solidarytech", "get", "hpa", "donation-service").stdout
                and "<unknown>" not in k.kubectl("-n", "solidarytech", "get", "hpa").stdout
            ),
            180,
            5,
        )
        r.check("Escalabilidade", "HPA recebe métricas de CPU (metrics-server)", bool(metrics))

        load = (
            "import threading, time, urllib.request\n"
            "end = time.time() + 120\n"
            "def w():\n"
            "    while time.time() < end:\n"
            "        try:\n"
            "            urllib.request.urlopen('http://donation-service.solidarytech/donations?limit=100',"
            " timeout=5).read()\n"
            "        except Exception:\n"
            "            pass\n"
            "ts = [threading.Thread(target=w) for _ in range(32)]\n"
            "[t.start() for t in ts]; [t.join() for t in ts]\n"
        )
        k.kubectl(
            "-n",
            "solidarytech-deps",
            "run",
            "carga",
            f"--image={image('volunteer-service')}",
            "--restart=Never",
            "--command",
            "--",
            "python",
            "-c",
            load,
        )
        scaled = wait_until(
            lambda: (
                int(
                    k.kubectl(
                        "-n",
                        "solidarytech",
                        "get",
                        "hpa",
                        "donation-service",
                        "-o",
                        "jsonpath={.status.desiredReplicas}",
                    ).stdout
                    or 0
                )
                > 2
            ),
            150,
            5,
        )
        hpa_state = k.kubectl("-n", "solidarytech", "get", "hpa").stdout
        r.check(
            "Escalabilidade",
            "HPA aumenta as réplicas do donation-service sob carga",
            bool(scaled),
            next((line for line in hpa_state.splitlines() if line.startswith("donation-service")), ""),
        )
        r.attach("HPA sob carga", hpa_state)
        k.kubectl("-n", "solidarytech-deps", "delete", "pod", "carga", "--wait=false")

        availability = (
            "import threading, time, urllib.request\n"
            "end = time.time() + 70; ok = err = 0; lock = threading.Lock()\n"
            "def w():\n"
            "    global ok, err\n"
            "    while time.time() < end:\n"
            "        try:\n"
            "            url = 'http://donation-service.solidarytech/health/ready'\n"
            "            urllib.request.urlopen(url, timeout=5).read()\n"
            "            r = 1\n"
            "        except Exception:\n"
            "            r = 0\n"
            "        with lock:\n"
            "            ok += r; err += 1 - r\n"
            "        time.sleep(0.05)\n"
            "ts = [threading.Thread(target=w) for _ in range(4)]\n"
            "[t.start() for t in ts]; [t.join() for t in ts]\n"
            "print(ok, err)\n"
        )
        k.kubectl("-n", "solidarytech-deps", "delete", "pod", "disp", "--ignore-not-found", "--wait")
        k.kubectl(
            "-n",
            "solidarytech-deps",
            "run",
            "disp",
            f"--image={image('volunteer-service')}",
            "--restart=Never",
            "--command",
            "--",
            "python",
            "-c",
            availability,
        )
        wait_until(
            lambda: (
                k.kubectl("-n", "solidarytech-deps", "get", "pod", "disp", "-o", "jsonpath={.status.phase}").stdout
                == "Running"
            ),
            60,
            1,
        )
        time.sleep(5)
        k.kubectl("-n", "solidarytech", "rollout", "restart", "deploy/donation-service")
        rollout = k.kubectl(
            "-n", "solidarytech", "rollout", "status", "deploy/donation-service", "--timeout=240s", timeout=300
        )
        wait_until(
            lambda: (
                k.kubectl("-n", "solidarytech-deps", "get", "pod", "disp", "-o", "jsonpath={.status.phase}").stdout
                == "Succeeded"
            ),
            120,
            2,
        )
        counts = k.kubectl("-n", "solidarytech-deps", "logs", "disp").stdout.split()
        ok_n, err_n = (int(counts[0]), int(counts[1])) if len(counts) == 2 else (0, -1)
        r.check(
            "Disponibilidade",
            "Rolling update do donation-service sem nenhuma requisição com erro",
            rollout.returncode == 0 and ok_n > 0 and err_n == 0,
            f"{ok_n} ok, {err_n} erros",
        )
    finally:
        k.down()


def main(quick: bool = False) -> int:
    r = Report("fase2", "Fase 2: Containers e Kubernetes")
    print("\033[1m[Fase 2] Verificação: Containers e Kubernetes\033[0m")

    r.header("Pré-requisitos")
    cli = which_container_cli()
    r.check("Ambiente", "Docker ou Podman disponível", bool(cli), cli or "instale docker ou podman")
    r.check("Ambiente", "kubectl disponível", run(["kubectl", "version", "--client"]).returncode == 0)
    r.check("Ambiente", "Go disponível (kind e kubeconform via go run)", run(["go", "version"]).returncode == 0)
    if r.failed:
        return r.summary()

    static_checks(r)
    if quick:
        r.warn("Ambiente", "Modo --quick: build, varredura, compose e cluster não executados")
        return r.summary(persist=False)

    work = Path(tempfile.mkdtemp(prefix="verify-fase2-"))
    if build_and_scan(r, cli, work):
        compose_checks(r, cli)
        kind_checks(r, cli, work)
    print(f"\033[2mArquivos temporários: {work}\033[0m")
    return r.summary()
