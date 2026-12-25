import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def load(monkeypatch, **env):
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    import runbook

    return importlib.reload(runbook)


def alert(name="SolidaryTechAltaTaxaDeErros", deployment="donation-service", status="firing"):
    return {"status": status, "labels": {"alertname": name, "deployment": deployment}}


def test_restarts_allowed_deployment_once_per_cooldown(monkeypatch):
    rb = load(monkeypatch, ALLOWED_DEPLOYMENTS="donation-service,ngo-service", COOLDOWN_SECONDS="900")
    calls = []

    def fake_k8s(method, path, body=None, content_type=None):
        calls.append((method, path, body))
        return {"metadata": {"generation": 2}}

    monkeypatch.setattr(rb, "k8s", fake_k8s)
    monkeypatch.setattr(rb, "wait_rollout", lambda *a: None)
    monkeypatch.setattr(rb, "notify", lambda msg: None)

    assert rb.handle({"alerts": [alert()]}) == ["donation-service"]
    method, path, body = calls[0]
    assert method == "PATCH" and path.endswith("/namespaces/solidarytech/deployments/donation-service")
    annotations = body["spec"]["template"]["metadata"]["annotations"]
    assert "kubectl.kubernetes.io/restartedAt" in annotations

    # segundo disparo dentro do cooldown não reinicia de novo
    assert rb.handle({"alerts": [alert()]}) == []
    assert len(calls) == 1


def test_ignores_resolved_and_unknown_deployments(monkeypatch):
    rb = load(monkeypatch, ALLOWED_DEPLOYMENTS="donation-service")

    def fail(*args, **kwargs):
        raise AssertionError("não deveria chamar a API")

    monkeypatch.setattr(rb, "k8s", fail)
    assert rb.handle({"alerts": [alert(status="resolved"), alert(deployment="kube-dns")]}) == []
