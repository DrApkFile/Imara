#!/usr/bin/env python3
"""Original approved local Demo refresh windows; independent of market attesters."""
from datetime import datetime, timezone

UTC = timezone.utc
CLOUDFLARE_MINUTES = (7, 27, 47)
LOCAL_MINUTES = (12, 32, 52)
GITHUB_MINUTES = (17, 37, 57)
TRIGGER_MINUTES = tuple(sorted(CLOUDFLARE_MINUTES + LOCAL_MINUTES + GITHUB_MINUTES))
RUNS_PER_DAY = 24 * len(TRIGGER_MINUTES)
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
    # Count all independent trigger opportunities, not assumed paid submissions.
    first, stop = int(start.timestamp()), int(end.timestamp())
    return sum(max(0, -(-(stop - minute * 60) // 3600) - -(-(first - minute * 60) // 3600))
               for minute in TRIGGER_MINUTES)

if __name__ == '__main__':
    print('enabled=' + ('true' if active_window() else 'false'))
