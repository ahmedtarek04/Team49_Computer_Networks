#!/usr/bin/env python3
"""
Simple test runner that starts a server and multiple headless clients locally,
runs baseline for a duration, collects logs.

This is for functional testing. For netem experiments prefer the bash script.
"""
import subprocess, time, os, signal
from pathlib import Path

ROOT = Path(__file__).parent.parent.resolve()
PY = "python"
LOGDIR = ROOT / "logs"
os.makedirs(LOGDIR, exist_ok=True)

# Add ROOT to PYTHONPATH
env = os.environ.copy()
env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")

def _find_free_udp_port(start_port=12000, max_tries=50):
    import socket
    port = start_port
    for _ in range(max_tries):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.bind(("127.0.0.1", port))
            s.close()
            return port
        except OSError:
            port += 1
    return start_port

def start_server(port: int):
    return subprocess.Popen([PY, "-m", "server.main_server", "--port", str(port), "--hz", "20", "--k", "2"], cwd=str(ROOT), env=env)

def start_client(pid: int, server_hostport: str):
    return subprocess.Popen([PY, "-m", "client.main_client", "--player", str(pid), "--server", server_hostport, "--nogui"], cwd=str(ROOT), env=env)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Run functional headless tests")
    parser.add_argument("--duration", type=int, default=20, help="Test duration in seconds")
    parser.add_argument("--port", type=int, default=12000, help="Server UDP port (default: 12000)")
    args = parser.parse_args()

    # Pick a free port if requested port is busy
    port = _find_free_udp_port(args.port)
    if port != args.port:
        print(f"[INFO] Requested port {args.port} is busy, using {port} instead.")

    # Try to start server, retry with next port if it fails to bind
    max_retries = 10
    for attempt in range(max_retries):
        srv = start_server(port)
        time.sleep(1)
        if srv.poll() is None:
            break
        else:
            print(f"[WARN] Server failed to start on port {port}. Retrying on {port+1}...")
            port += 1
    if srv.poll() is not None:
        print("[ERROR] Unable to start server after retries.")
        return
    server_hostport = f"127.0.0.1:{port}"
    clients = []
    for i in range(1, 5):  # launch 4 headless clients
        p = start_client(i, server_hostport)
        clients.append(p)
        time.sleep(0.2)
    try:
        time.sleep(args.duration)
    except KeyboardInterrupt:
        pass
    print("Stopping processes...")
    for p in clients:
        p.terminate()
    srv.terminate()
    time.sleep(1)

if __name__ == "__main__":
    main()
