"""Launch THE LOST TREASURE web & mobile server on the local Wi-Fi network.

Uses Waitress (a production-grade Windows WSGI server) listening on 0.0.0.0
so your laptop and Android phone can play simultaneously over the same Wi-Fi.
"""

from __future__ import annotations

import socket

from waitress import serve

from web.app import create_app
from web.config import DEFAULT_HOST, DEFAULT_PORT


def get_lan_ip() -> str:
    """Detect this laptop's active local Wi-Fi / LAN IPv4 address."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("10.255.255.255", 1))
        return str(sock.getsockname()[0])
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def main() -> None:
    app = create_app()
    lan_ip = get_lan_ip()
    print("\n============================================================")
    print("  THE LOST TREASURE — Web & Mobile Edition (Waitress WSGI)")
    print("============================================================")
    print(f"  This PC browser : http://127.0.0.1:{DEFAULT_PORT}")
    print(f"  Android (Wi-Fi) : http://{lan_ip}:{DEFAULT_PORT}")
    print("------------------------------------------------------------")
    print("  Stop server     : Press Ctrl + C in this window")
    print("============================================================\n")
    serve(app, host=DEFAULT_HOST, port=DEFAULT_PORT, threads=8)


if __name__ == "__main__":
    main()
