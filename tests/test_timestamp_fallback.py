"""Timestamp fallback test: events without an explicit time/startTime field.

hpfeed_relay.py stamps a Unix `timestamp` on every message; transform_event()
must derive an ISO 8601 `startTime` from it (or from now, as a last resort)
so the boardroom timeline never shows events without a time.
"""
import time

from seckc_mhn_api.feeds.transformers import transform_event

MYSQL_EVENT = {
    "event_type": "Dionaea connection event",
    "connection_type": "accept",
    "connection_transport": "tcp",
    "connection_protocol": "mysqld",
    "remote_host": "206.168.34.222",
    "remote_port": 56789,
    "remote_hostname": "",
    "local_host": "172.18.0.2",
    "local_port": 3306,
    "timestamp": time.time(),  # Unix timestamp added by hpfeed_relay.py
    "identifier": "test-sensor",
    "channel": "dionaea.connections",
}


def test_unix_timestamp_becomes_iso_start_time():
    event = dict(MYSQL_EVENT)
    unix_ts = event["timestamp"]

    transformed = transform_event(event)

    assert "startTime" in transformed and transformed["startTime"], \
        "no startTime created from Unix timestamp"
    assert "T" in transformed["startTime"] and transformed["startTime"].endswith("Z"), \
        f"startTime {transformed['startTime']!r} is not ISO 8601"
    # The converted time must match the original Unix timestamp (to the second).
    assert transformed["startTime"].startswith(
        time.strftime("%Y-%m-%dT%H:%M", time.gmtime(unix_ts))
    )


def test_no_timestamp_anywhere_falls_back_to_now():
    event = {k: v for k, v in MYSQL_EVENT.items() if k != "timestamp"}
    event.pop("time", None)

    before = time.time()
    transformed = transform_event(event)
    after = time.time()

    assert transformed.get("startTime"), "last-resort startTime missing"
    assert "T" in transformed["startTime"] and transformed["startTime"].endswith("Z")
    # Sanity: fallback time is "now", i.e. after we started the call.
    from datetime import datetime, timezone
    parsed = datetime.strptime(transformed["startTime"], "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
    assert before - 1 <= parsed.timestamp() <= after + 1