#!/usr/bin/env python3
"""Approved UTC windows and a true 45-minute cadence for Onyx attesters."""
from datetime import datetime, timezone

UTC = timezone.utc
INTERVAL_SECONDS = 45 * 60
RUNS_PER_DAY = 24 * 60 // 45
PRIMARY_START = datetime(2026, 12, 11, 21, 47, tzinfo=UTC)
PRIMARY_END = datetime(2026, 12, 16, 13, 0, tzinfo=UTC)
FALLBACK_START = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
FALLBACK_END = datetime(2026, 12, 19, 0, 0, tzinfo=UTC)
WINDOWS = ((PRIMARY_START, PRIMARY_END), (FALLBACK_START, FALLBACK_END))

class Paused(RuntimeError):
    pass

def utcnow():
    return datetime.now(UTC)

def active_window(now=None):
    now = utcnow() if now is None else now
    if now.tzinfo is None:
        raise ValueError('schedule checks require a timezone-aware timestamp')
    now = now.astimezone(UTC)
    return next((window for window in WINDOWS if window[0] <= now < window[1]), None)

def require_window(now=None):
    window = active_window(now)
    if window is None:
        raise Paused('Onyx attestation is paused outside the approved testing/fallback windows')
    return window

def scheduled_rounds(start, end):
    first = -(-int(start.timestamp()) // INTERVAL_SECONDS)
    stop = -(-int(end.timestamp()) // INTERVAL_SECONDS)
    return max(0, stop - first)

if __name__ == '__main__':
    print('enabled=' + ('true' if active_window() else 'false'))
