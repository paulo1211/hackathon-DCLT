"""Funções compartilhadas pelos scripts de verificação."""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import socket
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

GREEN, RED, YELLOW, DIM, BOLD, RESET = "\033[32m", "\033[31m", "\033[33m", "\033[2m", "\033[1m", "\033[0m"
if not os.isatty(1):
    GREEN = RED = YELLOW = DIM = BOLD = RESET = ""


@dataclass
class Result:
    id: str
    desc: str
    status: str  # PASS | FAIL | WARN
    detail: str = ""


@dataclass
class Report:
    phase: str
    title: str
    results: list[Result] = field(default_factory=list)
    evidence: list[tuple[str, str]] = field(default_factory=list)
    section: str = ""
    started: datetime = field(default_factory=datetime.now)

    def header(self, name: str) -> None:
        self.section = name
        print(f"\n{BOLD}── {name}{RESET}")

    def _add(self, id_: str, desc: str, status: str, detail: str) -> bool:
        self.results.append(Result(id_, f"[{self.section}] {desc}" if self.section else desc, status, detail))
        icon = {"PASS": f"{GREEN}ok   ", "FAIL": f"{RED}FALHA", "WARN": f"{YELLOW}aviso"}[status]
        extra = f" {DIM}- {detail}{RESET}" if detail else ""
        print(f"  {icon} {id_:<16}{RESET} {desc}{extra}")
        return status == "PASS"

    def check(self, id_: str, desc: str, ok: bool, detail: str = "") -> bool:
        return self._add(id_, desc, "PASS" if ok else "FAIL", detail)

    def warn(self, id_: str, desc: str, detail: str = "") -> None:
        self._add(id_, desc, "WARN", detail)

    def attach(self, title: str, text: str) -> None:
        self.evidence.append((title, plain_text(text.strip()[-6000:])))

    @property
    def failed(self) -> list[Result]:
        return [r for r in self.results if r.status == "FAIL"]

    def write(self) -> Path:
        out_dir = ROOT / "docs" / "evidencias" / self.phase
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = self.started.strftime("%Y-%m-%dT%H-%M-%S")
        path = out_dir / f"{stamp}.md"
        passed = sum(r.status == "PASS" for r in self.results)
        warns = sum(r.status == "WARN" for r in self.results)
        duration = (datetime.now() - self.started).total_seconds()
        icon = {"PASS": "ok", "FAIL": "FALHA", "WARN": "aviso"}
        lines = [
            f"# Verificação - {self.title}",
            "",
            f"- **Executado em:** {self.started:%d/%m/%Y %H:%M:%S} ({duration:.0f}s)",
            f"- **Commit:** `{git_rev()}`",
            f"- **Resultado:** {passed}/{len(self.results)} aprovados, {len(self.failed)} falhas, {warns} avisos",
            "",
            "| Resultado | Área | Verificação | Detalhe |",
            "|---|---|---|---|",
        ]
        for r in self.results:
            detail = r.detail.replace("|", "\\|")
            desc = r.desc.replace("|", "\\|")
            lines.append(f"| {icon[r.status]} | {r.id} | {desc} | {detail} |")
        lines += ["", "## Saídas das ferramentas", ""]
        for title, text in self.evidence:
            lines += [f"<details><summary>{title}</summary>", "", "```text", text, "```", "", "</details>", ""]
        path.write_text("\n".join(lines), encoding="utf-8")
        (out_dir / "ULTIMO.md").write_text("\n".join(lines), encoding="utf-8")
        return path

    def summary(self, persist: bool = True) -> int:
        path = self.write() if persist else None
        passed = sum(r.status == "PASS" for r in self.results)
        warns = sum(r.status == "WARN" for r in self.results)
        color = GREEN if not self.failed else RED
        total = len(self.results)
        print(f"\n{BOLD}{color}Resultado: {passed}/{total} ok, {len(self.failed)} falhas, {warns} avisos{RESET}")
        for r in self.failed:
            print(f"  {RED}FALHA {r.id} {r.desc}{RESET} {DIM}{r.detail}{RESET}")
        if path:
            print(f"Relatório: {path.relative_to(ROOT)}")
        return 1 if self.failed else 0


