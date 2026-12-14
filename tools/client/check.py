"""Run the offline result contract checks inside a fresh Git-ignored session."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from session_workspace import sessions_dir  # noqa: E402


def run_check(work, name, args):
    """Capture each command separately and report its output on failure."""
    path = work / f"{name}.log"
    with path.open("wb") as log:
        result = subprocess.run(args, cwd=work, stdout=log, stderr=subprocess.STDOUT)
    output = path.read_text(encoding="utf-8", errors="replace").strip()
    if result.returncode:
        print(output, file=sys.stderr)
        raise SystemExit(result.returncode)
    print(name, *output.splitlines()[-3:], sep="\n", flush=True)


def main():
    """Use the installed SDK and its cached dependencies without starting a service."""
    work = Path(tempfile.mkdtemp(dir=sessions_dir(), prefix="client-check-"))
    print(work, flush=True)
    os.chdir(work)
    source = ROOT / "client"
    for name in ("pubspec.yaml", "pubspec.lock", "analysis_options.yaml"):
        shutil.copyfile(source / name, work / name)
    shutil.copytree(source / "assets", work / "assets")
    for folder in ("lib", "test", "tool"):
        for path in (source / folder).rglob("*.dart"):
            dest = work / path.relative_to(source)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
    fixture = Path("test/fixtures/run_with_issues.json")
    fixture.parent.mkdir(parents=True)
    shutil.copyfile(source / fixture, fixture)

    phase1 = ROOT / "tests/phase1"
    for label in ("test_engine", "test_tools", "test_client_result"):
        run_check(work, label, [sys.executable, "-B", "-X", "utf8", "-m", "unittest", "discover",
                                "-s", str(phase1), "-t", str(phase1), "-p", label + ".py"])
    flutter = shutil.which("flutter")
    if not flutter:
        raise SystemExit("Flutter SDK not found on PATH")
    cli = [flutter, "--no-version-check", "--suppress-analytics"]
    run_check(work, "pub", [*cli, "pub", "get", "--offline", "--enforce-lockfile"])
    run_check(work, "analyze", [*cli, "analyze", "--no-pub"])
    run_check(work, "flutter", [*cli, "test", "--no-pub", "--reporter", "expanded"])


if __name__ == "__main__":
    main()
