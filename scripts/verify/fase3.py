"""Verificação da Fase 3: Terraform, pipelines, DevSecOps e GitOps.

Sem VERIFY_AWS=1 nada é criado nem lido na AWS. Com VERIFY_AWS=1 (make verify-fase3-aws) também
confere o ambiente no ar: drift do Terraform, tags, cluster, ArgoCD e o fluxo pelo ALB.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import string
import tempfile
from pathlib import Path

import yaml
from common import ROOT, Report, output, run, which_container_cli

TF = ROOT / "terraform"
WF = ROOT / ".github" / "workflows"
GITOPS = ROOT / "gitops"
ROOTS = ["bootstrap", "envs/primary", "envs/dr"]
MODULES = [
    "networking",
    "eks",
    "rds",
    "sqs",
    "dynamodb",
    "ecr",
    "budgets",
    "github-oidc",
    "alb-controller",
    "argocd",
    "app-config",
]
SERVICES = ["ngo-service", "donation-service", "volunteer-service"]
REQUIRED_TAGS = {"Project": "SolidaryTech", "Environment": "Production", "CostCenter": "NGO-Core"}

# As ferramentas rodam com a rede do host. Com muitas rotas na máquina (uma VPN, por exemplo) a rede
# padrão do Podman rootless falha ao copiar as rotas para dentro do contêiner.
TRIVY_IMAGE = "docker.io/aquasec/trivy:0.77.0"
TFLINT_IMAGE = "ghcr.io/terraform-linters/tflint:v0.66.0"
ACTIONLINT_IMAGE = "docker.io/rhysd/actionlint:1.7.12"
GITLEAKS_IMAGE = "docker.io/zricethezav/gitleaks:v8.30.1"
GOLANGCI_IMAGE = "docker.io/golangci/golangci-lint:v2.16.0"
KUBECONFORM = ["go", "run", "github.com/yannh/kubeconform/cmd/kubeconform@v0.8.0"]
CRD_SCHEMAS = "https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json"


def read(path: Path) -> str:
    return path.read_text() if path.exists() else ""


def tf_text(*parts: str) -> str:
    base = TF.joinpath(*parts)
    return "\n".join(p.read_text() for p in sorted(base.glob("*.tf")))


def kustomize(path: Path) -> list[dict]:
    proc = run(["kubectl", "kustomize", str(path)])
    if proc.returncode != 0:
        raise RuntimeError(output(proc))
    return [d for d in yaml.safe_load_all(proc.stdout) if d]


def terraform_checks(r: Report) -> None:
    r.header("Terraform: estrutura e política de tags")
    for root in ROOTS:
        r.check("Terraform", f"stack {root}", (TF / root).is_dir() and any((TF / root).glob("*.tf")))
    for m in MODULES:
        r.check("Terraform", f"módulo {m}", (TF / "modules" / m / "main.tf").exists())
    r.check(
        "Terraform",
        "módulos com versão mínima e providers fixados",
        all((TF / "modules" / m / "versions.tf").exists() for m in MODULES),
    )

    for env in ["primary", "dr"]:
        providers = tf_text("envs", env)
        r.check(
            "Tags",
            f"{env}: default_tags com Project, Environment e CostCenter",
            all(k in providers for k in REQUIRED_TAGS),
        )
        r.check("Tags", f"{env}: validação impede tag obrigatória vazia", "trimspace(v)" in providers)
        defaults = re.search(r'variable "tags".*?default\s*=\s*\{(.*?)\}', providers, re.S)
        values = dict(re.findall(r'(\w+)\s*=\s*"([^"]+)"', defaults.group(1))) if defaults else {}
        r.check(
            "Tags",
            f"{env}: valores {', '.join(f'{k}={v}' for k, v in REQUIRED_TAGS.items())}",
            values.get("project") == "SolidaryTech"
            and values.get("environment") == "Production"
            and values.get("cost_center") == "NGO-Core",
        )
        r.check(
            "Conta AWS",
            f"{env}: provider travado em allowed_account_ids",
            "allowed_account_ids = var.allowed_account_ids" in providers,
        )
        r.check(
            "State",
            f"{env}: backend S3 com lock nativo e criptografia",
            "use_lockfile = true" in providers and "encrypt      = true" in providers,
        )
        r.check(
            "Terraform", f"{env}: .terraform.lock.hcl versionado", (TF / "envs" / env / ".terraform.lock.hcl").exists()
        )

    boot = tf_text("bootstrap")
    r.check(
        "State",
        "bucket do state versionado, com KMS, sem acesso público e só HTTPS",
        all(
            s in boot
            for s in [
                'status = "Enabled"',
                "kms_master_key_id",
                "restrict_public_buckets = true",
                "aws:SecureTransport",
            ]
        ),
    )

    net = tf_text("modules", "networking")
    r.check(
        "Rede",
        "VPC em 2 ou mais zonas com subnets públicas e privadas",
        "var.az_count >= 2" in net and 'aws_subnet" "private"' in net,
    )
    r.check("Rede", "NAT Gateway único configurável (FinOps)", "single_nat_gateway" in net)
    r.check(
        "Rede", "VPC Endpoints de gateway para S3 e DynamoDB", 'toset(["s3", "dynamodb"])' in net and '"Gateway"' in net
    )
    r.check("Rede", "security group padrão da VPC sem regras", "aws_default_security_group" in net)

    eks = tf_text("modules", "eks")
    r.check("EKS", "modo AWS Academy (use_lab_role) e roles próprias", "var.use_lab_role ? local.lab_role_arn" in eks)
    r.check("EKS", "NetworkPolicy aplicada pelo vpc-cni", "enableNetworkPolicy" in eks)
    r.check(
        "EKS",
        "Secrets do Kubernetes criptografados com KMS",
        "encryption_config" in eks and "enable_key_rotation     = true" in eks,
    )
    r.check("EKS", "IMDSv2 obrigatório nos nós", 'http_tokens                 = "required"' in eks)
    r.check("EKS", "Pod Identity por ServiceAccount", "aws_eks_pod_identity_association" in eks)
    r.check(
        "EKS", "logs do control plane com retenção", "enabled_cluster_log_types" in eks and "retention_in_days" in eks
    )

    rds = tf_text("modules", "rds")
    r.check(
        "RDS",
        "PostgreSQL 16, criptografado e privado",
        'default = "16"' in rds and "storage_encrypted     = true" in rds and "publicly_accessible    = false" in rds,
    )
    r.check(
        "RDS",
        "backup automático de 7 dias e Multi-AZ parametrizável",
        "default = 7" in rds and "multi_az               = var.multi_az" in rds,
    )
    r.check("RDS", "TLS obrigatório (rds.force_ssl)", "rds.force_ssl" in rds)
    r.check("RDS", "acesso só a partir do cluster", "referenced_security_group_id" in rds)

    sqs = tf_text("modules", "sqs")
    r.check("SQS", "fila com DLQ após 5 tentativas", "deadLetterTargetArn" in sqs and "default     = 5" in sqs)
    r.check(
        "SQS",
        "criptografia e política que exige TLS",
        "sqs_managed_sse_enabled" in sqs and "aws:SecureTransport" in sqs,
    )

    ddb = tf_text("modules", "dynamodb")
    r.check(
        "DynamoDB",
        "GSI ngo_id-index, sob demanda, PITR e SSE",
        all(s in ddb for s in ["ngo_id-index", "PAY_PER_REQUEST", "point_in_time_recovery", "server_side_encryption"]),
    )

    ecr = tf_text("modules", "ecr")
    r.check(
        "ECR",
        "tags imutáveis, scan no push e lifecycle",
        all(s in ecr for s in ['"IMMUTABLE"', "scan_on_push = true", "aws_ecr_lifecycle_policy"]),
    )
    r.check("ECR", "replicação para a região de DR", "aws_ecr_replication_configuration" in ecr)

    budgets = tf_text("modules", "budgets")
    r.check(
        "FinOps",
        "orçamento mensal com alertas em 50/80/100% e previsão",
        "[50, 80, 100]" in budgets and '"FORECASTED"' in budgets,
    )

    oidc = tf_text("modules", "github-oidc")
    r.check("CI/CD", "GitHub Actions via OIDC, sem chave fixa", "token.actions.githubusercontent.com" in oidc)
    r.check("CI/CD", "apply só pelo environment production", "environment:production" in oidc)

    app = tf_text("modules", "app-config")
    r.check(
        "Segredos",
        "senhas no Secrets Manager e no cluster, fora do Git",
        "aws_secretsmanager_secret" in app and "kubernetes_secret_v1" in app,
    )

    gitignore = read(ROOT / ".gitignore")
    r.check(
        "Segredos",
        ".gitignore cobre tfvars, state, backend.hcl e .academy",
        all(s in gitignore for s in ["*.tfvars", "*.tfstate", "backend.hcl", ".academy/"]),
    )
    tracked = run(["git", "ls-files"], cwd=ROOT).stdout.split()
    leaked = [f for f in tracked if f.endswith((".tfvars", ".tfstate", "backend.hcl")) or f.startswith(".academy/")]
    r.check("Segredos", "nenhum tfvars, state ou credencial versionado", not leaked, ", ".join(leaked))


def workflow_checks(r: Report) -> None:
    r.header("Pipelines (GitHub Actions)")
    expected = ["service.yml", *(f"{s}.yml" for s in SERVICES), "security.yml", "terraform.yml", "manifests.yml"]
    for name in expected:
        r.check("CI/CD", f"workflow {name}", (WF / name).exists())

    texts = {p.name: p.read_text() for p in WF.glob("*.yml")}
    all_text = "\n".join(texts.values()) + read(ROOT / ".github" / "actions" / "notify" / "action.yml")
    uses = re.findall(r"uses:\s*([^\s#]+)", all_text)
    external = [u for u in uses if not u.startswith("./")]
    unpinned = [u for u in external if not re.search(r"@[0-9a-f]{40}$", u)]
    r.check("Supply chain", f"actions fixadas por SHA ({len(external)})", not unpinned, ", ".join(unpinned[:5]))
    r.check(
        "Supply chain",
        "permissões mínimas por padrão (contents: read)",
        all("contents: read" in t for t in texts.values()),
    )

    service = texts.get("service.yml", "")
    stages = {
        "testes com cobertura": "coverage",
        "lint (golangci-lint / ruff)": "golangci-lint-action",
        "SAST (gosec / bandit)": "bandit",
        "SCA (Trivy nas dependências)": "fs --quiet --scanners vuln",
        "build da imagem": "build-push-action",
        "Trivy na imagem com bloqueio HIGH/CRITICAL": "--severity HIGH,CRITICAL --ignore-unfixed --exit-code 1",
        "SBOM CycloneDX": "cyclonedx",
        "push no ECR só na main": "amazon-ecr-login",
        "commit da nova tag no overlay (GitOps)": "kustomize edit set image",
        "relatórios SARIF na aba Security": "upload-sarif",
        "aviso de falha por webhook": "./.github/actions/notify",
    }
    for desc, needle in stages.items():
        r.check("CI", desc, needle in service)
    for svc in SERVICES:
        wf = texts.get(f"{svc}.yml", "")
        r.check("CI", f"{svc}: só roda quando o serviço muda (paths)", f"- {svc}/**" in wf)

    r.check(
        "Segredos",
        "Gitleaks no histórico em push e PR",
        "gitleaks" in texts.get("security.yml", "") and "fetch-depth: 0" in texts.get("security.yml", ""),
    )
    tfw = texts.get("terraform.yml", "")
    for desc, needle in {
        "fmt -check": "fmt -check",
        "validate": 'terraform -chdir="$d" validate',
        "TFLint": "tflint",
        "Trivy no IaC com bloqueio": "/src/terraform",
        "plan comentado no PR": "gh pr comment",
        "apply manual com aprovação (environment production)": "environment: production",
    }.items():
        r.check("IaC", f"pipeline Terraform: {desc}", needle in tfw)
    man = texts.get("manifests.yml", "")
    r.check(
        "GitOps",
        "pipeline de manifestos: kustomize, kubeconform e Trivy",
        all(s in man for s in ["kustomize build", "kubeconform", "trivy"]),
    )
    r.check(
        "Repositório",
        "Dependabot (Go, pip, Docker, Actions, Terraform)",
        all(
            s in read(ROOT / ".github" / "dependabot.yml")
            for s in ["gomod", "pip", "docker", "github-actions", "terraform"]
        ),
    )
    r.check("Repositório", "pre-commit com Gitleaks", "gitleaks" in read(ROOT / ".pre-commit-config.yaml"))


def gitops_checks(r: Report) -> None:
    r.header("GitOps (ArgoCD)")
    try:
        apps = kustomize(GITOPS / "argocd" / "primary")
    except RuntimeError as exc:
        r.check("GitOps", "app-of-apps do ambiente primary", False, str(exc)[:200])
        return
    # a stack de observabilidade (Fase 4) fica num projeto próprio e é verificada na fase4.py
    apps = [a for a in apps if a["kind"] == "Application" and a["spec"]["project"] != "observability"]
    names = {a["metadata"]["name"] for a in apps}
    r.check(
        "GitOps",
        "Applications: platform e os três serviços",
        names == {"platform", *SERVICES},
        ", ".join(sorted(names)),
    )
    auto = all(a["spec"]["syncPolicy"]["automated"] == {"prune": True, "selfHeal": True} for a in apps)
    r.check("GitOps", "sync automático com prune e selfHeal", auto)
    waves = {a["metadata"]["name"]: int(a["metadata"]["annotations"]["argocd.argoproj.io/sync-wave"]) for a in apps}
    r.check("GitOps", "sync-wave: platform antes dos serviços", all(waves["platform"] < waves[s] for s in SERVICES))
    r.check(
        "GitOps",
        "Applications no projeto restrito solidarytech",
        all(a["spec"]["project"] == "solidarytech" for a in apps),
    )
    r.check(
        "GitOps",
        "migrações como hook de Sync antes do Deployment",
        all(
            "argocd.argoproj.io/hook: Sync" in read(GITOPS / "apps" / s / "base" / "migration-job.yaml")
            for s in ["ngo-service", "donation-service"]
        ),
    )

    prod = {}
    for path in [
        *(GITOPS / "apps" / s / "overlays" / "production" for s in SERVICES),
        GITOPS / "apps" / "platform" / "overlays" / "production",
    ]:
        try:
            prod[path.parent.parent.name] = kustomize(path)
        except RuntimeError as exc:
            r.check("GitOps", f"kustomize build {path.relative_to(ROOT)}", False, str(exc)[:200])
            return
    docs = [d for ds in prod.values() for d in ds]
    r.check("Segredos", "nenhum Secret nos manifestos de produção", not [d for d in docs if d["kind"] == "Secret"])
    r.check(
        "GitOps",
        "Namespace de produção fica com o Terraform",
        not [d for d in prod["platform"] if d["kind"] == "Namespace"],
    )
    for svc in ["donation-service", "volunteer-service"]:
        dep = next(d for d in prod[svc] if d["kind"] == "Deployment")
        env_from = [
            e.get("configMapRef", {}).get("name") for e in dep["spec"]["template"]["spec"]["containers"][0]["envFrom"]
        ]
        r.check("GitOps", f"{svc}: recursos AWS do ConfigMap aws-resources", "aws-resources" in env_from)
        pol = next(d for d in prod[svc] if d["kind"] == "NetworkPolicy")
        r.check(
            "GitOps", f"{svc}: NetworkPolicy libera o agente da Pod Identity", "169.254.170.23/32" in json.dumps(pol)
        )
    images = [
        c["image"] for d in docs if d["kind"] == "Deployment" for c in d["spec"]["template"]["spec"]["containers"]
    ]
    on_ecr = all(".dkr.ecr." in i for i in images)
    r.check("GitOps", "imagens de produção apontam para o ECR", on_ecr, ", ".join(images))
    if any("ACCOUNT_ID" in i for i in images):
        r.warn(
            "GitOps",
            "overlays ainda sem a tag publicada pela pipeline",
            "a primeira execução na main grava registro e tag",
        )


def tool_checks(r: Report, cli: str, work: Path) -> None:
    r.header("Terraform: fmt, validate, TFLint e Trivy")
    fmt = run(["terraform", "fmt", "-check", "-recursive", str(TF)])
    r.check("Terraform", "terraform fmt", fmt.returncode == 0, output(fmt)[:200])
    for root in ROOTS:
        d = TF / root
        init = run(["terraform", f"-chdir={d}", "init", "-backend=false", "-input=false"], timeout=900)
        val = run(["terraform", f"-chdir={d}", "validate", "-no-color"]) if init.returncode == 0 else init
        r.check(
            "Terraform",
            f"terraform validate {root}",
            val.returncode == 0,
            output(val).strip().splitlines()[-1][:200] if output(val).strip() else "",
        )

    tflint = [
        cli,
        "run",
        "--rm",
        "--network",
        "host",
        "-v",
        f"{TF}:/data:Z",
        "-v",
        "tflint-plugins:/root/.tflint.d",
        "-w",
        "/data",
        TFLINT_IMAGE,
    ]
    env = {"GITHUB_TOKEN": os.environ.get("GITHUB_TOKEN", "")}
    run([cli, "run", "--rm", "--network", "host", "-e", "GITHUB_TOKEN", *tflint[3:], "--init"], env=env, timeout=600)
    lint = run([*tflint, "--recursive", "--format", "compact"], timeout=600)
    r.check("Terraform", "TFLint (regras recommended e AWS)", lint.returncode == 0, output(lint).strip()[-300:])

    trivy = [
        cli,
        "run",
        "--rm",
        "--network",
        "host",
        "-v",
        f"{ROOT}:/src:Z",
        "-v",
        "trivy-cache:/root/.cache/trivy",
        TRIVY_IMAGE,
        "config",
        "--quiet",
    ]
    iac = run([*trivy, "--severity", "HIGH,CRITICAL", "--exit-code", "1", "/src/terraform"], timeout=900)
    r.check("IaC", "Trivy: nenhum achado HIGH/CRITICAL no Terraform", iac.returncode == 0, output(iac).strip()[-300:])
    medium = run([*trivy, "--severity", "MEDIUM,LOW", "--format", "table", "/src/terraform"], timeout=900)
    r.attach(
        "Trivy no Terraform (achados MEDIUM/LOW aceitos)",
        "\n".join(sorted({line for line in output(medium).splitlines() if re.match(r"^AWS-\d+", line)})),
    )

    r.header("Manifestos")
    rendered = work / "rendered"
    (rendered / "production").mkdir(parents=True)
    (rendered / "local").mkdir(parents=True)
    overlays = sorted(
        {
            p.parent
            for p in [*GITOPS.rglob("kustomization.yaml"), *(ROOT / "local").rglob("kustomization.yaml")]
            if "base" not in p.parts
        }
    )
    ok = True
    for o in overlays:
        rel = o.relative_to(ROOT)
        target = "local" if rel.parts[0] == "local" or o.name == "local" else "production"
        proc = run(["kubectl", "kustomize", str(o)])
        ok &= proc.returncode == 0
        (rendered / target / (str(rel).replace("/", "_") + ".yaml")).write_text(proc.stdout)
    r.check("Manifestos", f"kustomize build ({len(overlays)} overlays)", ok)
    files = [str(p) for p in rendered.rglob("*.yaml")]
    conform = run(
        [
            *KUBECONFORM,
            "-strict",
            "-summary",
            "-kubernetes-version",
            "1.34.0",
            "-schema-location",
            "default",
            "-schema-location",
            CRD_SCHEMAS,
            *files,
        ],
        timeout=900,
    )
    r.check(
        "Manifestos",
        "kubeconform, inclusive Applications do ArgoCD",
        conform.returncode == 0,
        output(conform).strip().splitlines()[-1] if output(conform).strip() else "",
    )
    k8s = run(
        [
            cli,
            "run",
            "--rm",
            "--network",
            "host",
            "-v",
            f"{rendered}:/src:Z",
            "-v",
            "trivy-cache:/root/.cache/trivy",
            TRIVY_IMAGE,
            "config",
            "--quiet",
            "--severity",
            "HIGH,CRITICAL",
            "--exit-code",
            "1",
            "/src/production",
        ],
        timeout=900,
    )
    r.check(
        "Manifestos",
        "Trivy: nenhum achado HIGH/CRITICAL nos manifestos de produção",
        k8s.returncode == 0,
        output(k8s).strip()[-300:],
    )

    r.header("Pipelines e DevSecOps")
    al = run(
        [
            cli,
            "run",
            "--rm",
            "--network",
            "host",
            "-v",
            f"{ROOT}:/repo:Z",
            "-w",
            "/repo",
            ACTIONLINT_IMAGE,
            "-no-color",
            "-oneline",
        ],
        timeout=300,
    )
    r.check("CI/CD", "actionlint nos workflows", al.returncode == 0, output(al).strip()[:300])
    leaks = run(
        [
            cli,
            "run",
            "--rm",
            "--network",
            "host",
            "-v",
            f"{ROOT}:/repo:Z",
            GITLEAKS_IMAGE,
            "git",
            "/repo",
            "--redact",
            "--no-banner",
            "--exit-code",
            "1",
        ],
        timeout=300,
    )
    r.check(
        "Segredos",
        "Gitleaks: nenhum segredo no histórico do Git",
        leaks.returncode == 0,
        output(leaks).strip().splitlines()[-1] if output(leaks).strip() else "",
    )

    golangci = run(
        [
            cli,
            "run",
            "--rm",
            "--network",
            "host",
            "-v",
            f"{ROOT / 'donation-service'}:/app:Z",
            "-w",
            "/app",
            GOLANGCI_IMAGE,
            "golangci-lint",
            "run",
            "./...",
        ],
        timeout=900,
    )
    r.check(
        "SAST",
        "golangci-lint (com gosec) no donation-service",
        golangci.returncode == 0,
        output(golangci).strip()[-200:],
    )
    bandit = run(
        [
            "uvx",
            "--from",
            "bandit==1.9.4",
            "bandit",
            "-q",
            "-r",
            "ngo-service",
            "volunteer-service",
            "-ll",
            "-x",
            "ngo-service/tests,volunteer-service/tests,ngo-service/.venv,volunteer-service/.venv",
        ],
        cwd=ROOT,
        timeout=600,
    )
    r.check(
        "SAST",
        "Bandit nos serviços Python (severidade média ou maior)",
        bandit.returncode == 0,
        output(bandit).strip()[-200:],
    )

    # Os bloqueios precisam funcionar de verdade: um segredo e um bucket público
    # plantados numa pasta temporária têm de ser barrados pelas mesmas ferramentas.
    r.header("Bloqueios do CI com exemplos plantados")
    planted = work / "planted"
    (planted / "app").mkdir(parents=True)
    # montados em tempo de execução para o próprio Gitleaks não acusar este arquivo
    fake_key = "AKIA" + "".join(chr(c) for c in range(ord("A"), ord("Q")))
    alnum = string.ascii_letters + string.digits
    fake_secret = "".join(alnum[(i * 7) % len(alnum)] for i in range(40))
    (planted / "app" / "settings.py").write_text(
        f'AWS_ACCESS_KEY_ID = "{fake_key}"\nAWS_SECRET_ACCESS_KEY = "{fake_secret}"\n'
    )
    caught = run(
        [
            cli,
            "run",
            "--rm",
            "--network",
            "host",
            "-v",
            f"{planted}:/scan:Z",
            GITLEAKS_IMAGE,
            "dir",
            "/scan",
            "--no-banner",
            "--exit-code",
            "1",
        ],
        timeout=300,
    )
    r.check("Segredos", "Gitleaks barra uma chave AWS plantada", caught.returncode == 1)
    (planted / "iac").mkdir()
    planted_tf = """
