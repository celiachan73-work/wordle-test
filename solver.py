#!/usr/bin/env python3
"""Automatic Wordle-style solver using the votee random Wordle API."""

import argparse
import secrets
import sys

import requests
from wordfreq import top_n_list

API_URL = "https://wordle.votee.dev:8000/random"
DEFAULT_GUESS = "arise"
TOP_N_WORDS = 50_000
EMOJI = {"correct": "🟩", "present": "🟨", "absent": "⬛"}


def load_words(size: int, top_n: int = TOP_N_WORDS) -> list[str]:
    """Load candidate words of the given length from wordfreq's English list."""
    words = [
        w.lower()
        for w in top_n_list("en", top_n)
        if len(w) == size and w.isalpha()
    ]
    if not words:
        raise ValueError(f"No {size}-letter words found in wordfreq top {top_n} list")
    return words


def score_feedback(answer: str, guess: str) -> list[str]:
    """Wordle-style scoring: how `guess` fares against secret `answer`."""
    n = len(guess)
    result = ["absent"] * n
    remaining = list(answer)

    for i in range(n):
        if guess[i] == answer[i]:
            result[i] = "correct"
            remaining[i] = None

    for i in range(n):
        if result[i] == "correct":
            continue
        if guess[i] in remaining:
            result[i] = "present"
            remaining[remaining.index(guess[i])] = None

    return result


def consistent(candidate: str, guess: str, feedback: list[str]) -> bool:
    return score_feedback(candidate, guess) == feedback


def parse_api_feedback(rows: list[dict]) -> list[str]:
    ordered = sorted(rows, key=lambda r: r["slot"])
    return [row["result"] for row in ordered]


def feedback_emojis(feedback: list[str]) -> str:
    return "".join(EMOJI[r] for r in feedback)


def query_api(
    session: requests.Session,
    guess: str,
    size: int,
    seed: int,
) -> tuple[list[str] | None, str | None]:
    """Returns (feedback, error_message)."""
    params = {"guess": guess, "size": size, "seed": seed}

    try:
        resp = session.get(API_URL, params=params, timeout=30)
    except requests.RequestException as exc:
        return None, f"Network error: {exc}"

    if resp.status_code == 422:
        try:
            body = resp.json()
            if isinstance(body, dict):
                msg = body.get("detail") or body.get("message") or body.get("error")
                if msg is None:
                    msg = str(body)
            else:
                msg = str(body)
        except ValueError:
            msg = resp.text
        return None, f"API error (422): {msg}"

    if not resp.ok:
        return None, f"HTTP {resp.status_code}: {resp.text}"

    rows = resp.json()
    return parse_api_feedback(rows), None


def pick_next_guess(candidates: list[str], last_guess: str) -> str:
    """Pick a candidate that differs most from the last guess to narrow faster."""
    pool = [w for w in candidates if w != last_guess] or candidates
    if len(pool) == 1:
        return pool[0]
    best = pool[0]
    best_score = -1
    for word in pool:
        score = len(set(word) - set(last_guess))
        if score > best_score:
            best_score = score
            best = word
    return best


def solve(size: int, max_attempts: int, top_n: int) -> bool:
    candidates = load_words(size, top_n)
    guess = DEFAULT_GUESS if DEFAULT_GUESS in candidates else candidates[0]
    session = requests.Session()
    # API picks a new random answer on every request without seed; one seed per game.
    game_seed = secrets.randbelow(2**31)

    for attempt in range(1, max_attempts + 1):
        feedback, err = query_api(session, guess, size, game_seed)
        if err:
            print(err, file=sys.stderr)
            print(f"\nFailed after {attempt - 1} successful guess(es).", flush=True)
            return False

        print(f"{guess.upper()}  {feedback_emojis(feedback)}", flush=True)

        if all(r == "correct" for r in feedback):
            print(f"\nSolved in {attempt} attempt(s)!", flush=True)
            return True

        candidates = [w for w in candidates if consistent(w, guess, feedback)]
        if not candidates:
            print(
                "\nNo candidates left — the answer may not be in the loaded word list.",
                flush=True,
            )
            print(f"\nFailed after {attempt} attempt(s).", flush=True)
            return False

        guess = pick_next_guess(candidates, guess)

    print(f"\nFailed after {max_attempts} attempt(s).", flush=True)
    return False


def configure_stdout() -> None:
    """Use UTF-8 on Windows so emoji feedback prints correctly."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, OSError, ValueError):
            pass


def main() -> None:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Wordle API auto-solver")
    parser.add_argument("--size", type=int, default=5, help="Word length (default: 5)")
    parser.add_argument("--max-attempts", type=int, default=6, help="Max guesses (default: 6)")
    parser.add_argument(
        "--top-n",
        type=int,
        default=TOP_N_WORDS,
        help=f"How many English words to load from wordfreq (default: {TOP_N_WORDS})",
    )
    args = parser.parse_args()

    try:
        ok = solve(args.size, args.max_attempts, args.top_n)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
