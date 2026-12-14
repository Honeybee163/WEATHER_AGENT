# """
# Retraining requests of the Drift Agent.

# create_request() records the request (Feature Store + local copy) and starts
# the training workflow on GitHub Actions through the workflow_dispatch API.
# When GitHub is not configured the request stays "pending" and the daily
# training run handles it, so a request is never lost.
# """

# import os
# import logging
# import requests
# import pandas as pd

# from monitoring import store

# logger = logging.getLogger("retraining")

# TRAINING_WORKFLOW_FILE = os.getenv("TRAINING_WORKFLOW_FILE", "train.yml")

# # A pending request older than this is treated as lost, so that one
# # failed dispatch cannot block all later requests
# PENDING_EXPIRES_HOURS = 26


# # ---------------------------------------
# # Requests in the Feature Store
# # ---------------------------------------

# def latest_requests():

#     requests_df = store.read("retraining_requests")

#     if requests_df.empty:
#         return requests_df

#     # Same request id = same row, the newest row is its current status.
#     # A finished row has a completion time, a pending row has none: the
#     # empty time sorts first, so "done" wins over "pending" even when the
#     # rows come back in another order (merged mirror files).
#     requests_df = requests_df.copy()

#     requests_df["_rank"] = requests_df["completed_at"].notna().astype(int)

#     return requests_df.sort_values(
#         ["requested_at", "_rank"], kind="stable"
#     ).drop_duplicates(
#         subset=["request_id"], keep="last"
#     ).drop(columns="_rank").reset_index(drop=True)


# def pending_requests():

#     requests_df = latest_requests()

#     if requests_df.empty:
#         return requests_df

#     limit = pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=PENDING_EXPIRES_HOURS)

#     return requests_df[
#         (requests_df["status"] == "pending")
#         & (requests_df["requested_at"] >= limit)
#     ]


# def save_request(request_id, requested_at, drift_type, reason, status,
#                  completed_at=None, note=""):

#     store.append("retraining_requests", {
#         "request_id": request_id,
#         "requested_at": requested_at,
#         "drift_type": drift_type,
#         "reason": reason,
#         "status": status,
#         "completed_at": completed_at,
#         "note": note,
#     })


# # ---------------------------------------
# # Start the training workflow
# # ---------------------------------------

# def dispatch_training(request_id, reason):

#     token = (
#         os.getenv("GH_DISPATCH_TOKEN") or os.getenv("GITHUB_TOKEN") or ""
#     ).strip()

#     repository = os.getenv("GITHUB_REPOSITORY", "").strip()

#     ref = os.getenv("GITHUB_REF_NAME", "main")

#     if not token or not repository:
#         return {
#             "ok": False,
#             "note": (
#                 "GitHub is not configured (GITHUB_TOKEN / GITHUB_REPOSITORY), "
#                 "the daily training run will handle the request"
#             ),
#         }

#     url = (
#         f"https://api.github.com/repos/{repository}/actions/workflows/"
#         f"{TRAINING_WORKFLOW_FILE}/dispatches"
#     )

#     try:
#         response = requests.post(
#             url,
#             headers={
#                 "Authorization": f"Bearer {token}",
#                 "Accept": "application/vnd.github+json",
#                 "X-GitHub-Api-Version": "2022-11-28",
#             },
#             json={
#                 "ref": ref,
#                 "inputs": {"reason": reason, "request_id": request_id},
#             },
#             timeout=20
#         )

#         # 204 No Content = the workflow was started
#         if response.status_code == 204:
#             return {"ok": True, "note": "training workflow started on GitHub Actions"}

#         return {
#             "ok": False,
#             "note": (
#                 f"GitHub answered {response.status_code}, the daily "
#                 "training run will handle the request"
#             ),
#         }

#     except requests.exceptions.RequestException as error:

#         logger.error(f"Training dispatch failed - {error}")

#         return {
#             "ok": False,
#             "note": "GitHub could not be reached, the daily training run will handle the request",
#         }


# def create_request(feature_store, event):

#     # feature_store is not used (the tables go through monitoring.store),
#     # it stays in the signature for the Drift Agent
#     pending = pending_requests()

#     # One open request is enough, no new request at every check
#     if not pending.empty:
#         return {
#             "created": False,
#             "request_id": pending.iloc[-1]["request_id"],
#             "dispatch": {"ok": False, "note": "a request is already pending"},
#         }

#     request_id = store.new_id("retrain-")

#     save_request(
#         request_id,
#         event["event_time"],
#         event["drift_type"],
#         event["summary"],
#         "pending"
#     )

#     dispatch = dispatch_training(request_id, "drift")

#     return {"created": True, "request_id": request_id, "dispatch": dispatch}


# def complete_request(request_id, status="done", note=""):

#     if not request_id:
#         return

#     current = latest_requests()

#     row = current[current["request_id"] == request_id]

#     save_request(
#         request_id,
#         row.iloc[0]["requested_at"] if not row.empty else store.now_utc(),
#         row.iloc[0]["drift_type"] if not row.empty else "",
#         row.iloc[0]["reason"] if not row.empty else "",
#         status,
#         completed_at=store.now_utc(),
#         note=note
#     )








"""
Retraining requests of the Drift Agent.

create_request() records the request (Feature Store + local copy) and starts
the training workflow on GitHub Actions through the workflow_dispatch API.
When GitHub is not configured the request stays "pending" and the daily
training run handles it, so a request is never lost.
"""

import os
import logging
import requests
import pandas as pd

