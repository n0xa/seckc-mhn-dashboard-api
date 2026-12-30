"""Tests for dionaea event transformers against the unsupported.json fixture.

Loads real captured events (JSONL) and verifies that every event type used by
the CHN honeypot stack transforms into the format expected by the
seckc-encom-boardroom visualization.
"""
import json

import pytest

from seckc_mhn_api.feeds.transformers import transform_event


@pytest.fixture(scope="module")
def unsupported_events(load_jsonl):
    return load_jsonl("unsupported.json")


def test_fixture_loads(unsupported_events):
    assert len(unsupported_events) > 0


def test_all_events_transform_without_error(unsupported_events):
    """Batch-transform every captured event; none may raise."""
    errors = []
    for i, event in enumerate(unsupported_events):
        try:
            transform_event(event.copy())
        except Exception as e:  # noqa: BLE001 - we want to report, not propagate
            errors.append(f"event #{i + 1} ({event.get('event_type', '?')}): {e}")
    assert not errors, "Transformation errors:\n" + "\n".join(errors)


@pytest.mark.parametrize("event_type", [
    "Dionaea connection event",
    "FTP login event",
    "MSSQL login event",
    "Download with file hash",
])
def test_event_type_has_visualization_fields(unsupported_events, event_type):
    """One sample of each event type must carry the fields the board draws."""
    sample = next(e for e in unsupported_events if e.get("event_type") == event_type)
    transformed = transform_event(sample.copy())

    has_ip = any(k in transformed for k in ("peerIP", "attackerIP", "remote_host"))
    has_port = "hostPort" in transformed or "victimPort" in transformed
    has_activity = "loggedin" in transformed or "connectionType" in transformed

    assert has_ip, f"{event_type}: missing IP field"
    assert has_port, f"{event_type}: missing port field"
    assert has_activity, f"{event_type}: missing activity field"


def test_dionaea_connection_maps_fields(unsupported_events):
    sample = next(e for e in unsupported_events
                  if e.get("event_type") == "Dionaea connection event")
    transformed = transform_event(sample.copy())

    assert transformed["peerIP"] == sample["remote_host"]
    assert transformed["victimIP"] == sample["local_host"]
    assert isinstance(transformed["hostPort"], int)
    assert transformed["connectionType"] == sample.get("connection_type")


def test_ftp_login_records_credentials(unsupported_events):
    sample = next(e for e in unsupported_events
                  if e.get("event_type") == "FTP login event")
    transformed = transform_event(sample.copy())

    assert transformed["loggedin"] == [sample["username"], sample["password"]]
    assert transformed["protocol"] == "ftp"
    assert transformed["connectionType"] == "FTP login"


def test_download_records_md5(unsupported_events):
    sample = next(e for e in unsupported_events
                  if e.get("event_type") == "Download with file hash")
    transformed = transform_event(sample.copy())

    assert transformed["loggedin"][1] == sample["md5"]
    assert transformed["connectionType"] == "Malware download"


def test_transform_does_not_mutate_input(unsupported_events):
    sample = unsupported_events[0]
    before = json.dumps(sample, sort_keys=True)
    transform_event(sample)
    assert json.dumps(sample, sort_keys=True) == before