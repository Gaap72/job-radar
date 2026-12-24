# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
"""Cliente HTTP stdlib: reintentos con backoff, texto/JSON."""
import http.client
import json
import time
import urllib.error
import urllib.request

from . import __version__

UA = f"job-radar/{__version__} (+https://github.com/Gaap72/job-radar)"
RETRY_CODES = (429, 500, 502, 503, 504)
NET_ERRORS = (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException)


def get(url, headers=None, retries=3, timeout=15, backoff=2.0):
    if retries < 1:
        raise ValueError("retries debe ser >= 1")
    h = {"User-Agent": UA, **(headers or {})}
    for i in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_CODES or i == retries - 1:
                raise
            wait = (e.headers.get("Retry-After") or "").strip() if e.headers else ""
            if wait.isdigit():
                time.sleep(min(int(wait), 60))
                continue
        except NET_ERRORS:
            if i == retries - 1:
                raise
        time.sleep(backoff * (2 ** i))


def get_json(url, **kw):
    return json.loads(get(url, **kw))
