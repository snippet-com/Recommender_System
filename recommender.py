"""
recommender.py — Core recommendation engine and menu-driven CLI application.

Architecture
────────────
  score_movie()            – Compute a numeric score for one movie.
  build_recommendations()  – Score, filter, rank, and annotate all movies.
  search_movies()          – Multi-criteria search (genre / title / year).
  run_app()                – Entry-point; interactive menu loop.
"""

import sys
from utils import (
    load_movies,
    load_profiles,
    save_profiles,
    get_or_create_profile,
    update_recently_viewed,
    record_recommendation_session,
    parse_genre_input,
    parse_movie_input,
    get_positive_int,
    print_header,
    print_divider,
    format_movie_card,
    format_recommendation,
    display_statistics,
    RESET, BOLD, CYAN, YELLOW, GREEN, RED, MAGENTA, DIM,
)

# ──────────────────────────────────────────────
# Scoring constants (easy to tune without touching logic)
# ──────────────────────────────────────────────

GENRE_MATCH_SCORE = 3       # Points per genre that matches user's favorites
HISTORY_SIMILARITY_SCORE = 2  # Points per genre shared with a watched movie
HIGH_RATING_BONUS = 1       # Bonus when movie rating > 8.0
HIGH_RATING_THRESHOLD = 8.0

# How many years apart before two movies are considered "different enough"
# for the diversity bonus
DIVERSITY_YEAR_GAP = 5


# ──────────────────────────────────────────────
# Scoring engine
# ──────────────────────────────────────────────

def _collect_watched_genres(watched_titles: list[str], all_movies: list[dict]) -> set[str]:
    """
    Return a set of genres appearing in the user's watched movies.

    Used to compute watch-history similarity for candidate movies.
    """
    watched_genres: set[str] = set()
    for title in watched_titles:
        for movie in all_movies:
            if movie["title"].lower() == title.lower():
                watched_genres.update(movie["genres"])
                break
    return watched_genres


def score_movie(
    movie: dict,
    fav_genres: list[str],
    watched_genres: set[str],
    diversity_years: set[int],
) -> tuple[int, list[str]]:
    """
    Compute a recommendation score and a list of human-readable reasons
    for a single candidate movie.

    Scoring breakdown
    -----------------
    • +GENRE_MATCH_SCORE     for every genre that appears in fav_genres
    • +HISTORY_SIMILARITY_SCORE  for every genre shared with watched movies
    • +HIGH_RATING_BONUS     when movie.rating > HIGH_RATING_THRESHOLD
    • +1 diversity bonus     when the movie's year differs from already
                             recommended years by ≥ DIVERSITY_YEAR_GAP

    Args:
        movie:           Candidate movie dict.
        fav_genres:      User's favorite genres (title-cased).
        watched_genres:  Union of genres from the user's watched movies.
        diversity_years: Years of movies already included in the result set
                         (used to decide the diversity bonus).

    Returns:
        (score, reasons)  – integer score and list of explanation strings.
    """
    score = 0
    reasons: list[str] = []
    movie_genres = set(movie["genres"])

    # ── Genre-match scoring ──────────────────────────────────────────────
    matched_genres = movie_genres & set(fav_genres)
    if matched_genres:
        genre_score = len(matched_genres) * GENRE_MATCH_SCORE
        score += genre_score
        genre_list = ", ".join(sorted(matched_genres))
        reasons.append(
            f"Matches your interest in {genre_list} "
            f"(+{genre_score} pts)"
        )

    # ── Watch-history similarity ─────────────────────────────────────────
    shared_with_history = movie_genres & watched_genres
    if shared_with_history:
        history_score = len(shared_with_history) * HISTORY_SIMILARITY_SCORE
        score += history_score
        shared_list = ", ".join(sorted(shared_with_history))
        reasons.append(
            f"Similar to movies you've watched ({shared_list}) "
            f"(+{history_score} pts)"
        )

    # ── High-rating bonus ────────────────────────────────────────────────
    if movie["rating"] > HIGH_RATING_THRESHOLD:
        score += HIGH_RATING_BONUS
        reasons.append(
            f"Highly rated ({movie['rating']}/10) "
            f"(+{HIGH_RATING_BONUS} pt)"
        )

    # ── Diversity bonus ──────────────────────────────────────────────────
    if diversity_years:
        close_years = [y for y in diversity_years if abs(y - movie["year"]) < DIVERSITY_YEAR_GAP]
        if not close_years:
            score += 1
            reasons.append(
                f"Adds variety — released in {movie['year']} "
                "(+1 diversity pt)"
            )

    return score, reasons


