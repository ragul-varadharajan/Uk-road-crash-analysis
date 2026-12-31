# How to contribute

Questions, corrections and ideas are welcome. You don't need to be an expert in road safety or SQL.

## Report a mistake or ask a question

[Open an issue](https://github.com/ragul-varadharajan/Uk-road-crash-analysis/issues/new) and say what you were looking at, what you expected and what you saw. If it's about a number, add the page of the dashboard or the question in [RESULTS.md](RESULTS.md) it came from.

## Suggest a change

1. Fork the repo and make a new branch.
2. Make one change at a time, so it's easy to review.
3. If you change the SQL, run `python scripts/build.py`. It stops if any of the ten checks fails.
4. If a result changes, say which one and why in the pull request.

For a bigger change, open an issue first so we can agree on it.

## Good places to start

- Make a sentence in the README or [DATA_GUIDE.md](DATA_GUIDE.md) clearer.
- Look at a town or region you know and check that the results make sense.
- Add a new question to [`sql/06_analysis.sql`](sql/06_analysis.sql).
- Look at a different group, such as e-scooter riders or older drivers.

## Two rules for the data

- Never guess a person's age or sex. If it's missing, it stays as unknown.
- Only fill a gap if you can test how often the rule gets it right.
