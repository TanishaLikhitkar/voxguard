import os
import subprocess
import sys
import time
import venv
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"


def get_venv_python():
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def run(command, env=None):
    print("\n>", " ".join(str(part) for part in command), flush=True)
    subprocess.run(command, cwd=ROOT, env=env, check=True)


def main():
    started = time.perf_counter()

    if sys.version_info[:2] != (3, 12):
        raise SystemExit(
            "VoxGuard requires Python 3.12. "
            "Run this script with: py -3.12 setup_and_run.py"
        )

    if not REQUIREMENTS.is_file():
        raise SystemExit("requirements.txt was not found.")

    python_path = get_venv_python()

    if not python_path.is_file():
        print("Creating the project virtual environment...")
        venv.EnvBuilder(with_pip=True).create(VENV_DIR)
    else:
        print("Using the existing project virtual environment.")

    python_path = get_venv_python()

    print("\nInstalling pinned dependencies...")
    run([
        str(python_path),
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "-r",
        str(REQUIREMENTS),
    ])

    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")

    print("\nRunning the automated test suite...")
    run([
        str(python_path),
        "-m",
        "pytest",
        "tests",
        "-q",
    ], env=env)

    print("\nGenerating sample evaluation data...")
    run([
        str(python_path),
        str(ROOT / "scripts" / "generate_demo_data.py"),
    ], env=env)

    elapsed = time.perf_counter() - started

    print("\nVoxGuard setup and evaluation run completed successfully.")
    print(f"Elapsed time: {elapsed:.2f} seconds")
    print("Sample output: artifacts/audit_log.json")
    print("\nTo launch the dashboard, run:")
    if os.name == "nt":
        print(r".\.venv\Scripts\python.exe run_voxguard.py")
    else:
        print("./.venv/bin/python run_voxguard.py")


if __name__ == "__main__":
    main()