# Ferramentas como o kind enfeitam a saída com emojis; o relatório fica só com texto.
_SYMBOLS = str.maketrans(
    {"\u2022": "-", "\u00b7": "-", "\u2192": "->", "\u2026": "...", "\u2014": "-", "\u2713": "ok", "\u2717": "x"}
)
_EMOJI = re.compile("[\U0001f000-\U0001ffff\u2600-\u27bf\ufe0f]")


def plain_text(text: str) -> str:
    return _EMOJI.sub("", text.translate(_SYMBOLS))


def git_rev() -> str:
    try:
        rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout
        return (rev.strip() or "sem commits") + (" + alterações não commitadas" if dirty.strip() else "")
    except OSError:
        return "?"


def run(cmd: list[str] | str, cwd: Path | None = None, env: dict | None = None, timeout: int = 600):
    full_env = {**os.environ, **(env or {})}
    try:
        return subprocess.run(
            cmd,
            cwd=cwd or ROOT,
            env=full_env,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=isinstance(cmd, str),
        )
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(cmd, 124, exc.stdout or "", f"timeout após {timeout}s")
    except FileNotFoundError as exc:
        return subprocess.CompletedProcess(cmd, 127, "", str(exc))


def output(proc) -> str:
    return (proc.stdout or "") + (proc.stderr or "")


class Service:
    def __init__(self, name: str, cmd: list[str], cwd: Path, env: dict, log_dir: Path):
        self.name = name
        self.base = ""  # URL base, quando o processo é um serviço HTTP
        self.log_path = log_dir / f"{name}.log"
        self._log = open(self.log_path, "w")
        self.proc = subprocess.Popen(
            cmd, cwd=cwd, env={**os.environ, **env}, stdout=self._log, stderr=subprocess.STDOUT, start_new_session=True
        )

    def stop(self, sig=signal.SIGTERM, timeout: int = 25) -> int | None:
        if self.proc.poll() is None:
            os.killpg(self.proc.pid, sig)
            try:
                self.proc.wait(timeout)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid, signal.SIGKILL)
                self.proc.wait()
        self._log.close()
        return self.proc.returncode

    def log(self) -> str:
        if not self._log.closed:
            self._log.flush()
        return self.log_path.read_text(errors="replace")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_until(fn, timeout: float = 30, interval: float = 0.3):
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        try:
            last = fn()
            if last:
                return last
        except Exception:  # noqa: S110 - condição ainda não satisfeita
            pass
        time.sleep(interval)
    return last


def which_container_cli() -> str | None:
    for cli in ("docker", "podman"):
        if shutil.which(cli):
            return cli
    return None


@dataclass
class Resp:
    status: int
    headers: dict
    text: str

    @property
    def json(self):
        try:
            return json.loads(self.text)
        except ValueError:
            return None


def http(
    method: str, url: str, body=None, headers: dict | None = None, raw: str | None = None, timeout: float = 5
) -> Resp:
    data = raw.encode() if raw is not None else (json.dumps(body).encode() if body is not None else None)
    hdrs = {"Content-Type": "application/json"} if data is not None else {}
    hdrs.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return Resp(r.status, dict(r.headers), r.read().decode())
    except urllib.error.HTTPError as e:
        return Resp(e.code, dict(e.headers), e.read().decode())
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        return Resp(0, {}, str(e))


def all_json_lines(text: str) -> tuple[bool, str]:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    for ln in lines:
        try:
            json.loads(ln)
        except ValueError:
            return False, f"linha não-JSON: {ln[:120]}"
    return bool(lines), f"{len(lines)} linhas JSON"
