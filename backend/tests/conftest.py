import os
import socket
from pathlib import Path


def _load_env(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        os.environ.setdefault(key, value)


def _use_localhost_when_dns_is_docker(env_key: str, docker_host: str, port: int) -> None:
    url = os.environ.get(env_key, "")
    if docker_host not in url:
        return
    try:
        socket.create_connection((docker_host, port), timeout=0.3).close()
    except OSError:
        os.environ[env_key] = url.replace(f"@{docker_host}", "@localhost").replace(
            f"//{docker_host}", "//localhost"
        )


_load_env(Path(__file__).resolve().parents[2] / ".env")
_use_localhost_when_dns_is_docker("DATABASE_URL", "postgres", 5432)
_use_localhost_when_dns_is_docker("REDIS_URL", "redis", 6379)
