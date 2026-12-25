"""Self-healing da SolidaryTech.

Recebe o webhook do Alertmanager e, para cada alerta em firing com label deployment na allowlist,
faz o equivalente a `kubectl rollout restart deployment/<nome>`: um patch na annotation
kubectl.kubernetes.io/restartedAt do template do pod. Depois acompanha o rollout.

Proteções: token Bearer obrigatório, só o namespace e os deployments da allowlist (o RBAC repete a
restrição) e cooldown por deployment para não reiniciar em loop. Só usa a biblioteca padrão.
"""

import hmac
import json
import logging
import os
import ssl
import threading
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NAMESPACE = os.environ.get("TARGET_NAMESPACE", "solidarytech")
ALLOWED = {d.strip() for d in os.environ.get("ALLOWED_DEPLOYMENTS", "").split(",") if d.strip()}
COOLDOWN = int(os.environ.get("COOLDOWN_SECONDS", "900"))
ROLLOUT_TIMEOUT = int(os.environ.get("ROLLOUT_TIMEOUT_SECONDS", "300"))
TOKEN_FILE = os.environ.get("TOKEN_FILE", "/etc/self-healing/token")
CHANNEL_FILE = os.environ.get("CHANNEL_WEBHOOK_FILE", "/etc/self-healing/channel/webhook-url")
PORT = int(os.environ.get("PORT", "8080"))

SA_DIR = "/var/run/secrets/kubernetes.io/serviceaccount"
API = "https://{}:{}".format(
    os.environ.get("KUBERNETES_SERVICE_HOST", "kubernetes.default.svc"),
    os.environ.get("KUBERNETES_SERVICE_PORT", "443"),
)
MAX_BODY = 1024 * 1024


class _JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "time": self.formatTime(record),
            "level": record.levelname,
            "service": "self-healing",
            "message": record.getMessage(),
        }
        entry.update(getattr(record, "fields", {}))
        return json.dumps(entry, ensure_ascii=False)


_handler = logging.StreamHandler()
_handler.setFormatter(_JsonFormatter())
logging.basicConfig(level=logging.INFO, handlers=[_handler])
log = logging.getLogger("self-healing")

_last_action: dict[str, float] = {}
_lock = threading.Lock()


def _info(msg, **fields):
    log.info(msg, extra={"fields": fields})


def _read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return ""


def k8s(method, path, body=None, content_type="application/json"):
    bearer = _read(f"{SA_DIR}/token")  # o kubelet rotaciona o token
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(  # noqa: S310 (URL fixa https da API do Kubernetes ou do webhook validado)
        API + path,
        data=data,
        method=method,
        headers={"Authorization": f"Bearer {bearer}", "Content-Type": content_type, "Accept": "application/json"},
    )
    ctx = ssl.create_default_context(cafile=f"{SA_DIR}/ca.crt")
    with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:  # noqa: S310  # nosec B310
        return json.load(resp)


def notify(message):
    """Registra a ação no canal de alertas (webhook do Discord), se configurado."""
    url = _read(CHANNEL_FILE)
    if not url.startswith("https://"):
        return
    body = json.dumps({"username": "SolidaryTech Self-Healing", "content": message}).encode()
    req = urllib.request.Request(  # noqa: S310 (URL fixa https da API do Kubernetes ou do webhook validado)
        url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "solidarytech-self-healing"},
    )
    try:
        urllib.request.urlopen(req, timeout=10).close()  # noqa: S310  # nosec B310
    except (urllib.error.URLError, OSError) as e:
        log.warning("falha ao avisar o canal: %s", e)


def deployment_path(name):
    return f"/apis/apps/v1/namespaces/{NAMESPACE}/deployments/{name}"


def wait_rollout(name, generation, started):
    deadline = time.time() + ROLLOUT_TIMEOUT
    while time.time() < deadline:
        time.sleep(5)
        try:
            dep = k8s("GET", deployment_path(name))
        except (urllib.error.URLError, OSError) as e:
            log.warning("falha ao consultar deployment/%s: %s", name, e)
            continue
        want = dep["spec"].get("replicas", 1)
        st = dep.get("status", {})
        if (
            st.get("observedGeneration", 0) >= generation
            and st.get("updatedReplicas", 0) == want
            and st.get("availableReplicas", 0) == want
            and st.get("replicas", 0) == want
        ):
            secs = int(time.time() - started)
            _info("rollout concluído", deployment=name, seconds=secs)
            notify(f"Self-healing: deployment/{name} reiniciado e saudável em {secs}s.")
            return
    _info("rollout não terminou no prazo; intervenção humana necessária", deployment=name, timeout=ROLLOUT_TIMEOUT)
    notify(
        f"Self-healing: rollout de deployment/{name} não terminou em {ROLLOUT_TIMEOUT}s. Intervenção humana necessária."
    )


def rollout_restart(name, alertname):
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    patch = {
        "spec": {
            "template": {
                "metadata": {"annotations": {"kubectl.kubernetes.io/restartedAt": now, "self-healing/alert": alertname}}
            }
        }
    }
    _info("rollout restart", deployment=name, namespace=NAMESPACE, alert=alertname)
    dep = k8s("PATCH", deployment_path(name), patch, "application/strategic-merge-patch+json")
    notify(f"Self-healing: alerta {alertname}, executado rollout restart de deployment/{name} às {now}.")
    threading.Thread(target=wait_rollout, args=(name, dep["metadata"]["generation"], time.time()), daemon=True).start()


def handle(payload):
    actions = []
    for alert in payload.get("alerts") or []:
        labels = alert.get("labels") or {}
        alertname = labels.get("alertname", "?")
        name = labels.get("deployment")
        if alert.get("status") != "firing":
            continue
        if name not in ALLOWED:
            _info("alerta ignorado: deployment fora da allowlist", alert=alertname, deployment=name)
            continue
        with _lock:
            elapsed = time.time() - _last_action.get(name, 0)
            if elapsed < COOLDOWN:
                _info("alerta ignorado: cooldown", alert=alertname, deployment=name, seconds_since_last=int(elapsed))
                continue
            _last_action[name] = time.time()
        try:
            rollout_restart(name, alertname)
            actions.append(name)
        except (urllib.error.URLError, OSError) as e:
            with _lock:
                _last_action.pop(name, None)
            _info("falha no rollout restart", deployment=name, error=str(e))
    return actions


class Handler(BaseHTTPRequestHandler):
    server_version = "solidarytech-self-healing"

    def _reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._reply(200, {"status": "ok"}) if self.path == "/health" else self._reply(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/alert":
            self._reply(404, {"error": "not found"})
            return
        expected = _read(TOKEN_FILE)
        auth = self.headers.get("Authorization", "")
        if not expected or not hmac.compare_digest(auth.encode(), f"Bearer {expected}".encode()):
            _info("requisição recusada: token ausente ou inválido")
            self._reply(401, {"error": "unauthorized"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY:
            self._reply(413, {"error": "payload inválido"})
            return
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._reply(400, {"error": "JSON inválido"})
            return
        self._reply(200, {"restarted": handle(payload)})

    def log_message(self, format, *args):
        pass  # as ações já são registradas; sem log de acesso das probes


if __name__ == "__main__":
    _info("iniciado", namespace=NAMESPACE, allowlist=sorted(ALLOWED), cooldown=COOLDOWN)
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()  # nosec B104
