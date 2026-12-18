"""Windows guest launcher. Run from start.bat after the README setup."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
HOST = "127.0.0.1"
HOME = f"http://{HOST}:3000"
API = f"http://{HOST}:8000/api/v1"
HTTP = build_opener(ProxyHandler({}))


def listening(port):
    try:
        with socket.create_connection((HOST, port), timeout=0.5):
            return True
    except OSError:
        return False


def check_database():
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from sqlalchemy import text
    from app.core.database import make_engine
    from app.core.settings import Settings

    if not (ROOT / ".env").is_file():
        raise RuntimeError("Missing .env. Follow Local setup in README.md.")
    try:
        engine = make_engine(Settings())
    except Exception:
        raise RuntimeError("Check FINLIT_DATABASE_URL in the root .env.") from None
    if engine.url.host in (HOST, "localhost") and not listening(engine.url.port or 5432):
        print("Waiting for the local PostgreSQL service...")
        for _ in range(20):
            time.sleep(1)
            if listening(engine.url.port or 5432):
                break
        else:
            raise RuntimeError("Start PostgreSQL in services.msc and check the .env port.")
    head = ScriptDirectory.from_config(Config("backend/alembic.ini")).get_current_head()
    try:
        with engine.connect() as db:
            current = db.scalar(text("SELECT to_regclass('public.alembic_version')"))
            if current:
                current = db.scalar(text("SELECT version_num FROM public.alembic_version"))
    except Exception:
        raise RuntimeError("Cannot connect to PostgreSQL. Check the service and .env credentials.") from None
    finally:
        engine.dispose()
    if current != head:
        raise RuntimeError("Database migrations required. See the Alembic upgrade command in README.md.")
    print(f"PostgreSQL connected. Schema {head}.")


def ready(port):
    try:
        if port == 8000:
            with HTTP.open(API + "/health", timeout=3) as response:
                if json.load(response) != {"status": "ok"}:
                    return False
            with HTTP.open(API + "/education/directory", timeout=3) as response:
                return any(item["section"] == "learn" for item in json.load(response))
        with HTTP.open(HOME, timeout=6) as response:
            if b"FinLit Sandbox" not in response.read():
                return False
        with HTTP.open(HOME + "/api/life/library", timeout=6) as response:
            return isinstance(json.load(response), list)
    except (OSError, ValueError, TypeError, KeyError):
        return False


def needs_build(frontend):
    marker = frontend / ".next/BUILD_ID"
    if not marker.is_file():
        return True
    built = marker.stat().st_mtime_ns
    inputs = [*frontend.glob("*.*"), frontend / "node_modules/.package-lock.json"]
    for folder in ("src", "public"):
        inputs.extend((frontend / folder).rglob("*"))
    return any(path.is_file() and not path.name.endswith(".tsbuildinfo")
               and path.name != "next-env.d.ts" and path.stat().st_mtime_ns > built
               for path in inputs)


def ensure(port, name, command, children, cwd=ROOT):
    existing = listening(port)
    if existing:
        print(f"Checking existing {name} on port {port}...")
    else:
        print(f"Starting {name} on port {port}...")
        children.append(subprocess.Popen(command, cwd=cwd))
    deadline = time.monotonic() + (20 if existing else 120)
    while time.monotonic() < deadline:
        if any(child.poll() is not None for child in children):
            raise RuntimeError("A service stopped during startup. Check its output above.")
        if listening(port) and ready(port):
            print(f"{name} ready.")
            return
        time.sleep(1)
    raise RuntimeError(f"FinLit {name} unavailable on port {port}. Check for another app or a failed service.")


def run(open_browser):
    os.chdir(ROOT)
    node = shutil.which("node.exe")
    frontend = ROOT / "frontend"
    next_cli = frontend / "node_modules/next/dist/bin/next"
    if not node or not next_cli.is_file():
        raise RuntimeError("Install Node.js and run npm.cmd --prefix frontend ci. See README.md.")
    check_database()
    if not listening(3000) and needs_build(frontend):
        print("Preparing the frontend. This can take a minute...")
        if subprocess.run([node, str(next_cli), "build"], cwd=frontend).returncode:
            raise RuntimeError("Frontend build failed. Check the output above.")
    children = []
    try:
        ensure(8000, "backend", [sys.executable, "-m", "uvicorn", "app.main:app",
               "--app-dir", "backend", "--host", HOST, "--port", "8000"], children)
        ensure(3000, "frontend", [node, str(next_cli), "start",
               "--hostname", HOST, "--port", "3000"], children, frontend)
        print(f"FinLit Sandbox is ready at {HOME}")
        if open_browser:
            try:
                os.startfile(HOME)
            except OSError:
                print("Open the address above in your browser.")
        if children:
            print("Keep this window open. Press Ctrl+C to stop services started here.")
            while all(child.poll() is None for child in children):
                time.sleep(1)
            raise RuntimeError("A service stopped. Check the output above.")
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true", help="Skip opening the default browser.")
    try:
        run(not parser.parse_args().no_browser)
    except KeyboardInterrupt:
        print("FinLit stopped.")
    except (ImportError, OSError, RuntimeError) as error:
        print(f"FinLit: {error}")
        sys.exit(1)