def _compute_confidence(score: int, max_score: int) -> int:
    """
    Convert a raw score to a 0–100 confidence percentage.

    Uses a simple linear scaling against the maximum observed score.
    Ensures the value stays in [5, 99] so we never show 0 % or 100 %.
    """
    if max_score <= 0:
        return 5
    raw = (score / max_score) * 100
    return max(5, min(99, round(raw)))


# ──────────────────────────────────────────────
# Main recommendation builder
# ──────────────────────────────────────────────

def build_recommendations(
    all_movies: list[dict],
    fav_genres: list[str],
    watched_titles: list[str],
    top_n: int,
) -> list[dict]:
    """
    Score every eligible movie, rank them, and return the top-N results.

    Eligibility: movies NOT in *watched_titles* and with score > 0.

    Args:
        all_movies:     Full movie dataset.
        fav_genres:     User's preferred genres.
        watched_titles: Titles the user has already seen (excluded).
        top_n:          How many recommendations to return.

    Returns:
        List of result dicts sorted by score descending:
            {
                "movie":      <movie dict>,
                "score":      <int>,
                "reasons":    <list[str]>,
                "confidence": <int>   # 0–100 percentage
            }
    """
    watched_lower = {t.lower() for t in watched_titles}
    watched_genres = _collect_watched_genres(watched_titles, all_movies)

    # Score all eligible movies
    scored: list[dict] = []
    diversity_years: set[int] = set()

    for movie in all_movies:
        if movie["title"].lower() in watched_lower:
            continue  # Never recommend already-watched movies

        movie_score, reasons = score_movie(
            movie, fav_genres, watched_genres, diversity_years
        )

        if movie_score > 0:
            scored.append(
                {
                    "movie": movie,
                    "score": movie_score,
                    "reasons": reasons,
                    "confidence": 0,  # Filled below after we know max_score
                }
            )
            diversity_years.add(movie["year"])

    # Sort by score (descending), then by rating as a tiebreaker
    scored.sort(key=lambda r: (-r["score"], -r["movie"]["rating"]))

    # Compute confidence percentages relative to the top score
    if scored:
        max_score = scored[0]["score"]
        for rec in scored:
            rec["confidence"] = _compute_confidence(rec["score"], max_score)

    return scored[:top_n]


# ──────────────────────────────────────────────
# Search
# ──────────────────────────────────────────────

def search_movies(
    all_movies: list[dict],
    *,
    genre: str | None = None,
    title: str | None = None,
    year: int | None = None,
) -> list[dict]:
    """
    Return movies matching the given search criteria (case-insensitive).

    All supplied criteria are combined with AND logic — a movie must satisfy
    every non-None criterion to be included.

    Args:
        all_movies: Full dataset.
        genre:      Partial or full genre string to match.
        title:      Partial or full title substring to match.
        year:       Exact release year to match.

    Returns:
        Filtered list of movie dicts.
    """
    results = []
    for movie in all_movies:
        # Genre filter
        if genre:
            genre_match = any(
                genre.lower() in g.lower() for g in movie["genres"]
            )
            if not genre_match:
                continue

        # Title filter (substring)
        if title and title.lower() not in movie["title"].lower():
            continue

        # Year filter (exact)
        if year is not None and movie["year"] != year:
            continue

        results.append(movie)

    return results


# ──────────────────────────────────────────────
# CLI flow helpers
# ──────────────────────────────────────────────

def _prompt_genres(profile: dict) -> list[str]:
    """
    Ask the user for their favorite genres.
    Pre-fills from the profile if available; allows overriding.
    """
    existing = profile.get("favorite_genres", [])
    hint = f" [{', '.join(existing)}]" if existing else ""
    raw = input(
        f"\n  Enter favorite genres (comma-separated){hint}: "
    ).strip()

    if not raw and existing:
        print(f"  {DIM}Using saved genres: {', '.join(existing)}{RESET}")
        return existing

    genres = parse_genre_input(raw)
    if not genres:
        print(f"  {YELLOW}No genres entered.{RESET}")
    return genres


