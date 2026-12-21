# Marquee Relay

A small theatre publishes **Paper Sky** to two calendars. The City calendar saves the show, but the browser never sees the confirmation. Should the operator click again?

This Python worker drives two local calendar forms in Chromium. A separate SQLite journal remembers which calendar returned a receipt. The example deliberately drops the first confirmation *after* the calendar commits the listing. Restart the worker and inspect both sides of the exchange.

[Read the one-page replay report](Marquee-Relay.pdf)

## Try the failure

Use Python 3.12 in a clean virtual environment. Run from the repository root.

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium --only-shell
python relay.py shows.json --lose-first
python relay.py shows.json
python -m unittest -v
```

On Linux hosts missing browser libraries, use Playwright's `--with-deps` installation option. To use an installed Chromium, set `CHROME_BIN` to the executable path.

Both commands use the same `out/` directory. For a fresh experiment, give both commands a new `--out` path. The two SQLite files are deliberately independent. Open `out/result.json` for the accumulated history and the destination rows.

| Calendar and show | First run | Replay |
| --- | --- | --- |
| City · PS-014 | Receipt missing | Original receipt returned |
| Campus · PS-014 | Confirmed | Skipped |
| City · EF-021 | Confirmed | Skipped |

Three rows should exist after each run. Change the start time of PS-014 in a copy of the batch and run it against the same folder. The journal should record a review event for each affected calendar without overwriting either listing.

## The catch

A local flag alone cannot guarantee safe retries. Here the destination enforces a unique pair of calendar and show ID and checks the payload again. A second identical submission returns the original receipt. A different payload under that ID receives HTTP 409. The browser test starts fresh browser and server instances, then compares the actual destination rows.

On a third-party site without that guarantee, look up the original record by a stable reference before resubmitting. If the result is ambiguous, stop and ask an operator. This demo connects only to its own loopback server. It has no credentials, external publishing, login flow or background scheduler.

## Batch format

Use a JSON array like [shows.json](shows.json). Each performance has a stable code (two uppercase letters, hyphen, three digits), a title, venue-local doors time to the minute and a list of destinations (`City`, `Campus`). Use a new ID for a separate performance. The CLI processes one batch at a time. Review entries require an operator decision outside the demo.

[Browser and HTTP tests](https://github.com/alishbasaqlain/marquee-relay/actions) cover replay, conflict handling and validation. Run the journal and HTTP checks alone with `python -m unittest test_ledger test_calendar` using only the standard library.
