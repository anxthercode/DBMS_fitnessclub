"""Start the API and Vite together; Ctrl+C stops only the processes we created."""

import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    python = ROOT / "backend" / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    vite = ROOT / "frontend/node_modules/vite/bin/vite.js"
    node = shutil.which("node")
    if not python.is_file() or not vite.is_file() or not node:
        raise SystemExit("Install backend/.venv dependencies and run npm ci in frontend first.")
    for port in (8000, 5173):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                raise SystemExit(f"Port {port} is in use. Stop the old development server first.")
    processes = []
    options = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    try:
        print("NORTHSIDE starting API and frontend...", flush=True)
        backend = subprocess.Popen(
            [str(python), "-m", "uvicorn", "app.main:create_app", "--factory", "--reload",
             "--host", "127.0.0.1", "--port", "8000"], cwd=ROOT / "backend", **options,
        )
        processes.append(backend)
        for _ in range(120):
            if backend.poll() is not None:
                raise RuntimeError("API exited. Check its error above and PostgreSQL service.")
            try:
                with urlopen("http://127.0.0.1:8000/api/v1/health/ready", timeout=1) as response:
                    if response.status == 200:
                        break
            except (URLError, TimeoutError):
                time.sleep(.5)
        else:
            raise RuntimeError("API/database did not become ready. Check backend/.env and migrations.")
        processes.append(subprocess.Popen(
            [node, str(vite), "--host", "127.0.0.1", "--port", "5173", "--strictPort"],
            cwd=ROOT / "frontend",
            env={**os.environ, "VITE_API_MODE": "http", "VITE_API_BASE_URL": "/api/v1",
                 "VITE_TEST_CONTROLS": "false"}, **options,
        ))
        print("NORTHSIDE ready: http://127.0.0.1:5173 — Ctrl+C stops both servers.", flush=True)
        while all(process.poll() is None for process in processes):
            time.sleep(.5)
        raise RuntimeError("A development server exited; stopping the other server.")
    except KeyboardInterrupt:
        print("\nStopping NORTHSIDE...", flush=True)
    finally:
        for process in reversed(processes):
            if process.poll() is not None:
                continue
            if os.name == "nt":
                # These PIDs belong exclusively to this launcher, including reload children.
                subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            else:
                os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=10)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        sys.exit(str(error))
