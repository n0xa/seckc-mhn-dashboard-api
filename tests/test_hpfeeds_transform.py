"""Transform tests against real HPFeeds broker output (hpfeeds-out.json).

Covers the event types that originally broke the boardroom visualization:
'SMB DCERPC bind event' and 'Download offer event' (saddr/daddr format with
no event-specific transformer).
"""
import pytest

from seckc_mhn_api.feeds.transformers import transform_event


@pytest.fixture(scope="module")
def hpfeeds_events(load_jsonl):
    return load_jsonl("hpfeeds-out.json")


def test_fixture_loads(hpfeeds_events):
    assert len(hpfeeds_events) > 0


@pytest.mark.parametrize("event_type", ["SMB DCERPC bind event", "Download offer event"])
def test_problem_event_types_get_required_fields(hpfeeds_events, event_type):
    samples = [e for e in hpfeeds_events if e.get("event_type") == event_type]
    assert samples, f"fixture contains no {event_type} events"

    for event in samples:
        transformed = transform_event(event.copy())
        assert transformed.get("peerIP"), f"{event_type}: missing peerIP"
        assert transformed.get("hostPort"), f"{event_type}: missing hostPort"
        assert transformed.get("startTime"), f"{event_type}: missing startTime"


def test_all_hpfeeds_events_transform(hpfeeds_events):
    errors = []
    for i, event in enumerate(hpfeeds_events):
        try:
            transform_event(event.copy())
        except Exception as e:  # noqa: BLE001
            errors.append(f"event #{i + 1}: {e}")
    assert not errors, "Transformation errors:\n" + "\n".join(errors)


def test_smb_bind_infers_protocol(hpfeeds_events):
    sample = next(e for e in hpfeeds_events
                  if e.get("event_type") == "SMB DCERPC bind event")
    transformed = transform_event(sample.copy())

    assert transformed["peerIP"] == sample["saddr"]
    assert transformed["victimIP"] == sample["daddr"]
    assert transformed["hostPort"] == int(sample["dport"])
    assert transformed["protocol"] == "smb"
    assert transformed["connectionType"] == "Protocol negotiation"


def test_download_offer_connection_type(hpfeeds_events):
    sample = next(e for e in hpfeeds_events
                  if e.get("event_type") == "Download offer event")
    transformed = transform_event(sample.copy())

    assert transformed["connectionType"] == "Download offer"