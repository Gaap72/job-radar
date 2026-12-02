"""Cliente HTTP stdlib: reintentos con backoff, texto/JSON."""
import json
import time
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (job-radar/1.0)"
RETRY_CODES = (429, 500, 502, 503, 504)


def get(url, headers=None, retries=3, timeout=15, backoff=2.0):
    h = {"User-Agent": UA, **(headers or {})}
    for i in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_CODES or i == retries - 1:
                raise
            wait = e.headers.get("Retry-After", "")
            if wait.isdigit():
                time.sleep(min(int(wait), 60))
                continue
        except urllib.error.URLError:
            if i == retries - 1:
                raise
        time.sleep(backoff * (2 ** i))


def get_json(url, **kw):
    return json.loads(get(url, **kw))