def _prompt_watched(profile: dict, all_movies: list[dict]) -> list[str]:
    """
    Ask the user for their previously watched movies.
    Merges new input with the profile's saved watch history.
    """
    saved = profile.get("watched_movies", [])
    hint = ""
    if saved:
        hint = f"\n  (Saved watch history: {', '.join(saved[:5])}"
        if len(saved) > 5:
            hint += f" … +{len(saved)-5} more"
        hint += ")"

    print(hint)
    raw = input(
        "  Enter previously watched movies (comma-separated, or ENTER to skip): "
    ).strip()

    if not raw:
        return saved

    matched, unmatched = parse_movie_input(raw, all_movies)

    if unmatched:
        print(
            f"\n  {YELLOW}Titles not found in dataset and will be ignored:{RESET}"
        )
        for t in unmatched:
            print(f"    • {t}")

    # Merge new entries with saved history (deduplicated, order-preserved)
    combined: list[str] = list(saved)
    for title in matched:
        if title not in combined:
            combined.append(title)

    return combined


def _flow_get_recommendations(
    all_movies: list[dict], profile: dict, profiles: dict
) -> None:
    """
    Full recommendation workflow:
      1. Collect genres and watch history.
      2. Score and rank movies.
      3. Display results.
      4. Optionally save to profile.
    """
    print_header("Get Personalised Recommendations")

    # Collect inputs
    fav_genres = _prompt_genres(profile)
    if not fav_genres:
        print(f"  {RED}Please enter at least one genre to get recommendations.{RESET}")
        return

    watched = _prompt_watched(profile, all_movies)

    top_n = get_positive_int(
        "  How many recommendations do you want? [default 5]: ",
        default=5,
    )

    # Persist updated inputs to profile
    profile["favorite_genres"] = fav_genres
    profile["watched_movies"] = watched
    save_profiles(profiles)

    # Build recommendations
    recs = build_recommendations(all_movies, fav_genres, watched, top_n)

    if not recs:
        print(
            f"\n  {YELLOW}No recommendations found for the given inputs.\n"
            f"  Try different genres or reduce the watched-movies list.{RESET}"
        )
        return

    # Display results
    print_header(f"Top {len(recs)} Recommendations for {profile['username']}")
    for rank, rec in enumerate(recs, start=1):
        print(format_recommendation(rec, rank))

    print(f"\n{CYAN}{'═'*55}{RESET}\n")

    # Persist session to history
    record_recommendation_session(profile, fav_genres, recs)

    # Update recently viewed
    for rec in recs:
        update_recently_viewed(profile, rec["movie"]["title"])

    save_profiles(profiles)


def _flow_search(all_movies: list[dict]) -> None:
    """Search movies by genre, title, and/or year."""
    print_header("Search Movies")

    print("  Search filters (leave blank to skip):")
    genre_q = input("    Genre  : ").strip()
    title_q = input("    Title  : ").strip()
    year_raw = input("    Year   : ").strip()

    year_q: int | None = None
    if year_raw:
        try:
            year_q = int(year_raw)
        except ValueError:
            print(f"  {YELLOW}Invalid year '{year_raw}' – skipping year filter.{RESET}")

    if not genre_q and not title_q and year_q is None:
        print(f"  {YELLOW}No search criteria entered.{RESET}")
        return

    results = search_movies(
        all_movies,
        genre=genre_q or None,
        title=title_q or None,
        year=year_q,
    )

    if not results:
        print(f"\n  {RED}No movies matched your search.{RESET}")
        return

    print(f"\n  {GREEN}{len(results)} result(s) found:{RESET}\n")
    for idx, movie in enumerate(results, start=1):
        print(format_movie_card(movie, rank=idx))
        print_divider()


def _flow_view_profile(profile: dict) -> None:
    """Display the active user's profile summary."""
    print_header(f"Profile — {profile['username']}")

    genres = profile.get("favorite_genres") or ["(none saved)"]
    watched = profile.get("watched_movies") or ["(none)"]
    favourites = profile.get("favorite_movies") or ["(none)"]
    recently = profile.get("recently_viewed") or ["(none)"]
    history = profile.get("recommendation_history", [])

    print(f"\n  {BOLD}Username        :{RESET} {profile['username']}")
    print(f"  {BOLD}Member since    :{RESET} {profile.get('created_at', 'N/A')[:10]}")
    print(f"  {BOLD}Last active     :{RESET} {profile.get('last_active', 'N/A')[:10]}")
    print(f"\n  {BOLD}Favorite Genres :{RESET} {', '.join(genres)}")
    print(f"  {BOLD}Watched Movies  :{RESET} {', '.join(watched[:5])}"
          + (f"  … (+{len(watched)-5} more)" if len(watched) > 5 else ""))
    print(f"  {BOLD}Favorite Movies :{RESET} {', '.join(favourites[:5])}"
          + (f"  … (+{len(favourites)-5} more)" if len(favourites) > 5 else ""))
    print(f"  {BOLD}Recently Viewed :{RESET} {', '.join(recently[:5])}")

    if history:
        print(f"\n  {BOLD}Last Recommendation Session:{RESET}")
        last = history[0]
        print(f"    Date     : {last['timestamp'][:10]}")
        print(f"    Genres   : {', '.join(last['genres_requested'])}")
        print(f"    Got      : {', '.join(last['recommended'][:3])}"
              + (f"  … (+{len(last['recommended'])-3} more)"
                 if len(last["recommended"]) > 3 else ""))


