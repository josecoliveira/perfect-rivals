#!/usr/bin/env python3
"""
Pre-process hero data and cache valid team compositions to disk.

Usage:
    python preprocess.py          # Only recompute if cache is stale
    python preprocess.py --force  # Force recompute even if cache is fresh

Caches teams and each hero's active team-up partners to teams.json, with an MD5
hash of heroes.json for change detection. The same file is consumed by both
the Tkinter GUI and the static web page.
"""
import json
import hashlib
import sys
from pathlib import Path
from main import find_valid_teams, get_active_team_ups

HEROES_JSON = "heroes.json"
CACHE_FILE = "teams.json"


def _hash_file(path):
    """Compute MD5 hash of a file's contents."""
    hasher = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def is_cache_valid():
    """Return True if the cache exists and matches the current heroes.json."""
    if not Path(CACHE_FILE).exists():
        return False
    try:
        with open(CACHE_FILE, "r") as f:
            cache = json.load(f)
    except (json.JSONDecodeError, OSError):
        return False

    teams = cache.get("teams")
    active_team_ups = cache.get("active_team_ups")
    if (
        not isinstance(teams, list)
        or not isinstance(active_team_ups, list)
        or len(active_team_ups) != len(teams)
        or any(
            not isinstance(team, list)
            or not isinstance(team_ups, list)
            or len(team_ups) != len(team)
            or any(not isinstance(partners, list) for partners in team_ups)
            for team, team_ups in zip(teams, active_team_ups)
        )
    ):
        return False

    current_hash = _hash_file(HEROES_JSON)
    return cache.get("heroes_hash") == current_hash


def get_cached_teams():
    """Load and return the cached teams list."""
    with open(CACHE_FILE, "r") as f:
        cache = json.load(f)
    return cache["teams"]


def get_cached_active_team_ups():
    """Load per-hero active team-up partners aligned with the cached teams."""
    with open(CACHE_FILE, "r") as f:
        cache = json.load(f)
    return cache["active_team_ups"]


def preprocess(force=False):
    """
    Compute all valid teams and write them to the cache file.

    Args:
        force: If True, recompute even if the cache is up-to-date.
    """
    if not force and is_cache_valid():
        print("Cache is up-to-date. Use --force to recompute.")
        return

    print("Reading heroes.json ...")
    with open(HEROES_JSON, "r") as f:
        heroes_data = json.load(f)

    print(f"Computing valid teams for {len(heroes_data):d} heroes ...")
    teams = find_valid_teams(heroes_data)
    active_team_ups = [
        get_active_team_ups(team, heroes_data) for team in teams
    ]

    current_hash = _hash_file(HEROES_JSON)
    cache = {
        "heroes_hash": current_hash,
        "teams": teams,
        "active_team_ups": active_team_ups,
    }

    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f, separators=(",", ":"))

    print(f"Cached {len(teams):,d} valid team compositions to {CACHE_FILE}")


if __name__ == "__main__":
    force = "--force" in sys.argv or "-f" in sys.argv
    preprocess(force=force)
