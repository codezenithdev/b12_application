
import os
import json
import hmac
import hashlib
from datetime import datetime, timezone

import requests


B12_ENDPOINT = "https://b12.io/apply/submission"


def iso8601_utc_now_millis() -> str:

    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def canonical_json_bytes(payload: dict) -> bytes:

    body_str = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return body_str.encode("utf-8")


def hmac_sha256_hex(secret: str, msg: bytes) -> str:
    mac = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256)
    return mac.hexdigest()


def main() -> int:
    name = os.environ.get("B12_NAME")
    email = os.environ.get("B12_EMAIL")
    resume_link = os.environ.get("B12_RESUME_LINK")
    repository_link = os.environ.get("B12_REPOSITORY_LINK")
    action_run_link = os.environ.get("B12_ACTION_RUN_LINK")

    missing = [k for k, v in {
        "B12_NAME": name,
        "B12_EMAIL": email,
        "B12_RESUME_LINK": resume_link,
        "B12_REPOSITORY_LINK": repository_link,
        "B12_ACTION_RUN_LINK": action_run_link,
    }.items() if not v]

    if missing:
        raise SystemExit(f"Missing required env vars: {', '.join(missing)}")

    signing_secret = os.environ.get("B12_SIGNING_SECRET", "hello-there-from-b12")

    payload = {
        "timestamp": iso8601_utc_now_millis(),
        "name": name,
        "email": email,
        "resume_link": resume_link,
        "repository_link": repository_link,
        "action_run_link": action_run_link,
    }

    body = canonical_json_bytes(payload)
    digest = hmac_sha256_hex(signing_secret, body)

    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "X-Signature-256": f"sha256={digest}",
    }

    resp = requests.post(B12_ENDPOINT, data=body, headers=headers, timeout=30)

    if resp.status_code != 200:
        print("POST failed")
        print("Status:", resp.status_code)
        print("Body:", resp.text)
        return 1

    try:
        data = resp.json()
    except Exception:
        print("Expected JSON response but got:", resp.text)
        return 1

    if not data.get("success") or "receipt" not in data:
        print("Unexpected response:", data)
        return 1
    
    print(data["receipt"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
