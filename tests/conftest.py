import os
import sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "BACKEND"))

# Tests never talk to Hopsworks, Groq or GitHub
os.environ["DISABLE_HOPSWORKS"] = "1"
# The tests must not write into the real log file of the project
import tempfile
os.environ["AGENT_LOG_PATH"] = os.path.join(tempfile.mkdtemp(), "agents.log")
os.environ["LLM_DISABLED"] = ""
# The tests never call the Open-Meteo API (gap filling has its own test)
os.environ["GAP_FILL_DISABLED"] = "1"
# Set (empty) before the code is imported, so that load_dotenv() does not
# put the keys of a local .env file into the tests
for name in ("GROQ_API_KEY", "HOPSWORKS_API_KEY", "GITHUB_TOKEN",
             "GH_DISPATCH_TOKEN", "GITHUB_REPOSITORY"):
    os.environ[name] = ""

import pytest


@pytest.fixture(autouse=True)
def workdir(tmp_path, monkeypatch):
    # Every test works in an empty folder (the code uses relative paths)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ARTIFACT_DIR", str(tmp_path / "artifacts"))

    from monitoring import store
    store.reset_buffer()
    yield
    store.reset_buffer()