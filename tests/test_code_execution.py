"""Tests for the Python tool: the time limit really stops the code and everything it started."""

import json
import time

import psutil
import pytest

from server.tools.code_execution import execute_code_tool


def run(code, **extra):
    return json.loads(execute_code_tool("execute_python_code", {"code": code, **extra}))


def test_output_and_result():
    data = run("print('hello')\nsum(range(5))")
    assert (data["status"], data["stdout"], data["result"]) == ("success", "hello\n", "10")


def test_last_line_runs_once():
    assert run("seen = []\nseen.append(1) or len(seen)")["result"] == "1"
    assert run("print('once')")["stdout"] == "once\n"


def test_plot():
    assert len(run("plt.plot([1, 2])\nprint('drawn')")["plots"]) == 1


def test_errors_are_reported():
    assert run("1 / 0")["error_type"] == "ZeroDivisionError"
    assert run("def f(:")["error_type"] == "SyntaxError"
    assert run("import os\nos._exit(3)")["error_type"] == "ProcessError"


def test_endless_loop_is_stopped():
    start = time.time()
    data = run("while True:\n    pass", timeout=3)
    assert data["error_type"] == "TimeoutError"
    assert time.time() - start < 6


@pytest.mark.parametrize("new_session", [False, True])
def test_child_processes_are_stopped(tmp_path, new_session):
    note = tmp_path / "pid"
    code = f"""import subprocess, sys
child = subprocess.Popen([sys.executable, '-c', 'while True: pass'], start_new_session={new_session})
open({str(note)!r}, 'w').write(str(child.pid))
while True:
    pass"""
    assert run(code, timeout=5)["error_type"] == "TimeoutError"
    time.sleep(0.5)
    pid = int(note.read_text())
    assert not psutil.pid_exists(pid) or psutil.Process(pid).status() == psutil.STATUS_ZOMBIE


@pytest.mark.parametrize("timeout", [0, -1, "soon", None, float("nan")])
def test_bad_time_limit_is_refused(timeout):
    assert run("1", timeout=timeout)["error_type"] == "ValueError"