resource "aws_s3_bucket_public_access_block" "x" {
  bucket                  = "x"
  block_public_acls       = false
  restrict_public_buckets = false
}

resource "aws_security_group_rule" "ssh" {
  type              = "ingress"
  from_port         = 22
  to_port           = 22
  protocol          = "tcp"
  cidr_blocks       = ["0.0.0.0/0"]
  security_group_id = "sg-1"
}
"""
    (planted / "iac" / "main.tf").write_text(planted_tf)
    bad = run(
        [
            cli,
            "run",
            "--rm",
            "--network",
            "host",
            "-v",
            f"{planted}:/src:Z",
            "-v",
            "trivy-cache:/root/.cache/trivy",
            TRIVY_IMAGE,
            "config",
            "--quiet",
            "--severity",
            "HIGH,CRITICAL",
            "--exit-code",
            "1",
            "/src/iac",
        ],
        timeout=600,
    )
    r.check("IaC", "Trivy barra bucket público e SSH aberto plantados", bad.returncode == 1)


def github_checks(r: Report) -> None:
    r.header("GitHub")
    if not shutil.which("gh"):
        r.warn("GitHub", "gh não instalado; execuções das pipelines não conferidas")
        return
    remote = run(["git", "remote", "get-url", "origin"], cwd=ROOT).stdout.strip()
    m = re.search(r"github\.com[:/](.+?)(\.git)?$", remote)
    if not m:
        r.warn("GitHub", "remote origin não é do GitHub")
        return
    repo = m.group(1)
    runs = run(
        [
            "gh",
            "run",
            "list",
            "-R",
            repo,
            "-b",
            "main",
            "-L",
            "50",
            "--json",
            "workflowName,conclusion,status,headSha,createdAt",
        ],
        timeout=60,
    )
    if runs.returncode != 0:
        r.warn("GitHub", "não foi possível listar as execuções", output(runs).strip()[:200])
        return
    latest: dict[str, dict] = {}
    for item in json.loads(runs.stdout or "[]"):
        latest.setdefault(item["workflowName"], item)
    if not latest:
        r.warn("GitHub", "nenhuma execução na main ainda")
        return
    for name, item in sorted(latest.items()):
        ok = item["conclusion"] == "success"
        if item["status"] != "completed":
            r.warn("GitHub", f"{name}: em andamento", item["headSha"][:7])
        else:
            r.check(
                "GitHub", f"última execução de {name} na main", ok, f"{item['conclusion']} em {item['headSha'][:7]}"
            )


def aws_checks(r: Report) -> None:
    env = os.environ.get("TF_ENV") or "primary"
    d = TF / "envs" / env
    r.header(f"AWS ({env})")
    ident = run(["aws", "sts", "get-caller-identity", "--output", "json"], timeout=60)
    detail = output(ident).strip()[-200:]
    if ident.returncode == 0:
        # Só o tipo de identidade e a role: o nome da sessão pode trazer o e-mail de quem rodou.
        kind = json.loads(ident.stdout)["Arn"].split(":", 5)[5].split("/")
        detail = "/".join(kind[:2]) if kind[0] == "assumed-role" else kind[0]
    if not r.check("AWS", "credenciais válidas", ident.returncode == 0, detail):
        return
    account = json.loads(ident.stdout)["Account"]
    tfvars = read(d / "terraform.tfvars")
    r.check("AWS", f"conta {account} está em allowed_account_ids", f'"{account}"' in tfvars)

    out = run(["terraform", f"-chdir={d}", "output", "-json"], timeout=120)
    if not r.check("Terraform", "state do ambiente acessível", out.returncode == 0, output(out).strip()[-200:]):
        return
    outputs = {k: v["value"] for k, v in json.loads(out.stdout).items()}
    region = outputs.get("region", "us-east-1")
    plan = run(
        ["terraform", f"-chdir={d}", "plan", "-detailed-exitcode", "-input=false", "-lock=false", "-no-color"],
        timeout=1800,
    )
    r.check(
        "Terraform",
        "sem drift: plan não encontra mudanças",
        plan.returncode == 0,
        {1: "erro", 2: "há mudanças"}.get(plan.returncode, ""),
    )
    r.attach("terraform plan", "\n".join(output(plan).splitlines()[-40:]))

    tagged = run(
        [
            "aws",
            "resourcegroupstaggingapi",
            "get-resources",
            "--region",
            region,
            "--tag-filters",
            "Key=Project,Values=SolidaryTech",
            "--output",
            "json",
        ],
        timeout=120,
    )
    resources = json.loads(tagged.stdout or "{}").get("ResourceTagMappingList", [])
    missing = []
    for res in resources:
        tags = {t["Key"]: t["Value"] for t in res["Tags"]}
        if any(tags.get(k) != v for k, v in REQUIRED_TAGS.items()):
            missing.append(res["ResourceARN"])
    r.check("Tags", f"{len(resources)} recursos com Project=SolidaryTech", len(resources) >= 20)
    r.check("Tags", "todos com Environment=Production e CostCenter=NGO-Core", not missing, ", ".join(missing[:3]))
    r.attach("Recursos por tag Project=SolidaryTech", "\n".join(sorted(res["ResourceARN"] for res in resources)))

    kubeconfig = Path(tempfile.mkdtemp(prefix="verify-fase3-")) / "kubeconfig"
    upd = run(
        [
            "aws",
            "eks",
            "update-kubeconfig",
            "--kubeconfig",
            str(kubeconfig),
            "--region",
            region,
            "--name",
            outputs["cluster_name"],
        ],
        timeout=60,
    )
    if not r.check("EKS", "kubeconfig do cluster", upd.returncode == 0, output(upd).strip()[-200:]):
        return

    def k(*args: str):
        return run(["kubectl", "--kubeconfig", str(kubeconfig), *args], timeout=120)

    nodes = json.loads(k("get", "nodes", "-o", "json").stdout or '{"items": []}')["items"]
    ready = [n for n in nodes if any(c["type"] == "Ready" and c["status"] == "True" for c in n["status"]["conditions"])]
    zones = {n["metadata"]["labels"].get("topology.kubernetes.io/zone") for n in ready}
    r.check("EKS", f"{len(ready)} nós prontos em {len(zones)} zonas", len(ready) >= 2 and len(zones) >= 2)

    apps = json.loads(k("-n", "argocd", "get", "applications.argoproj.io", "-o", "json").stdout or '{"items": []}')[
        "items"
    ]
    for app in apps:
        st = app.get("status", {})
        sync, health = st.get("sync", {}).get("status"), st.get("health", {}).get("status")
        r.check(
            "ArgoCD",
            f"{app['metadata']['name']}: Synced e Healthy",
            sync == "Synced" and health == "Healthy",
            f"{sync}/{health}",
        )
    r.attach("ArgoCD", output(k("-n", "argocd", "get", "applications.argoproj.io")))

    pods = json.loads(k("-n", "solidarytech", "get", "pods", "-o", "json").stdout or '{"items": []}')["items"]
    images = {c["image"] for p in pods for c in p["spec"]["containers"]}
    r.check(
        "Deploy",
        "pods rodando imagens do ECR com a tag do commit",
        bool(images) and all(re.search(r"\.dkr\.ecr\..+:[0-9a-f]{40}$", i) for i in images),
        ", ".join(sorted(images)),
    )
    r.attach("Pods", output(k("-n", "solidarytech", "get", "pods", "-o", "wide")))

    host = k(
        "-n",
        "solidarytech",
        "get",
        "ingress",
        "solidarytech",
        "-o",
        "jsonpath={.status.loadBalancer.ingress[0].hostname}",
    ).stdout.strip()
    if r.check("Deploy", "ALB criado pelo Ingress", bool(host), host):
        smoke = run(
            ["scripts/smoke-test.sh", *(f"http://{host}",) * 3], cwd=ROOT, env={"SMOKE_SKIP_READY": "1"}, timeout=180
        )
        r.check(
            "Deploy",
            "fluxo completo pelo ALB (ONG, doação idempotente, voluntário)",
            smoke.returncode == 0,
            output(smoke).strip().splitlines()[-1] if output(smoke).strip() else "",
        )
        r.attach("Smoke test pelo ALB", output(smoke))

    attrs = run(
        [
            "aws",
            "sqs",
            "get-queue-attributes",
            "--region",
            region,
            "--queue-url",
            outputs["sqs_queue_url"],
            "--attribute-names",
            "All",
            "--output",
            "json",
        ],
        timeout=60,
    )
    a = json.loads(attrs.stdout or "{}").get("Attributes", {})
    r.check(
        "SQS",
        "eventos de doação chegaram à fila",
        int(a.get("ApproximateNumberOfMessages", "0")) + int(a.get("ApproximateNumberOfMessagesNotVisible", "0")) > 0,
    )
    r.check("SQS", "redrive para a DLQ configurado", "maxReceiveCount" in a.get("RedrivePolicy", ""))


def main(quick: bool = False) -> int:
    r = Report("fase3", "Fase 3: IaC, CI/CD, DevSecOps e GitOps")
    print("\033[1m[Fase 3] Verificação: IaC, CI/CD, DevSecOps e GitOps\033[0m")

    r.header("Pré-requisitos")
    cli = which_container_cli()
    r.check("Ambiente", "Terraform disponível", run(["terraform", "version"]).returncode == 0)
    r.check("Ambiente", "kubectl disponível", run(["kubectl", "version", "--client"]).returncode == 0)
    r.check("Ambiente", "Docker ou Podman disponível", bool(cli), cli or "instale docker ou podman")
    if r.failed:
        return r.summary()

    terraform_checks(r)
    workflow_checks(r)
    gitops_checks(r)
    if quick:
        r.warn("Ambiente", "Modo --quick: ferramentas, GitHub e AWS não executados")
        return r.summary(persist=False)

    work = Path(tempfile.mkdtemp(prefix="verify-fase3-"))
    tool_checks(r, cli, work)
    github_checks(r)
    if os.environ.get("VERIFY_AWS") == "1":
        aws_checks(r)
    else:
        r.warn("AWS", "ambiente na AWS não conferido", "use make verify-fase3-aws com o ambiente no ar")
    return r.summary()
