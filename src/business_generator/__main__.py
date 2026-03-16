"""Single-command launcher: spawns uvicorn + streamlit subprocesses with signal handlers.

Usage:
    python -m business_generator
"""

import signal
import subprocess
import sys
from pathlib import Path

BACKEND_PORT = 8001
FRONTEND_PORT = 8501


def main() -> None:
    dashboard_app = Path(__file__).parent / "dashboard" / "app.py"

    backend = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "business_generator.backend.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(BACKEND_PORT),
            "--log-level",
            "warning",
        ]
    )

    frontend = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(dashboard_app),
            "--server.port",
            str(FRONTEND_PORT),
            "--server.headless",
            "true",
        ]
    )

    def _shutdown(signum, frame):
        backend.terminate()
        frontend.terminate()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    backend.wait()
    frontend.wait()


if __name__ == "__main__":
    main()
