# Wordle API Solver

A small Python program that automatically plays Wordle-style games against a random hidden word via a public HTTP API.

## API

**Base URL:** `https://wordle.votee.dev:8000/random`

| Parameter | Required | Description |
|-----------|----------|-------------|
| `guess`   | Yes      | The word you are guessing. |
| `size`    | No       | Word length (default `5`). |
| `seed`    | No       | Fixes the hidden word for the whole game. The solver picks one automatically each run (you do not type it). |

On success (HTTP 200), the response is a JSON array of objects with at least `slot`, `guess`, and `result`. Each `result` is one of:

- `"correct"` — letter in the right place
- `"present"` — letter in the word but wrong place
- `"absent"` — letter not in the word (given other feedback)

Invalid requests return HTTP 422 with an error message in the JSON body.

Documentation: [wordle-random-api-demo.vercel.app](https://wordle-random-api-demo.vercel.app)

## Installation

- **Python:** 3.10+ recommended (3.9+ works if you adjust type hints).
- Install dependencies:

  ```bash
  pip install -r requirements.txt
  ```

### Word list: `wordfreq`

Candidate words are loaded at runtime with [`wordfreq`](https://github.com/rspeer/wordfreq) (`top_n_list("en", …)`), not from a hard-coded list in the source. That gives a large, frequency-ranked English vocabulary without maintaining a local `words.txt`. More common words appear first, which tends to match everyday Wordle-style answers better than a raw dump of rare dictionary entries.

## Usage

Basic run (default 5-letter words, up to 6 attempts):

```bash
python solver.py
```

With options:

```bash
python solver.py --size 5
python solver.py --max-attempts 10
python solver.py --size 5 --max-attempts 8
python solver.py --top-n 100000
```

## How the solver works

1. **Start a game** — Picks a random `seed` and sends it on every API call so all guesses target the same hidden word.
2. **Load candidates** — Fetches the top N English words from `wordfreq` and keeps those matching `--size`.
3. **Initial guess** — Uses `arise` if it is in the list; otherwise the first loaded word.
4. **API feedback** — Sends each guess to the API and reads per-letter results.
5. **Filter** — Removes any candidate that would not produce the same feedback if it were the answer (standard Wordle scoring).
6. **Next guess** — Picks a remaining candidate that shares the fewest letters with the last guess (simple diversity heuristic), then repeats until all letters are correct or `--max-attempts` is reached.

## Emoji output

| API result | Emoji |
|------------|-------|
| `correct`  | 🟩    |
| `present`  | 🟨    |
| `absent`   | ⬛    |

Example:

```text
ARISE  ⬛🟩⬛⬛🟩
WROTE  🟩🟩🟩🟩🟩

Solved in 7 attempt(s)!
```

## Disclaimer

This project is for educational and demonstration purposes. Use the API responsibly, respect the provider’s terms of service, and avoid excessive request rates.
