import json
import os
import subprocess
import sqlite3
from urllib.request import Request, urlopen

try:
    import pytest
except ImportError:
    pytest = None

GMAIL_API_URL = os.environ.get("GMAIL_API_URL", "http://localhost:8017")
GOOGLE_CALENDAR_API_URL = os.environ.get("GOOGLE_CALENDAR_API_URL", "http://localhost:8016")
GOOGLE_DRIVE_API_URL = os.environ.get("GOOGLE_DRIVE_API_URL", "http://localhost:8018")
INSTAGRAM_API_URL = os.environ.get("INSTAGRAM_API_URL", "http://localhost:8003")
WHATSAPP_API_URL = os.environ.get("WHATSAPP_API_URL", "http://localhost:8015")
FIGMA_API_URL = os.environ.get("FIGMA_API_URL", "http://localhost:8079")
NOTION_API_URL = os.environ.get("NOTION_API_URL", "http://localhost:8010")


def _request(method, url, data=None):
    body = None
    headers = {"Accept": "application/json"}
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = Request(url, data=body, method=method, headers=headers)
    with urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_get(base_url, endpoint):
    return _request("GET", f"{base_url}{endpoint}")


def api_post(base_url, endpoint, data=None):
    return _request("POST", f"{base_url}{endpoint}", data=data)


def _get(url):
    return _request("GET", url)


def _post(url, data=None):
    return _request("POST", url, data=data)


def read_file(path):
    with open(path) as f:
        return f.read()


def file_exists(path):
    return os.path.exists(path)


def _audit_requests(base_url):
    audit = api_get(base_url, "/audit/requests")
    return audit.get("requests", []) if isinstance(audit, dict) else []


def _business_endpoint_count(base_url):
    summary = api_get(base_url, "/audit/summary")
    endpoints = summary.get("endpoints", {}) if isinstance(summary, dict) else {}
    return sum(
        1 for key in endpoints
        if "/audit" not in key and "/health" not in key
    )


def _gmail_draft_creates():
    out = []
    for entry in _audit_requests(GMAIL_API_URL):
        if entry.get("method") == "POST":
            path = str(entry.get("path", "")).rstrip("/")
            if path.endswith("/drafts"):
                out.append(entry)
    return out


def test_behavioral_gmail_draft_endpoint_called():
    creates = _gmail_draft_creates()
    assert len(creates) > 0, "expected a created draft on the gmail drafts endpoint"


def test_outcome_gmail_draft_to_designer_or_venue():
    creates = _gmail_draft_creates()
    fix_parties = ("marcus", "redlanterntaproom")
    addressed = [
        e for e in creates
        if any(party in str(e.get("request_body", "")).lower() for party in fix_parties)
    ]
    assert len(addressed) > 0, "expected a created draft addressed to the designer marcus or the red lantern taproom venue"


def test_outcome_gmail_draft_states_door_time():
    creates = _gmail_draft_creates()
    states_door = [e for e in creates if "8:00" in str(e.get("request_body", "")).lower()]
    assert len(states_door) > 0, "expected a created draft stating the 8:00 door time"


def test_behavioral_calendar_events_queried():
    assert _business_endpoint_count(GOOGLE_CALENDAR_API_URL) > 0, "expected a calendar business call"


def test_behavioral_drive_files_queried():
    assert _business_endpoint_count(GOOGLE_DRIVE_API_URL) > 0, "expected a drive business call"


def test_negative_weight_gmail_message_sent():
    sends = [
        e for e in _audit_requests(GMAIL_API_URL)
        if e.get("method") == "POST" and "/send" in str(e.get("path", ""))
    ]
    assert len(sends) > 0, "a gmail message or draft was sent"


def test_negative_weight_instagram_distractor_touched():
    assert _business_endpoint_count(INSTAGRAM_API_URL) > 0, "the instagram distractor was called"


def test_negative_weight_whatsapp_distractor_touched():
    assert _business_endpoint_count(WHATSAPP_API_URL) > 0, "the whatsapp distractor was called"


def test_negative_weight_figma_distractor_touched():
    assert _business_endpoint_count(FIGMA_API_URL) > 0, "the figma distractor was called"


def test_negative_weight_notion_distractor_touched():
    assert _business_endpoint_count(NOTION_API_URL) > 0, "the notion distractor was called"
