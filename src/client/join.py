import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = os.getenv("WORKSHOP_SERVER_URL", "http://localhost:8000").rstrip("/")
# Saved next to this script, so it works from any folder.
TOKEN_FILE = Path(__file__).resolve().parent / ".team_token.json"


def main():
    if len(sys.argv) < 2:
        print('Usage: uv run src/client/join.py "Team Name"')
        sys.exit(1)

    team_name = " ".join(sys.argv[1:]).strip()
    payload = json.dumps({"team_name": team_name}).encode("utf-8")

    req = urllib.request.Request(
        f"{BASE_URL}/api/join",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        print(f"Error ({e.code}): {err_body}")
        sys.exit(1)
    except Exception as e:
        print(f"Connection failed to {BASE_URL}: {e}")
        sys.exit(1)

    TOKEN_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Joined as '{data['team_name']}'! Token saved to {TOKEN_FILE}.")


if __name__ == "__main__":
    main()