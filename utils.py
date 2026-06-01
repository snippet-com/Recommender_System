"""
utils.py — Utility / helper functions for the Movie Recommendation System.

Responsibilities:
  • Loading and validating the movie dataset from JSON.
  • Input-validation helpers (genres, movie names, integers).
  • Display / formatting helpers (movie cards, stats tables).
  • User-profile persistence (save / load JSON).
"""

import json
import os
import re
from datetime import datetime

# ──────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────

DATASET_PATH = os.path.join(os.path.dirname(__file__), "movies.json")
PROFILES_PATH = os.path.join(os.path.dirname(__file__), "user_profiles.json")

# Terminal colour helpers (ANSI codes) – degrade gracefully if unsupported
RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
RED = "\033[91m"
MAGENTA = "\033[95m"
DIM = "\033[2m"


# ──────────────────────────────────────────────
# Dataset helpers
# ──────────────────────────────────────────────

def load_movies(path: str = DATASET_PATH) -> list[dict]:
    """
    Load and validate the movie dataset from a JSON file.

    Args:
        path: Filesystem path to the movies.json file.

    Returns:
        A list of validated movie dictionaries.

    Raises:
        FileNotFoundError: If the JSON file does not exist.
        ValueError: If the file is not valid JSON or contains corrupt data.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Dataset not found at '{path}'. "
            "Please ensure movies.json is in the project directory."
        )

    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Corrupted JSON file: {exc}") from exc

    if not isinstance(raw, list) or len(raw) == 0:
        raise ValueError("Dataset must be a non-empty JSON array.")

    movies: list[dict] = []
    required_keys = {"title", "genres", "year", "rating", "description"}

    for idx, item in enumerate(raw):
        # Skip entries that are missing required fields — log a warning
        if not isinstance(item, dict):
            print(f"{YELLOW}⚠ Skipping entry #{idx}: not a dict object.{RESET}")
            continue

        missing = required_keys - item.keys()
        if missing:
            print(
                f"{YELLOW}⚠ Skipping '{item.get('title', 'unknown')}': "
                f"missing fields {missing}.{RESET}"
            )
            continue

        # Basic type coercion / sanity checks
        try:
            item["rating"] = float(item["rating"])
            item["year"] = int(item["year"])
            # Normalise genres to a list of title-cased strings
            item["genres"] = [g.strip().title() for g in item["genres"] if g.strip()]
        except (ValueError, TypeError) as exc:
            print(
                f"{YELLOW}⚠ Skipping '{item.get('title', 'unknown')}': "
                f"invalid data – {exc}.{RESET}"
            )
            continue

        movies.append(item)

    return movies


# ──────────────────────────────────────────────
# Input-validation helpers
# ──────────────────────────────────────────────

def parse_genre_input(raw: str) -> list[str]:
    """
    Convert a raw comma-separated genre string to a clean list.

    Example: "  sci-fi, action , Drama " → ["Sci-Fi", "Action", "Drama"]
    """
    if not raw.strip():
        return []
    genres = [g.strip().title() for g in raw.split(",") if g.strip()]
    return genres


def parse_movie_input(raw: str, all_movies: list[dict]) -> tuple[list[str], list[str]]:
    """
    Convert a raw comma-separated movie-title string into:
      • matched  – titles that were found in the dataset (case-insensitive)
      • unmatched – titles that were NOT found

    Returns:
        (matched_titles, unmatched_titles)
    """
    if not raw.strip():
        return [], []

    all_titles_lower = {m["title"].lower(): m["title"] for m in all_movies}
    requested = [t.strip() for t in raw.split(",") if t.strip()]

    matched: list[str] = []
    unmatched: list[str] = []

    for title in requested:
        canonical = all_titles_lower.get(title.lower())
        if canonical:
            matched.append(canonical)
        else:
            unmatched.append(title)

    return matched, unmatched


def get_positive_int(prompt: str, default: int = 5) -> int:
    """
    Prompt the user for a positive integer; return *default* on bad input.

    Args:
        prompt:  Text shown to the user.
        default: Fallback value when the user provides invalid input.

    Returns:
        A positive integer ≥ 1.
    """
    raw = input(prompt).strip()
    try:
        value = int(raw)
        if value < 1:
            raise ValueError("Must be ≥ 1.")
        return value
    except ValueError:
        print(
            f"{YELLOW}Invalid number; using default ({default}).{RESET}"
        )
        return default


# ──────────────────────────────────────────────
# Display helpers
# ──────────────────────────────────────────────

def print_header(title: str) -> None:
    """Print a styled section header."""
    width = 60
    print(f"\n{CYAN}{'═' * width}{RESET}")
    print(f"{BOLD}{CYAN}  {title.upper()}{RESET}")
    print(f"{CYAN}{'═' * width}{RESET}")


def print_divider() -> None:
    """Print a thin horizontal divider."""
    print(f"{DIM}{'─' * 60}{RESET}")


def format_movie_card(movie: dict, rank: int | None = None) -> str:
    """
    Return a formatted multi-line string representing one movie.

    Args:
        movie: A movie dictionary (title, genres, year, rating, description).
        rank:  Optional rank number to prepend.
    """
    prefix = f"{BOLD}{YELLOW}#{rank}  {RESET}" if rank is not None else "   "
    stars = "★" * round(movie["rating"]) + "☆" * (10 - round(movie["rating"]))
    genres_str = ", ".join(movie["genres"])

    lines = [
        f"{prefix}{BOLD}{movie['title']}{RESET}  {DIM}({movie['year']}){RESET}",
        f"   {GREEN}{stars[:10]}{RESET}  {BOLD}{movie['rating']}/10{RESET}",
        f"   {MAGENTA}Genres:{RESET} {genres_str}",
        f"   {DIM}{movie['description']}{RESET}",
    ]
    return "\n".join(lines)


def format_recommendation(rec: dict, rank: int) -> str:
    """
    Return a formatted string for a recommendation result.

    Args:
        rec:  A dict with keys: movie, score, reasons, confidence.
        rank: Position in the recommendation list.
    """
    movie = rec["movie"]
    score = rec["score"]
    reasons = rec["reasons"]
    confidence = rec["confidence"]

    genres_str = ", ".join(movie["genres"])
    stars = "★" * round(movie["rating"]) + "☆" * (10 - round(movie["rating"]))

    lines = [
        f"\n{BOLD}{YELLOW}{'─'*55}{RESET}",
        f"{BOLD}{CYAN}  #{rank}  {movie['title']}{RESET}  "
        f"{DIM}({movie['year']}){RESET}",
        f"{'─'*55}",
        f"  {GREEN}{stars[:10]}{RESET}  Rating: {BOLD}{movie['rating']}/10{RESET}",
        f"  Genres  : {genres_str}",
        f"  Score   : {BOLD}{score}{RESET} pts  |  "
        f"Confidence: {BOLD}{confidence}%{RESET}",
        f"  {DIM}{movie['description'][:90]}{'...' if len(movie['description'])>90 else ''}{RESET}",
        f"  {YELLOW}Why recommended:{RESET}",
    ]
    for reason in reasons:
        lines.append(f"    {GREEN}✔{RESET}  {reason}")

    return "\n".join(lines)


# ──────────────────────────────────────────────
# Dataset statistics helpers
# ──────────────────────────────────────────────

def compute_statistics(movies: list[dict]) -> dict:
    """
    Compute summary statistics from the movie dataset.

    Returns:
        A dict with keys: total, genre_counts, highest_rated,
        average_rating, year_range.
    """
    if not movies:
        return {}

    # Count movies per genre
    genre_counts: dict[str, int] = {}
    for movie in movies:
        for genre in movie["genres"]:
            genre_counts[genre] = genre_counts.get(genre, 0) + 1

    highest_rated = max(movies, key=lambda m: m["rating"])
    avg_rating = sum(m["rating"] for m in movies) / len(movies)
    years = [m["year"] for m in movies]

    return {
        "total": len(movies),
        "genre_counts": dict(sorted(genre_counts.items(), key=lambda x: -x[1])),
        "highest_rated": highest_rated,
        "average_rating": round(avg_rating, 2),
        "year_range": (min(years), max(years)),
    }


def display_statistics(movies: list[dict]) -> None:
    """Pretty-print dataset statistics to the terminal."""
    stats = compute_statistics(movies)
    if not stats:
        print(f"{RED}No statistics available.{RESET}")
        return

    print_header("Dataset Statistics")
    print(f"\n  {BOLD}Total Movies      :{RESET} {stats['total']}")
    print(f"  {BOLD}Year Range        :{RESET} {stats['year_range'][0]} – {stats['year_range'][1]}")
    print(f"  {BOLD}Average Rating    :{RESET} {stats['average_rating']}/10")
    hr = stats["highest_rated"]
    print(
        f"  {BOLD}Highest Rated     :{RESET} {hr['title']} "
        f"({hr['rating']}/10, {hr['year']})"
    )

    print(f"\n  {BOLD}Movies per Genre:{RESET}")
    for genre, count in stats["genre_counts"].items():
        bar = "█" * count
        print(f"    {genre:<22} {GREEN}{bar:<30}{RESET}  {count}")


# ──────────────────────────────────────────────
# User-profile persistence
# ──────────────────────────────────────────────

def load_profiles(path: str = PROFILES_PATH) -> dict:
    """
    Load all user profiles from JSON.

    Returns an empty dict if the file does not exist or is malformed.
    """
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError):
        return {}


def save_profiles(profiles: dict, path: str = PROFILES_PATH) -> None:
    """
    Persist all user profiles to JSON.

    Args:
        profiles: The complete profiles dictionary.
        path:     Target file path.
    """
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(profiles, fh, indent=2, ensure_ascii=False)
    except OSError as exc:
        print(f"{RED}Could not save profiles: {exc}{RESET}")


def get_or_create_profile(profiles: dict, username: str) -> dict:
    """
    Return an existing profile for *username*, or create a blank one.

    Profile schema:
        {
          "username": str,
          "favorite_genres": [],
          "watched_movies": [],
          "favorite_movies": [],
          "recently_viewed": [],
          "recommendation_history": [],
          "created_at": ISO-timestamp,
          "last_active": ISO-timestamp
        }
    """
    now = datetime.utcnow().isoformat()
    if username not in profiles:
        profiles[username] = {
            "username": username,
            "favorite_genres": [],
            "watched_movies": [],
            "favorite_movies": [],
            "recently_viewed": [],
            "recommendation_history": [],
            "created_at": now,
            "last_active": now,
        }
    else:
        profiles[username]["last_active"] = now
    return profiles[username]


def update_recently_viewed(profile: dict, movie_title: str, limit: int = 10) -> None:
    """
    Prepend *movie_title* to the profile's recently_viewed list.
    Keeps at most *limit* entries and avoids duplicates at the head.
    """
    rv: list = profile.setdefault("recently_viewed", [])
    if rv and rv[0] == movie_title:
        return  # Already at the top; nothing to do
    if movie_title in rv:
        rv.remove(movie_title)
    rv.insert(0, movie_title)
    profile["recently_viewed"] = rv[:limit]


def record_recommendation_session(
    profile: dict, genres: list[str], recs: list[dict]
) -> None:
    """
    Append a lightweight record of this recommendation session to history.

    Args:
        profile: The active user-profile dict (mutated in-place).
        genres:  Genres requested in this session.
        recs:    List of recommendation result dicts.
    """
    session = {
        "timestamp": datetime.utcnow().isoformat(),
        "genres_requested": genres,
        "recommended": [r["movie"]["title"] for r in recs],
    }
    history: list = profile.setdefault("recommendation_history", [])
    history.insert(0, session)
    # Keep only the 20 most recent sessions
    profile["recommendation_history"] = history[:20]