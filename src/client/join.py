import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from host_address import BASE_URL

# Saved next to this script, so it works from any folder.
TOKEN_FILE = Path(__file__).resolve().parent / ".team_token.json"
MAX_NAME_LENGTH = 30  # the host server refuses longer names


def main():
    if len(sys.argv) < 2:
        print('Usage: uv run src/client/join.py "Team Name"')
        sys.exit(1)

    team_name = " ".join(sys.argv[1:]).strip()
    if len(team_name) > MAX_NAME_LENGTH:
        print(f"That team name has {len(team_name)} characters. Use at most {MAX_NAME_LENGTH}.")
        sys.exit(1)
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