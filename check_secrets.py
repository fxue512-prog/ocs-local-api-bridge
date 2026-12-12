from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config.json"
SKIP_DIRS = {".git", ".venv", "__pycache__"}
SECRET_NAMES = {"config.json", ".env"}
SECRET_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}
COMMON_SECRET = re.compile(
    rb"(?i)(?:\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b|"
    rb"\bgh[pousr]_[A-Za-z0-9]{20,}\b|"
    rb"\bgithub_pat_[A-Za-z0-9_]{20,}\b|"
    rb"\bAIza[0-9A-Za-z_-]{30,}\b)"
)


def git_paths(*args: str) -> list[str]:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False
    )
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(detail or "Git命令失败，请确认已初始化Git仓库。")
    return [part.decode("utf-8", errors="replace") for part in result.stdout.split(b"\0") if part]


def blocked_secret_path(name: str) -> bool:
    path = Path(name)
    filename = path.name.lower()
    local_config = filename.startswith("config.") and filename.endswith(".local.json")
    local_env = filename.startswith(".env.") and filename != ".env.example"
    return (
        filename in SECRET_NAMES
        or local_config
        or local_env
        or path.suffix.lower() in SECRET_SUFFIXES
    )


def read_local_api_key() -> bytes:
    if not CONFIG.exists():
        return b""
    try:
        payload = json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise RuntimeError("config.json无法读取；扫描已停止，未显示文件内容。")
    key = payload.get("api_key", "") if isinstance(payload, dict) else ""
    return key.strip().encode("utf-8") if isinstance(key, str) else b""


def inspect_bytes(data: bytes, api_key: bytes) -> bool:
    return (bool(api_key) and api_key in data) or bool(COMMON_SECRET.search(data))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        key = read_local_api_key()
        staged = git_paths("diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z")
        tracked = git_paths("ls-files", "-z")
    except RuntimeError as exc:
        print(f"密钥检查未完成：{exc}")
        return 2

    findings: set[str] = set()
    for name in set(staged) | set(tracked):
        if blocked_secret_path(name):
            findings.add(name)

    for name in staged:
        result = subprocess.run(
            ["git", "show", f":{name}"], cwd=ROOT,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False,
        )
        if result.returncode == 0 and inspect_bytes(result.stdout, key):
            findings.add(name)

    for path in ROOT.rglob("*"):
        if not path.is_file() or path.is_symlink() or path == CONFIG:
            continue
        relative = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        try:
            if path.stat().st_size > 20_000_000:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\0" not in data and inspect_bytes(data, key):
            findings.add(relative.as_posix())

    if findings:
        print("密钥检查失败。以下路径包含密钥文件或疑似凭据，请移出Git提交并检查提交暂存区：")
        for name in sorted(findings):
            print(f"- {name}")
        print("本检查不会显示任何密钥值。")
        return 1

    print("密钥检查通过：未发现本地API Key或常见密钥文件进入项目文件或Git提交。")
    print("本检查不会显示任何密钥值。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
