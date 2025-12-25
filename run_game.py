"""
Quick start script: launches server + 4 clients for local demo.
Supports headless (automatic) mode and GUI mode.
"""
import subprocess, time, sys, os
from pathlib import Path
import argparse
from shared.constants import SERVER_PORT

ROOT = Path(__file__).parent.resolve()
PY = "python3" if sys.platform != "win32" else "python"

# Add ROOT to PYTHONPATH so imports work correctly
env = os.environ.copy()
env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")

def start_server(port: int, hz: int, k: int):
    return subprocess.Popen(
        [PY, "-m", "server.main_server", "--port", str(port), "--hz", str(hz), "--k", str(k)],
        cwd=str(ROOT), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True
    )

def start_client(pid: int, server_hostport: str, nogui: bool):
    args = [PY, "-m", "client.main_client", "--player", str(pid), "--server", server_hostport]
    if nogui:
        args.append("--nogui")
    return subprocess.Popen(args, cwd=str(ROOT), env=env)

def _print_server_output(proc, prefix="[server]"):
    try:
        # non-blocking read of a few lines to surface bind errors quickly
        time.sleep(0.5)
        if proc.poll() is not None:
            # process exited; dump last lines
            out = proc.stdout.read() if proc.stdout else ""
            if out:
                print(out.strip())
    except Exception:
        pass

def main():
    parser = argparse.ArgumentParser(description="Start GridSync server and clients")
    parser.add_argument("--gui", action="store_true", help="Launch clients with GUI instead of headless mode")
    parser.add_argument("--port", type=int, default=SERVER_PORT, help="Server UDP port (default: 12000)")
    parser.add_argument("--hz", type=int, default=20, help="Server update frequency (Hz)")
    parser.add_argument("--k", type=int, default=2, help="Snapshot redundancy K")
    args = parser.parse_args()

    mode_text = "GUI MODE" if args.gui else "AUTOMATIC MODE"
    print("=" * 60)
    print(f"Starting GridSync Game with 4 Clients ({mode_text})")
    print("=" * 60)
    if args.gui:
        print("\nClients will open Tkinter windows. Click cells to play.")
    else:
        print("\nClients will play automatically with random inputs.")
        print("No GUI interaction needed - fully automated!")
    print("")
    
    print("\n[1/6] Starting server...")
    srv = start_server(args.port, args.hz, args.k)
    time.sleep(1.5)  # Give server time to start
    _print_server_output(srv)
    if srv.poll() is not None:
        print("[ERROR] Server failed to start. Is port in use?")
        print(f"[HINT] Try a different port, e.g.: python run_game.py --port {args.port+1}")
        return 1
    
    server_hostport = f"127.0.0.1:{args.port}"
    clients = []
    label = "GUI" if args.gui else "headless"
    print("[2/6] Starting client 1 (" + label + ")...")
    clients.append(start_client(1, server_hostport, nogui=not args.gui))
    time.sleep(0.5)
    
    print("[3/6] Starting client 2 (" + label + ")...")
    clients.append(start_client(2, server_hostport, nogui=not args.gui))
    time.sleep(0.5)
    
    print("[4/6] Starting client 3 (" + label + ")...")
    clients.append(start_client(3, server_hostport, nogui=not args.gui))
    time.sleep(0.5)
    
    print("[5/6] Starting client 4 (" + label + ")...")
    clients.append(start_client(4, server_hostport, nogui=not args.gui))

    print("\n" + "=" * 60)
    print(f"Game Started Successfully - {mode_text}!")
    print("=" * 60)
    if args.gui:
        print("\nServer and 4 GUI clients are running.")
        print("Interact with the windows to play.")
    else:
        print("\nServer and 4 headless clients are running.")
        print("Clients are automatically sending random inputs.")
        print("No manual clicking required!")
    print("\nTo stop:")
    print("  - Press Ctrl+C in this terminal")
    print("=" * 60 + "\n")
    
    try:
        # Wait for all clients to finish
        for i, client in enumerate(clients, 1):
            try:
                client.wait()
                print(f"Client {i} closed.")
            except KeyboardInterrupt:
                break
    except KeyboardInterrupt:
        print("\n\nStopping all processes...")
    finally:
        print("Terminating clients...")
        for client in clients:
            try:
                client.terminate()
            except:
                pass
        
        print("Terminating server...")
        try:
            srv.terminate()
        except:
            pass
        
        print("All processes stopped.")

    return 0

if __name__ == "__main__":
    sys.exit(main())


