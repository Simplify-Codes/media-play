import os
import socket

PORT = 8000
HOST = os.getenv("MEDIA_PLAY_HOST", "0.0.0.0")
LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}


def lan_enabled() -> bool:
    return HOST not in LOCAL_HOSTS


def lan_ip() -> str | None:
    """IP do PC na rede local (o da interface com rota padrão)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            # UDP não envia nada aqui; só faz o SO escolher a interface de saída.
            sock.connect(("10.255.255.255", 1))
            ip = sock.getsockname()[0]
    except OSError:
        return None
    return None if ip.startswith("127.") else ip


def lan_url() -> str | None:
    if not lan_enabled():
        return None
    ip = lan_ip()
    return f"http://{ip}:{PORT}" if ip else None


def is_local_client(host: str | None) -> bool:
    return host in LOCAL_HOSTS
