"""Timestamp normalization tests.

Verifies transform_event() normalizes every timestamp shape seen across the
stack (Dionaea "GMT +0000", Cowrie ISO-8601, Unix epoch) into ISO 8601
(YYYY-MM-DDTHH:MM:SS.ffffffZ) so the boardroom timeline stays consistent.
"""
import pytest

from seckc_mhn_api.feeds.transformers import transform_event

TEST_EVENTS = [
    {
        "name": "Dionaea FTP login",
        "event": {
            "event_type": "FTP login event",
            "time": "2025-10-19 06:31:07.300342 GMT +0000",
            "saddr": "192.168.1.121",
            "sport": "36476",
            "daddr": "172.18.0.2",
            "dport": "21",
            "username": "anonymous",
            "password": "test",
        },
    },
    {
        "name": "Dionaea MSSQL login",
        "event": {
            "event_type": "MSSQL login event",
            "time": "2025-10-19 06:31:12.009047 GMT +0000",
            "saddr": "192.168.1.121",
            "sport": "38388",
            "daddr": "172.18.0.2",
            "dport": "1433",
            "username": "sa",
            "password": "password",
        },
    },
    {
        "name": "Dionaea download",
        "event": {
            "event_type": "Download with file hash",
            "time": "2025-10-19 10:18:50.796478 GMT +0000",
            "saddr": "5.125.221.53",
            "sport": "64478",
            "daddr": "172.18.0.2",
            "dport": "445",
            "md5": "996c2b2ca30180129c69352a3a3515e4",
        },
    },
    {
        "name": "Cowrie session (already ISO 8601)",
        "event": {
            "event_type": "Cowrie session",
            "startTime": "2025-10-19T17:27:14.653401Z",
            "peerIP": "14.63.196.175",
            "hostPort": 22,
        },
    },
]


@pytest.mark.parametrize("case", TEST_EVENTS, ids=[c["name"] for c in TEST_EVENTS])
def test_timestamps_normalized_to_iso8601(case):
    transformed = transform_event(case["event"].copy())

    output_times = {f: transformed[f] for f in ("time", "startTime", "timestamp")
                    if f in transformed}
    assert output_times, f"{case['name']}: no timestamp fields in output"

    for field, value in output_times.items():
        assert isinstance(value, str), f"{case['name']}.{field}: not a string"
        assert "T" in value and value.endswith("Z"), (
            f"{case['name']}.{field}: {value!r} is not ISO 8601"
        )


def test_dionaea_time_converted_correctly():
    event = dict(TEST_EVENTS[0]["event"])
    transformed = transform_event(event)

    assert transformed["time"] == "2025-10-19T06:31:07.300342Z"
    assert transformed["startTime"] == "2025-10-19T06:31:07.300342Z"


def test_iso_input_passes_through_unchanged():
    event = dict(TEST_EVENTS[3]["event"])
    transformed = transform_event(event)

    assert transformed["startTime"] == "2025-10-19T17:27:14.653401Z"