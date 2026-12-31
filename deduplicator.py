"""
deduplicator.py — Three-layer deduplication against seen_jobs.json.

Layers:
  1. URL exact match
  2. Job ID match (SHA256 of title+company+url)
  3. Fuzzy title+company match (difflib ratio > 0.85)

deduplicate() only reads seen_jobs.json. The orchestrator calls mark_seen()
once the email step has succeeded, so a failed send never loses jobs.
"""

from __future__ import annotations

import json
import os
import tempfile
from difflib import SequenceMatcher
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from scrapers.base import Job

FUZZY_THRESHOLD = 0.85


def _load_seen(seen_jobs_file: str) -> dict:
    """Load seen_jobs.json. Returns dict with 'urls' and 'ids' sets."""
    _empty = {"urls": set(), "ids": set(), "fingerprints": set()}

    if not os.path.exists(seen_jobs_file):
        return _empty

    with open(seen_jobs_file, "r", encoding="utf-8") as f:
        raw = f.read().strip()
    if not raw:
        return _empty

    data = json.loads(raw)

    if isinstance(data, list):
        # Legacy format: plain list of URLs
        return {"urls": set(data), "ids": set(), "fingerprints": set()}

    return {
        "urls": set(data.get("urls", [])),
        "ids": set(data.get("ids", [])),
        "fingerprints": set(data.get("fingerprints", [])),
    }


def _save_seen(seen: dict, seen_jobs_file: str) -> None:
    """Atomically write seen_jobs.json."""
    payload = {
        "urls": sorted(seen["urls"]),
        "ids": sorted(seen["ids"]),
        "fingerprints": sorted(seen["fingerprints"]),
    }
    dir_ = os.path.dirname(seen_jobs_file)
    os.makedirs(dir_, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=dir_, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        os.replace(tmp_path, seen_jobs_file)
    except Exception:
        os.unlink(tmp_path)
        raise


def _fingerprint(title: str, company: str) -> str:
    """Normalised title+company string for fuzzy matching."""
    return f"{title.lower().strip()}|{company.lower().strip()}"


def _length_window(fp_len: int) -> tuple[int, int]:
    """
    Length range that could possibly hit FUZZY_THRESHOLD against a string of fp_len.

    SequenceMatcher.ratio() <= 2 * min(la, lb) / (la + lb). For ratio >= t,
    we need min/max >= t / (2 - t). Anything outside the window is provably
    below threshold and can be skipped in O(1).
    """
    lo_ratio = FUZZY_THRESHOLD / (2 - FUZZY_THRESHOLD)
    return (int(fp_len * lo_ratio), int(fp_len / lo_ratio) + 1)


def _is_fuzzy_duplicate(fp: str, fps_by_len: dict[int, list[str]], matcher: SequenceMatcher) -> bool:
    """
    Return True if fp is sufficiently similar to any indexed fingerprint.

    Uses length bucketing + real_quick_ratio/quick_ratio early-exit so the
    expensive ratio() call only fires for plausible candidates.
    """
    matcher.set_seq2(fp)
    lo, hi = _length_window(len(fp))
    for L in range(lo, hi + 1):
        bucket = fps_by_len.get(L)
        if not bucket:
            continue
        for existing in bucket:
            matcher.set_seq1(existing)
            if matcher.real_quick_ratio() < FUZZY_THRESHOLD:
                continue
            if matcher.quick_ratio() < FUZZY_THRESHOLD:
                continue
            if matcher.ratio() >= FUZZY_THRESHOLD:
                return True
    return False


def mark_seen(jobs: "list[Job | dict]", seen_jobs_file: str) -> None:
    """Record jobs (Job objects or their to_dict() form) in seen_jobs.json."""
    if not jobs:
        return
    seen = _load_seen(seen_jobs_file)
    for job in jobs:
        d = job if isinstance(job, dict) else job.to_dict()
        seen["urls"].add(d["url"])
        seen["ids"].add(d["id"])
        seen["fingerprints"].add(_fingerprint(d["title"], d["company"]))
    _save_seen(seen, seen_jobs_file)
    print(f"[Dedup] Marked {len(jobs)} jobs as seen")


def deduplicate(jobs: "list[Job]", seen_jobs_file: str) -> "list[Job]":
    """
    Filter out jobs already in the given seen_jobs.json.
    Returns the list of new (unseen) jobs. Does not modify the file; call
    mark_seen() once the jobs have been handled.
    """
    seen = _load_seen(seen_jobs_file)
    new_jobs: list = []

    # Build working sets to also catch duplicates within the current batch
    batch_urls: set[str] = set()
    batch_ids: set[str] = set()

    # Build a length-bucketed index of all known fingerprints (seen + batch).
    # Accepted batch fingerprints are appended in-place so within-batch dupes
    # are still caught without rebuilding the index each iteration.
    fps_by_len: dict[int, list[str]] = {}
    for fp in seen["fingerprints"]:
        fps_by_len.setdefault(len(fp), []).append(fp)

    matcher = SequenceMatcher(autojunk=False)

    for job in jobs:
        # Layer 1: URL exact match
        if job.url in seen["urls"] or job.url in batch_urls:
            continue

        # Layer 2: ID match
        if job.id in seen["ids"] or job.id in batch_ids:
            continue

        # Layer 3: Fuzzy title+company
        fp = _fingerprint(job.title, job.company)
        if _is_fuzzy_duplicate(fp, fps_by_len, matcher):
            continue

        # Accept
        new_jobs.append(job)
        batch_urls.add(job.url)
        batch_ids.add(job.id)
        fps_by_len.setdefault(len(fp), []).append(fp)

    print(f"[Dedup] {len(jobs)} total → {len(new_jobs)} new (filtered {len(jobs) - len(new_jobs)} duplicates)")
    return new_jobs
