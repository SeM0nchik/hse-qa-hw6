"""Run the required checks and record their unfiltered console output."""

import argparse
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

CHECKS = (
    ("Black", ("black", "--check", "--diff", "src", "tests", "scripts")),
    ("Flake8", ("flake8", "src", "--extend-ignore=CCR001")),
    (
        "Когнитивная сложность",
        ("flake8", "src", "--select=CCR001", "--max-cognitive-complexity=7"),
    ),
    ("Pyrefly", ("pyrefly", "check", "--config", "pyrefly.toml")),
    ("Vulture", ("vulture", "src")),
    ("Bandit", ("bandit", "-r", "src")),
    ("pytest", ("pytest", "-q", "-rs")),
)


def command_for(args: tuple[str, ...]) -> tuple[str, ...]:
    tool, *options = args
    if tool == "pyrefly":
        executable = Path(sys.executable).parent / (
            "pyrefly.exe" if os.name == "nt" else "pyrefly"
        )
        return (str(executable), *options)
    return (sys.executable, "-m", tool, *options)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("static-analysis.md"))
    report = parser.parse_args().output
    report.parent.mkdir(parents=True, exist_ok=True)

    repo_root = Path(__file__).resolve().parents[1]
    revision = os.environ.get("GITHUB_SHA")
    report.write_text(
        "# Фактический отчёт о проверках\n\n"
        f"Python {sys.version.split()[0]} · {sys.platform}\n\n"
        + (f"Ревизия GitHub Actions: `{revision}`.\n\n" if revision else ""),
        encoding="utf-8",
    )
    env = {**os.environ, "NO_COLOR": "1", "PYTHONIOENCODING": "utf-8"}
    for index, (title, args) in enumerate(CHECKS, start=1):
        command = shlex.join(args)
        print(f"[{index}/{len(CHECKS)}] {command}", flush=True)
        result = subprocess.run(
            command_for(args),
            cwd=repo_root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        output = result.stdout.rstrip()
        if output:
            print(output, flush=True)
        fence_length = (
            max((len(run) for run in re.findall(r"`+", output)), default=0) + 1
        )
        fence = "`" * max(3, fence_length)
        with report.open("a", encoding="utf-8") as file:
            file.write(
                f"## {index}. {title}\n\nКоманда: `{command}`\n\n"
                f"Код возврата: **{result.returncode}**.\n\n"
            )
            if output:
                file.write(f"{fence}text\n{output}\n{fence}\n\n")
            else:
                file.write("Консольный вывод пуст.\n\n")
        if result.returncode:
            return (
                result.returncode if result.returncode > 0 else 128 - result.returncode
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