from monitoring import store

logger = logging.getLogger("retraining")

TRAINING_WORKFLOW_FILE = os.getenv("TRAINING_WORKFLOW_FILE", "train.yml")

# A pending request older than this is treated as lost, so that one
# failed dispatch cannot block all later requests
PENDING_EXPIRES_HOURS = 26

# After a successful training run, data drift alone does not start another
# one for this many hours (a new season changes the data every day, a
# training run cannot fix that faster than the data arrives). Model drift
# (the forecasts really got worse) ignores the cooldown.
COOLDOWN_HOURS = float(os.getenv("DRIFT_COOLDOWN_HOURS") or "72")


# ---------------------------------------
# Requests in the Feature Store
# ---------------------------------------

def latest_requests():

    requests_df = store.read("retraining_requests")

    if requests_df.empty:
        return requests_df

    # Same request id = same row, the newest row is its current status.
    # A finished row has a completion time, a pending row has none: the
    # empty time sorts first, so "done" wins over "pending" even when the
    # rows come back in another order (merged mirror files).
    requests_df = requests_df.copy()

    requests_df["_rank"] = requests_df["completed_at"].notna().astype(int)

    return requests_df.sort_values(
        ["requested_at", "_rank"], kind="stable"
    ).drop_duplicates(
        subset=["request_id"], keep="last"
    ).drop(columns="_rank").reset_index(drop=True)


def pending_requests():

    requests_df = latest_requests()

    if requests_df.empty:
        return requests_df

    limit = pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=PENDING_EXPIRES_HOURS)

    return requests_df[
        (requests_df["status"] == "pending")
        & (requests_df["requested_at"] >= limit)
    ]


def save_request(request_id, requested_at, drift_type, reason, status,
                 completed_at=None, note=""):

    store.append("retraining_requests", {
        "request_id": request_id,
        "requested_at": requested_at,
        "drift_type": drift_type,
        "reason": reason,
        "status": status,
        "completed_at": completed_at,
        "note": note,
    })


# ---------------------------------------
# Start the training workflow
# ---------------------------------------

def dispatch_training(request_id, reason):

    token = (
        os.getenv("GH_DISPATCH_TOKEN") or os.getenv("GITHUB_TOKEN") or ""
    ).strip()

    repository = os.getenv("GITHUB_REPOSITORY", "").strip()

    ref = os.getenv("GITHUB_REF_NAME", "main")

    if not token or not repository:
        return {
            "ok": False,
            "note": (
                "GitHub is not configured (GITHUB_TOKEN / GITHUB_REPOSITORY), "
                "the daily training run will handle the request"
            ),
        }

    url = (
        f"https://api.github.com/repos/{repository}/actions/workflows/"
        f"{TRAINING_WORKFLOW_FILE}/dispatches"
    )

    try:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            json={
                "ref": ref,
                "inputs": {"reason": reason, "request_id": request_id},
            },
            timeout=20
        )

        # 204 No Content = the workflow was started
        if response.status_code == 204:
            return {"ok": True, "note": "training workflow started on GitHub Actions"}

        return {
            "ok": False,
            "note": (
                f"GitHub answered {response.status_code}, the daily "
                "training run will handle the request"
            ),
        }

    except requests.exceptions.RequestException as error:

        logger.error(f"Training dispatch failed - {error}")

        return {
            "ok": False,
            "note": "GitHub could not be reached, the daily training run will handle the request",
        }


def hours_since_last_training():

    # Hours since the last successful training run, or None
    try:
        runs = store.read("training_runs")
    except Exception:
        return None

    if runs.empty:
        return None

    done = runs[runs["status"] == "ok"]

    if done.empty:
        return None

    last = pd.to_datetime(done["started_at"], utc=True).max()

    return (pd.Timestamp.now(tz="UTC") - last) / pd.Timedelta(hours=1)


def create_request(feature_store, event):

    # feature_store is not used (the tables go through monitoring.store),
    # it stays in the signature for the Drift Agent
    pending = pending_requests()

    # Cooldown: a data-drift-only event right after a training run
    if "model" not in str(event.get("drift_type", "")):

        age = hours_since_last_training()

        if age is not None and age < COOLDOWN_HOURS:

            return {
                "created": False,
                "cooldown": True,
                "request_id": None,
                "dispatch": {
                    "ok": False,
                    "note": (
                        f"cooldown: the last training was {age:.0f} h ago "
                        f"(limit {COOLDOWN_HOURS:.0f} h), no new training run"
                    ),
                },
            }

    # One open request is enough, no new request at every check
    if not pending.empty:
        return {
            "created": False,
            "request_id": pending.iloc[-1]["request_id"],
            "dispatch": {"ok": False, "note": "a request is already pending"},
        }

    request_id = store.new_id("retrain-")

    save_request(
        request_id,
        event["event_time"],
        event["drift_type"],
        event["summary"],
        "pending"
    )

    dispatch = dispatch_training(request_id, "drift")

    return {"created": True, "request_id": request_id, "dispatch": dispatch}


def complete_request(request_id, status="done", note=""):

    if not request_id:
        return

    current = latest_requests()

    row = current[current["request_id"] == request_id]

    save_request(
        request_id,
        row.iloc[0]["requested_at"] if not row.empty else store.now_utc(),
        row.iloc[0]["drift_type"] if not row.empty else "",
        row.iloc[0]["reason"] if not row.empty else "",
        status,
        completed_at=store.now_utc(),
        note=note
    )