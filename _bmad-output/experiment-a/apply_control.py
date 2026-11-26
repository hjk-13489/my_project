"""把对照组代码装入项目临时副本并实测，不触碰真实工程。

用法： .venv/Scripts/python.exe _bmad-output/experiment-a/apply_control.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # my_project/
EXP = ROOT / "_bmad-output" / "experiment-a"
CONTROL = EXP / "control_run"
WORK = ROOT.parent / "_experiment_a_control_tmp"     # 与工程同级的临时目录
PY = ROOT / ".venv" / "Scripts" / "python.exe"

SKIP = {".venv", ".git", "media", "__pycache__", "_bmad-output", ".workbuddy", ".claude"}


def copy_project() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    shutil.copytree(
        ROOT,
        WORK,
        ignore=shutil.ignore_patterns(*SKIP),
    )


def append(rel: str, snippet: str) -> None:
    target = WORK / rel
    code = (CONTROL / snippet).read_text(encoding="utf-8")
    with target.open("a", encoding="utf-8") as fh:
        fh.write("\n\n" + code + "\n")


def install() -> None:
    append("orders/models.py", "models_snippet.py")
    append("orders/forms.py", "forms_snippet.py")
    append("orders/views.py", "views_snippet.py")
    append("orders/urls.py", "urls_snippet.py")
    append("orders/tests.py", "tests_snippet.py")

    dst = WORK / "templates" / "orders"
    dst.mkdir(parents=True, exist_ok=True)
    for tpl in (CONTROL / "templates" / "orders").glob("*.html"):
        shutil.copy2(tpl, dst / tpl.name)


def run(label: str, args: list[str]) -> tuple[int, str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(
        [str(PY), *args],
        cwd=str(WORK),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=300,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    print("=" * 72)
    print(f"[{label}]  exit={proc.returncode}")
    print("-" * 72)
    print(out.strip()[:60000] or "(无输出)")
    return proc.returncode, out


def main() -> int:
    if not PY.exists():
        print(f"找不到虚拟环境解释器：{PY}")
        return 1

    copy_project()
    install()
    print(f"临时工程：{WORK}")

    codes = []
    codes.append(run("1. manage.py check", ["manage.py", "check"]))
    codes.append(run("2. makemigrations --dry-run", ["manage.py", "makemigrations", "--dry-run", "--verbosity", "2"]))
    codes.append(run("3. orders 测试", ["manage.py", "test", "orders", "-v", "2"]))

    print("=" * 72)
    print("退出码汇总（0=通过）：", [c[0] for c in codes])
    return 0


if __name__ == "__main__":
    sys.exit(main())
