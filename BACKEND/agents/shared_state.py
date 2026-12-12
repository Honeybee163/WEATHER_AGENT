import os
import json
import logging
from datetime import datetime, timezone

from monitoring import store


# ---------------------------------------
# Configuration
# ---------------------------------------

STATE_PATH = os.path.join(store.MIRROR_DIR, "agent_state.json")

LOG_PATH = os.getenv("AGENT_LOG_PATH", "logs/agents.log")

# One row in the feature group, updated by every run
STATE_KEY = "latest"


# ---------------------------------------
# Logging (file and screen)
# ---------------------------------------

def get_logger(name):

    os.makedirs(os.path.dirname(LOG_PATH) or ".", exist_ok=True)

    logger = logging.getLogger(name)

    if not logger.handlers:

        logger.setLevel(logging.INFO)

        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )

        for handler in (
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
            logging.StreamHandler()
        ):
            handler.setFormatter(formatter)
            logger.addHandler(handler)

    return logger


# ---------------------------------------
# Shared state of the agents
# ---------------------------------------
# The state is saved in the Feature Store (feature group agent_state),
# because a GitHub Actions runner starts empty every hour. The local copy
# lives in the mirror folder (the `data-mirror` branch on GitHub Actions),
# so it is the fallback when Hopsworks is not available.

def load_local_state():

    if not os.path.exists(STATE_PATH):
        return {}

    with open(STATE_PATH, encoding="utf-8") as file:
        return json.load(file)


def load_remote_state():

    # store.read() uses Hopsworks and falls back to the mirror copy
    try:
        saved = store.read("agent_state")

        if saved.empty:
            return {}

        return json.loads(saved.iloc[-1]["state_json"])

    except Exception as error:

        logging.getLogger("shared_state").warning(
            f"Could not load the state from the Feature Store - {error}"
        )

        return {}


def load_state():

    local = load_local_state()
    remote = load_remote_state()

    # The newest of the two (the local file is older on a fresh runner)
    return max(
        [local, remote],
        key=lambda state: state.get("updated_at", "")
    )


def update_state(state, **changes):

    state.update(changes)

    # UTC, so a GitHub runner and a laptop can be compared
    state["updated_at"] = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)

    with open(STATE_PATH, "w", encoding="utf-8") as file:
        json.dump(state, file, indent=2, default=str)

    # Sent to the Feature Store when the run calls store.flush()
    store.replace_buffered("agent_state", {
        "state_key": STATE_KEY,
        "updated_at": store.now_utc(),
        "state_json": store.json_dumps(state),
    })

    return state
