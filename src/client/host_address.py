"""The address of the workshop's host server, used by join.py and play.py."""

import os
from pathlib import Path

from dotenv import load_dotenv

# The normal address: the organisers' server. A plain IP, because some networks block names like sslip.io.
DEFAULT_ADDRESS = "https://92.4.216.197"

# A WORKSHOP_SERVER_URL line in .env wins, in case the address has to change on the day.
load_dotenv(Path(__file__).resolve().parents[2] / ".env", encoding="utf-8-sig")
BASE_URL = (os.getenv("WORKSHOP_SERVER_URL") or DEFAULT_ADDRESS).strip().rstrip("/")
