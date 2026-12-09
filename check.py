from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

root = Path(__file__).resolve().parent
spec = json.loads((root / "check.json").read_text(encoding="utf-8"))
command = [sys.executable if item == "{python}" else item for item in spec["command"]]
result = subprocess.run([*command, "sample.json"], cwd=root, check=True, capture_output=True, text=True)
report = json.loads(result.stdout)
assert all(report[key] == value for key, value in spec["expected"].items()), report
invalid = subprocess.run([*command, "check.json"], cwd=root, capture_output=True, text=True)
assert invalid.returncode == 2 and invalid.stderr, "Malformed input was accepted"
print("Sample and invalid input checks passed.")

sample = json.loads((root / "sample.json").read_text(encoding="utf-8"))

def run_case(data, *, error=False, encoding="utf-8"):
    with TemporaryDirectory() as directory:
        fixture = Path(directory) / "case.json"
        if isinstance(data, bytes):
            fixture.write_bytes(data)
        else:
            fixture.write_text(json.dumps(data), encoding=encoding)
        run = subprocess.run([*command, str(fixture)], cwd=root, capture_output=True, text=True)
        if error:
            assert run.returncode == 2, run
            return run.stderr
        assert run.returncode == 0, run.stderr
        return json.loads(run.stdout)


falling = run_case({**sample, "includeNext": True})
assert falling["nextHighIn"] == 9 and falling["nextLowIn"] == 3
rising = run_case({**sample, "elapsed": -3, "includeNext": True})
assert rising["trend"] == "rising" and rising["nextHighIn"] == 3 and rising["nextLowIn"] == 9
low = run_case({**sample, "elapsed": 6, "includeNext": True})
assert low["nextHighIn"] == 6 and low["nextLowIn"] == 12
large = run_case({**sample, "elapsed": 1e308, "period": 1.7e308})
assert 0 < large["phaseDegrees"] < 360 and 2 <= large["height"] <= 6
flat = run_case({**sample, "amplitude": 0, "includeNext": True})
assert flat["nextHighIn"] is None and flat["nextLowIn"] is None
print("Review regression checks passed.")
