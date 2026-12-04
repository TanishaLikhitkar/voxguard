
import argparse
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable


def run_script(script, extra_args=None):
    command = [PYTHON, str(ROOT / script)]

    if extra_args:
        command.extend(extra_args)

    subprocess.run(command, cwd=ROOT, check=True)


def run_tests():
    subprocess.run(
        [PYTHON, "-m", "pytest", "tests", "-v"],
        cwd=ROOT,
        check=True,
        env={
            **os.environ,
            "PYTHONPATH": str(ROOT / "src"),
        },
    )


def main():
    parser = argparse.ArgumentParser(
        description="VoxGuard - AI Voice Agent Safety & Invariant Verification"
    )

    parser.add_argument(
        "command",
        nargs="?",
        choices=["test", "demo", "benchmark", "dashboard"],
        default="dashboard",
        help="Command to execute",
    )

    args = parser.parse_args()

    os.environ["PYTHONPATH"] = str(ROOT / "src")

    try:
        if args.command == "test":
            run_tests()

        elif args.command == "demo":
            run_script("scripts/generate_demo_data.py")

        elif args.command == "benchmark":
            run_script("scripts/benchmark.py")

        elif args.command == "dashboard":
            print("Preparing VoxGuard demonstration data...")
            run_script("scripts/generate_demo_data.py")

            print("\nStarting VoxGuard Dashboard...")
            print("Open http://localhost:8000/")
            run_script("scripts/dashboard_server.py")

    except subprocess.CalledProcessError as error:
        print(f"\nVoxGuard command failed with exit code {error.returncode}.")
        sys.exit(error.returncode)

    except KeyboardInterrupt:
        print("\nVoxGuard stopped.")


if __name__ == "__main__":
    main()
