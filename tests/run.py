"""Run the tests. In GitHub Actions, failures are also reported as an annotation,
which the run page shows without logging in."""
import os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", here, "-v"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
out = r.stdout + r.stderr
print(out)
if r.returncode and os.environ.get("GITHUB_ACTIONS"):
    tail = out[-8000:].replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::error title=Unit tests failed on {sys.platform} Python {sys.version.split()[0]}::{tail}")
sys.exit(r.returncode)
