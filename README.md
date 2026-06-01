# 🎬 Movie Recommendation System

A beginner-friendly, **rule-based** AI recommendation engine built in pure Python —
no machine-learning libraries required. It demonstrates how recommendation systems
work under the hood through scoring, pattern matching, and ranked retrieval.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Features](#features)
3. [Recommendation Algorithm](#recommendation-algorithm)
4. [Project Structure](#project-structure)
5. [Installation](#installation)
6. [Usage Examples](#usage-examples)
7. [Configuration](#configuration)
8. [Future Improvements](#future-improvements)

---

## Project Overview

Most recommendation systems feel like magic — this project removes the curtain.
Instead of neural networks or collaborative filtering, it uses a **transparent
scoring system** that any beginner can read, understand, and extend.

Users enter their favourite genres and previously-watched movies; the engine
calculates a score for every unwatched movie in the dataset and returns the
top-N picks with plain-English explanations.

---

## Features

| Feature | Details |
|---|---|
| 🎯 Smart Recommendations | Genre matching, watch-history similarity, rating bonus, diversity bonus |
| 💬 Recommendation Explanations | Every result shows exactly *why* it was chosen |
| 🔍 Multi-Criteria Search | Filter by genre, title substring, and/or release year |
| 📊 Dataset Statistics | Totals, movies-per-genre bar chart, highest-rated movie, average rating |
| 👤 User Profiles | Persistent JSON profiles — genres, watch history, favourites |
| 📜 Recommendation History | Last 20 sessions stored per user |
| ⭐ Favourite Movies | Add / remove a personal favourites list |
| 🕐 Recently Viewed | Automatically tracked per session |
| 📈 Confidence % | Each recommendation shows a 0–100 % confidence score |
| 🛡️ Robust Error Handling | Missing files, bad inputs, corrupted data — all handled gracefully |

---

## Recommendation Algorithm

The engine assigns a **total score** to each candidate movie using four rules:

```
Score = genre_match_score
      + watch_history_similarity_score
      + high_rating_bonus
      + diversity_bonus
```

### 1 — Genre Match Score  (+3 per matching genre)

For every genre the movie shares with the user's stated favourite genres,
it earns **3 points**. A Sci-Fi/Action movie when the user likes both earns 6.

### 2 — Watch-History Similarity Score  (+2 per shared genre)

The engine builds a union of all genres from the user's previously-watched
movies. For each genre the candidate shares with that union, it earns **2 points**.
This surfaces movies that are thematically similar to what the user already enjoys.

### 3 — High-Rating Bonus  (+1 point)

Movies with a rating **above 8.0** earn a 1-point quality bonus.

### 4 — Diversity Bonus  (+1 point)

To avoid a homogeneous list, a movie earns 1 extra point if its release year
differs from all already-selected movies by **5 or more years**.

### Eligibility & Ranking

* Movies the user has already watched are **never recommended**.
* Movies with a **score of 0** are omitted entirely.
* Results are sorted **descending by score**, with IMDb rating as the tiebreaker.
* A **confidence percentage** (5–99 %) is computed by linear scaling against
  the highest score in the result set.

---

## Project Structure

```
movie_recommender/
│
├── movies.json          # Dataset — 34 movies with genres, year, rating, description
├── recommender.py       # Core engine + interactive CLI menu loop
├── utils.py             # Helpers: I/O, validation, display, profile persistence
├── user_profiles.json   # Auto-generated; stores all user profiles (git-ignore this)
├── requirements.txt     # No third-party dependencies
└── README.md            # This file
```

---

## Installation

### Prerequisites

* Python **3.10** or later (uses `int | None` union syntax)
* No external packages needed

### Steps

```bash
# 1. Clone or download the project
git clone https://github.com/your-username/movie-recommender.git
cd movie-recommender/movie_recommender

# 2. (Optional) create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Run the application
python recommender.py
```

---

## Usage Examples

### Starting the app

```
$ python recommender.py

╔══════════════════════════════════════════════════════╗
║         🎬  MOVIE RECOMMENDATION SYSTEM  🎬          ║
║          Powered by Rule-Based Intelligence          ║
╚══════════════════════════════════════════════════════╝

  Enter your username (new or existing): alice
  Welcome, alice!
```

### Getting recommendations

```
  Enter favorite genres: Sci-Fi, Thriller
  Enter previously watched movies: Inception, Interstellar
  How many recommendations do you want? [default 5]: 3

  #1  The Matrix  (1999)
      ★★★★★★★★★☆  Rating: 8.7/10
      Score: 14 pts  |  Confidence: 99%
      Why recommended:
        ✔  Matches your interest in Sci-Fi, Thriller (+6 pts)
        ✔  Similar to movies you've watched: Sci-Fi, Action (+4 pts)
        ✔  Highly rated (8.7/10) (+1 pt)
        ✔  Adds variety — released in 1999 (+1 diversity pt)
```

### Searching movies

```
  Genre  : Sci-Fi
  Title  :
  Year   : 2021

  1 result(s) found:
  #1  Dune  (2021)
      ★★★★★★★★☆☆  Rating: 8.0/10
      Genres: Sci-Fi, Adventure, Drama
```

### Dataset statistics

```
  Total Movies       : 34
  Year Range         : 1972 – 2021
  Average Rating     : 8.35/10
  Highest Rated      : The Shawshank Redemption (9.3/10, 1994)

  Movies per Genre:
    Drama                  ████████████████████████   20
    Sci-Fi                 ████████████████           13
    Thriller               ████████████               10
    ...
```

---

## Configuration

All scoring weights are defined as module-level constants in `recommender.py`:

| Constant | Default | Meaning |
|---|---|---|
| `GENRE_MATCH_SCORE` | 3 | Points per genre matching user's favourites |
| `HISTORY_SIMILARITY_SCORE` | 2 | Points per genre shared with watched movies |
| `HIGH_RATING_BONUS` | 1 | Bonus for movies rated above threshold |
| `HIGH_RATING_THRESHOLD` | 8.0 | Rating cutoff for the quality bonus |
| `DIVERSITY_YEAR_GAP` | 5 | Minimum year gap to earn the diversity bonus |

Edit these constants to tune the engine's behaviour without touching any logic.

---

## Future Improvements

* **Collaborative Filtering** — "Users like you also watched…" by clustering profiles
* **Content-Based TF-IDF** — score movies by description keyword overlap
* **Weighted Genres** — let users rank how much they care about each genre
* **Mood-Based Filtering** — recommend by feeling (e.g. "something light")
* **CLI Colours Config** — allow disabling ANSI colours for non-TTY environments
* **Web UI** — expose the engine as a Flask/FastAPI service with a React frontend
* **Export** — save recommendations to PDF or CSV for sharing

---

## License

MIT — free for personal and educational use.
