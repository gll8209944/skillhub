"""TC-23-03 / TC-23-04: DOC-ICR Gate 校验脚本行为。"""

from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
CHECK_SCRIPT = REPO_ROOT / "tools" / "check_doc_icr.py"
W5_ICR = REPO_ROOT / "docs" / "W5" / "W5_实现与文档一致性检查报告_v1.0.md"
SH19_STANDALONE = REPO_ROOT / "docs" / "W5" / "SH-19" / "SH-19_实现一致性检查报告_v1.0.md"


def _run_check(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECK_SCRIPT), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )


@pytest.mark.skipif(not CHECK_SCRIPT.is_file(), reason="check_doc_icr.py missing")
def test_tc_23_04_gate_pass_w5_icr_sections() -> None:
    for task in ("SH-19", "SH-20", "SH-21", "SH-22", "SH-23", "SH-25"):
        r = _run_check("--report", str(W5_ICR), "--task", task)
        assert r.returncode == 0, (task, r.stdout, r.stderr)


@pytest.mark.skipif(not SH19_STANDALONE.is_file(), reason="SH-19 ICR missing")
def test_tc_23_04_standalone_sh19_icr() -> None:
    r = _run_check("--report", str(SH19_STANDALONE), "--standalone")
    assert r.returncode == 0, (r.stdout, r.stderr)


@pytest.mark.skipif(not CHECK_SCRIPT.is_file(), reason="check_doc_icr.py missing")
def test_tc_23_03_gate_fail_missing_sections(tmp_path: Path) -> None:
    bad = tmp_path / "bad.md"
    bad.write_text(
        textwrap.dedent(
            """
            ## SH-99 — incomplete

            ### 需求来源
            only one section
            """
        ),
        encoding="utf-8",
    )
    r = _run_check("--report", str(bad), "--task", "SH-99")
    assert r.returncode == 1


@pytest.mark.skipif(not CHECK_SCRIPT.is_file(), reason="check_doc_icr.py missing")
def test_tc_23_03_gate_fail_missing_task_heading(tmp_path: Path) -> None:
    body = tmp_path / "nosection.md"
    body.write_text("# no task\n", encoding="utf-8")
    r = _run_check("--report", str(body), "--task", "SH-00")
    assert r.returncode == 1
