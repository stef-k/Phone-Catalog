"""Exercise the actual CMD files without requiring a packaged server for source checks."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


@pytest.mark.skipif(sys.platform != "win32", reason="Requires Windows CMD")
def test_windows_launchers(tmp_path):
    program = tmp_path / "Κατάλογος 2"
    program.mkdir()
    data = tmp_path / "Τοπικά δεδομένα"
    launchers = {"run.cmd": "--open-browser", "run-scheduled.cmd": "--scheduled"}

    def launch(name):
        command = f'cmd.exe /d /s /c ""{program / name}" --data-dir "{data}""'
        return subprocess.run(command, cwd=tmp_path, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=10)

    for name in launchers:
        shutil.copyfile(Path(__file__).resolve().parents[1] / name, program / name)
        failed = launch(name)
        assert failed.returncode == 2 and b"Katalogos.exe" in failed.stderr

    # A disposable .NET Framework console executable records Windows argv losslessly.
    compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    source = tmp_path / "Args.cs"
    source.write_text('''class Args {
        static int Main(string[] args) {
            System.IO.File.WriteAllLines(System.AppDomain.CurrentDomain.BaseDirectory + "args.txt", args);
            return 37;
        }
    }''', encoding="ascii")
    subprocess.run([compiler, "/out:Katalogos.exe", source], cwd=program, check=True, timeout=30)
    for name, flag in launchers.items():
        assert launch(name).returncode == 37
        assert (program / "args.txt").read_text(encoding="utf-8-sig").splitlines() == [
            flag, "--data-dir", str(data),
        ]
    assert not (program / "logs").exists()
