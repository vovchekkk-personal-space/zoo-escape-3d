import argparse
import ipaddress
import os
import socket
import subprocess
import sys

SIDEE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Sidee"))
VENV_PYTHON = os.path.join(SIDEE_DIR, ".venv", "Scripts", "python.exe")
APP_ID = "vidaazooescape"
APP_NAME = "Zoo Escape 3D"
PORT = 8791


def is_lan_ip(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    if addr.is_loopback or addr.is_link_local:
        return False
    for net in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12"):
        if addr in ipaddress.ip_network(net):
            return True
    return False


def detect_lan_ip(target_host: str = "") -> str:
    if target_host:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect((target_host, 36669))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
        except OSError:
            pass
        finally:
            sock.close()

    try:
        infos = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
        ips = [info[4][0] for info in infos if is_lan_ip(info[4][0])]
        for prefix in ("192.168.", "10."):
            for ip in ips:
                if ip.startswith(prefix):
                    return ip
        if ips:
            return ips[0]
    except OSError:
        pass

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    finally:
        sock.close()
    return socket.gethostbyname(socket.gethostname())


def ensure_sidee_import() -> None:
    if not os.path.isdir(SIDEE_DIR):
        raise FileNotFoundError(f"Sidee repository not found at {SIDEE_DIR}")
    if SIDEE_DIR not in sys.path:
        sys.path.insert(0, SIDEE_DIR)


def load_or_pair_session(client, host: str = ""):
    if host:
        return client.pair(host, lambda: input("Enter the 4-digit PIN shown on your TV: ").strip())
    try:
        return client.Session.load()
    except Exception:
        found = client.discover()
        vidaa_tvs = [t for t in found if getattr(t, "is_vidaa", False)] or found
        if not vidaa_tvs:
            raise RuntimeError("No VIDAA TV discovered on the local network. Pass --host <TV_IP>.")
        tv = vidaa_tvs[0]
        print(f"Discovered TV: {tv.friendly_name} ({tv.host})")
        return client.pair(tv.host, lambda: input("Enter the 4-digit PIN shown on your TV: ").strip())


def main() -> int:
    parser = argparse.ArgumentParser(prog="install_to_tv")
    parser.add_argument("--host", default="", help="TV IP address if not already paired in Sidee")
    parser.add_argument("--ip", default="", help="Override PC LAN IP address")
    parser.add_argument("--port", type=int, default=PORT, help="Local game server port")
    parser.add_argument("--launch", action="store_true", help="Launch the game on TV after installing")
    parser.add_argument("--dry-run", action="store_true", help="Print resolved Sidee tile config without connecting")
    args = parser.parse_args()

    ensure_sidee_import()
    try:
        from core import client
    except ModuleNotFoundError:
        if os.path.isfile(VENV_PYTHON) and os.path.abspath(sys.executable) != os.path.abspath(VENV_PYTHON):
            return subprocess.call([VENV_PYTHON, os.path.abspath(__file__)] + sys.argv[1:])
        raise

    if args.dry_run:
        lan_ip = args.ip or detect_lan_ip(args.host)
        url = f"http://{lan_ip}:{args.port}/"
        icon_url = f"http://{lan_ip}:{args.port}/icon.png"
        print(f"Sidee dir: {SIDEE_DIR}")
        print(f"App ID: {APP_ID}")
        print(f"Name: {APP_NAME}")
        print(f"URL: {url}")
        print(f"Icon: {icon_url}")
        return 0

    session = load_or_pair_session(client, args.host)
    lan_ip = args.ip or detect_lan_ip(session.host)
    url = f"http://{lan_ip}:{args.port}/"
    icon_url = f"http://{lan_ip}:{args.port}/icon.png"

    print(f"Registering '{APP_NAME}' ({url}) on TV {session.host} via Sidee...")
    apps = client.add_tile(session, APP_ID, APP_NAME, url, icon_url)
    confirmed = any(client.tile_confirms_install(a, APP_ID, url) for a in apps)
    print(f"Status: {'INSTALLED' if confirmed else 'SENT (check TV launcher)'}")

    if args.launch:
        client.launch_tile(session, APP_ID, APP_NAME, url)
        print("Launched on TV.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
