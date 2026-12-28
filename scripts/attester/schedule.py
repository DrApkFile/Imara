#!/usr/bin/env python3
"""Approved UTC windows and staggered dispatch opportunities for Onyx attesters."""
from datetime import datetime, timezone

UTC = timezone.utc
CLOUDFLARE_MINUTES = (7, 27, 47)
LOCAL_MINUTES = (12, 32, 52)
GITHUB_MINUTES = (17, 37, 57)
TRIGGER_MINUTES = tuple(sorted(CLOUDFLARE_MINUTES + LOCAL_MINUTES + GITHUB_MINUTES))
RUNS_PER_DAY = 24 * len(TRIGGER_MINUTES)
PRIMARY_START = datetime(2026, 12, 11, 21, 47, tzinfo=UTC)
# Onyx Live restarted 2026-12-28 on the owner's ask so users can test-borrow while mainnet
# waits on the GNOT transfer halt; free test GNOT (~155-200 per signer) covers a month easily.
PRIMARY_END = datetime(2027, 1, 31, 0, 0, tzinfo=UTC)
WINDOWS = ((PRIMARY_START, PRIMARY_END),)
# Mainnet restarted 2026-12-27 on the owner's ask. The three signers hold ~1.13 GNOT each
# and GNOT transfers are halted chain-wide, so they cannot be topped up: stop after about
# six days of observed spend (~0.15 GNOT/day each), keeping a small reserve on each key.
MAINNET_END = datetime(2027, 1, 3, 0, 0, tzinfo=UTC)
MAINNET_WINDOWS = ((PRIMARY_START, MAINNET_END),)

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
        raise Paused('Onyx attestation is paused outside the approved continuous judging window')
    return window

def active_mainnet_window(now=None):
    now = utcnow() if now is None else now
    if now.tzinfo is None:
        raise ValueError('schedule checks require a timezone-aware timestamp')
    now = now.astimezone(UTC)
    return next((window for window in MAINNET_WINDOWS if window[0] <= now < window[1]), None)

def require_mainnet_window(now=None):
    window = active_mainnet_window(now)
    if window is None:
        raise Paused('Mainnet attestation is paused outside its approved window')
    return window

def scheduled_rounds(start, end):
    # Count all independent trigger opportunities, not assumed paid submissions.
    first, stop = int(start.timestamp()), int(end.timestamp())
    return sum(max(0, -(-(stop - minute * 60) // 3600) - -(-(first - minute * 60) // 3600))
               for minute in TRIGGER_MINUTES)

def hosted_rounds(start, end=PRIMARY_END):
    """Configured hosted opportunities only; local timers and manual runs excluded."""
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError('hosted schedule counts require timezone-aware timestamps')
    start, end = max(start, PRIMARY_START), min(end, PRIMARY_END)
    if start >= end: return 0
    first = int(start.timestamp()) + bool(start.microsecond)
    stop = int(end.timestamp()) + bool(end.microsecond)
    minutes = tuple(sorted(CLOUDFLARE_MINUTES + GITHUB_MINUTES))
    return sum(max(0, -(-(stop-minute*60)//3600) - -(-(first-minute*60)//3600))
               for minute in minutes)

if __name__ == '__main__':
    import sys
    check = active_mainnet_window if '--mainnet' in sys.argv[1:] else active_window
    print('enabled=' + ('true' if check() else 'false'))
