# Security Notes — seckc-mhn-dashboard-api

Findings from the 2.3.0 refresh audit (2026-12-30). Items marked **fixed** were
changed in this cycle; items marked **documented** are left as-is deliberately.

## Fixed

### SECRET_KEY default (`seckc_mhn_api/api_base.py`)
Previously defaulted to the hardcoded string `dev-secret-key-change-me`, which
is public in this repo — anyone could forge Flask session cookies. Now:

- `SECRET_KEY` env var is used when set (set it in `seckc_mhn_api.env` /
  Docker Compose env for stable keys across restarts).
- When unset, a strong random key (`secrets.token_hex(32)`) is generated per
  boot with a warning. The API is stateless apart from Socket.IO (no
  server-side session store), so a rotating key is acceptable; set the env var
  anyway if you add sessions.

## Documented (unchanged by design)

### CORS `origins="*"` (`seckc_mhn_api/api_base.py`)
Both Flask-CORS and Socket.IO are configured with wildcard origins, and
`Authorization`/`Cookie` headers are allowed. The boardroom dashboard is
expected to be served from a different origin (or same host behind nginx), so
a wildcard was chosen for convenience. Consequences:

- Any website can read API responses from a victim's browser (no credential
  gating on most endpoints anyway).
- Socket.IO accepts connections from any origin.

If the dashboard gets a stable origin, tighten to
`CORS(APP, origins="https://dashboard.example.org", ...)` and
`SocketIO(APP, cors_allowed_origins="https://dashboard.example.org", ...)`.

### Bind address `0.0.0.0:5000` (`run.py`, `uwsgi.ini`)
The API listens on all interfaces by default. In the reference deployment it
sits behind nginx on the same host, and the OpenBSD deployment exposes port
5000 directly (see `openbsd/README.md`). Mitigate by binding
`HOST=127.0.0.1` (run.py honors the `HOST` env var) or firewalling 5000 to
the reverse proxy / boardroom host. `uwsgi.ini` hardcodes `0.0.0.0:5000`;
change the ini if you lock this down.

### hpfeeds credentials in env/template
`seckc_mhn_api.env.template` ships `HPFEEDS_SECRET=please_change_me`. Real
deployments must override it; the broker auth token is the only gate on the
feeds consumer identity.

### GeoIP database in-repo
`geodatabase/GeoLite2-City.mmdb` is committed to the repo (61 MB). Fine for
a private honeypot stack, but it means every clone carries the MaxMind
license/licensing data. Not a vulnerability; noted for completeness.