# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
"""Pruebas del cliente HTTP con urlopen simulado (sin red)."""
import urllib.error
from email.message import Message

import pytest

from job_radar import __version__, http


class _FakeResponse:
    def __init__(self, body=b"ok", charset="utf-8"):
        self._body = body
        self.headers = Message()
        self.headers["Content-Type"] = f"text/plain; charset={charset}"

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _http_error(code, retry_after=None):
    hdrs = Message()
    if retry_after is not None:
        hdrs["Retry-After"] = str(retry_after)
    return urllib.error.HTTPError("https://ejemplo.test", code, "err", hdrs, None)


def test_user_agent_is_honest():
    assert http.UA == f"job-radar/{__version__} (+https://github.com/Gaap72/job-radar)"
    assert "Mozilla" not in http.UA


def test_invalid_retries_raises_value_error():
    with pytest.raises(ValueError):
        http.get("https://ejemplo.test", retries=0)
    with pytest.raises(ValueError):
        http.get("https://ejemplo.test", retries=-2)


def test_retries_on_timeout_and_oserror(monkeypatch):
    calls = []
    sleeps = []
    outcomes = [TimeoutError("timed out"), ConnectionResetError("reset"), _FakeResponse(b"listo")]

    def fake_urlopen(req, timeout=None):
        calls.append((req.get_header("User-agent"), timeout))
        res = outcomes.pop(0)
        if isinstance(res, BaseException):
            raise res
        return res

    monkeypatch.setattr(http.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(http.time, "sleep", sleeps.append)

    assert http.get("https://ejemplo.test", retries=3, timeout=5, backoff=1.5) == "listo"
    assert len(calls) == 3
    assert calls[0] == (http.UA, 5)
    assert sleeps == [1.5, 3.0]


def test_respects_retry_after_header_and_caps_at_60(monkeypatch):
    sleeps = []
    outcomes = [_http_error(429, retry_after="12"), _http_error(429, retry_after="120"), _FakeResponse(b"ok")]

    def fake_urlopen(req, timeout=None):
        res = outcomes.pop(0)
        if isinstance(res, BaseException):
            raise res
        return res

    monkeypatch.setattr(http.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(http.time, "sleep", sleeps.append)

    assert http.get("https://ejemplo.test", retries=3) == "ok"
    assert sleeps == [12, 60]


def test_non_retryable_http_error_fails_immediately(monkeypatch):
    attempts = 0
    sleeps = []

    def fake_urlopen(req, timeout=None):
        nonlocal attempts
        attempts += 1
        raise _http_error(404)

    monkeypatch.setattr(http.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(http.time, "sleep", sleeps.append)

    with pytest.raises(urllib.error.HTTPError) as exc:
        http.get("https://ejemplo.test", retries=3)
    assert exc.value.code == 404
    assert attempts == 1
    assert sleeps == []


def test_final_failure_after_exhausting_retries(monkeypatch):
    attempts = 0
    sleeps = []

    def fake_urlopen(req, timeout=None):
        nonlocal attempts
        attempts += 1
        raise TimeoutError("sin respuesta")

    monkeypatch.setattr(http.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(http.time, "sleep", sleeps.append)

    with pytest.raises(TimeoutError):
        http.get("https://ejemplo.test", retries=3, backoff=1.0)
    assert attempts == 3
    assert sleeps == [1.0, 2.0]