def _flow_manage_favourites(
    profile: dict, all_movies: list[dict], profiles: dict
) -> None:
    """Add or remove movies from the user's favourites list."""
    print_header("Manage Favourite Movies")
    favs: list[str] = profile.setdefault("favorite_movies", [])

    print(f"  Current favourites: {', '.join(favs) if favs else '(none)'}")
    print("\n  1. Add a favourite")
    print("  2. Remove a favourite")
    print("  3. Back")

    choice = input("\n  Choice: ").strip()

    if choice == "1":
        raw = input("  Title to add: ").strip()
        matched, _ = parse_movie_input(raw, all_movies)
        for title in matched:
            if title not in favs:
                favs.append(title)
                print(f"  {GREEN}'{title}' added to favourites.{RESET}")
            else:
                print(f"  {YELLOW}'{title}' is already in favourites.{RESET}")
        save_profiles(profiles)

    elif choice == "2":
        raw = input("  Title to remove: ").strip()
        if raw in favs:
            favs.remove(raw)
            print(f"  {GREEN}'{raw}' removed from favourites.{RESET}")
            save_profiles(profiles)
        else:
            print(f"  {YELLOW}'{raw}' not found in your favourites.{RESET}")

    elif choice == "3":
        return
    else:
        print(f"  {YELLOW}Invalid choice.{RESET}")


# ──────────────────────────────────────────────
# Application entry-point
# ──────────────────────────────────────────────

BANNER = f"""
{CYAN}╔══════════════════════════════════════════════════════╗
║         🎬  MOVIE RECOMMENDATION SYSTEM  🎬            ║
║          Powered by Rule-Based Intelligence            ║
╚══════════════════════════════════════════════════════╝{RESET}
"""

MENU = f"""
{BOLD}  Main Menu{RESET}
  ──────────────────────────────────────
  {CYAN}1.{RESET}  Get Recommendations
  {CYAN}2.{RESET}  Search Movies
  {CYAN}3.{RESET}  View Dataset Statistics
  {CYAN}4.{RESET}  View My Profile
  {CYAN}5.{RESET}  Manage Favourite Movies
  {CYAN}6.{RESET}  Exit
  ──────────────────────────────────────
"""


def run_app() -> None:
    """
    Main application loop.

    Loads the dataset and user profiles, prompts for a username,
    then enters the menu loop until the user selects Exit.
    """
    print(BANNER)

    # ── Load dataset ─────────────────────────────────────────────────────
    try:
        all_movies = load_movies()
        print(f"  {GREEN}✔ Dataset loaded: {len(all_movies)} movies.{RESET}\n")
    except (FileNotFoundError, ValueError) as exc:
        print(f"  {RED}✘ Failed to load dataset: {exc}{RESET}")
        sys.exit(1)

    # ── Login / profile selection ─────────────────────────────────────────
    profiles = load_profiles()
    username = input("  Enter your username (new or existing): ").strip()

    if not username:
        username = "guest"
        print(f"  {YELLOW}No username entered; using 'guest'.{RESET}")

    profile = get_or_create_profile(profiles, username)
    save_profiles(profiles)
    print(f"\n  {GREEN}Welcome, {BOLD}{profile['username']}{RESET}{GREEN}!{RESET}")

    # ── Menu loop ─────────────────────────────────────────────────────────
    while True:
        print(MENU)
        choice = input("  Your choice: ").strip()

        if choice == "1":
            _flow_get_recommendations(all_movies, profile, profiles)

        elif choice == "2":
            _flow_search(all_movies)

        elif choice == "3":
            display_statistics(all_movies)

        elif choice == "4":
            _flow_view_profile(profile)

        elif choice == "5":
            _flow_manage_favourites(profile, all_movies, profiles)

        elif choice == "6":
            print(f"\n  {CYAN}Thanks for using the Movie Recommender. Goodbye! 👋{RESET}\n")
            break

        else:
            print(f"  {YELLOW}Invalid choice '{choice}'. Please enter 1–6.{RESET}")


# ──────────────────────────────────────────────
# Script entry
# ──────────────────────────────────────────────

if __name__ == "__main__":
    run_app()