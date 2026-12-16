# One lamp, three markets

A synthetic partner lists **LAMP-17** in France, Belgium and Switzerland. France runs a promotion. The next batch pairs a French price of **EUR 0.99** with a Swiss offer incorrectly labelled **EUR 51.00**. The importer rejects the whole batch. France stays at **EUR 44.90**. A corrected Swiss price of **CHF 51.00** then takes effect under the same proposed revision, 102.

| Market | Opening price | After rejected batch | Final price |
| --- | ---: | ---: | ---: |
| France | EUR 49.90 | EUR 44.90 | EUR 44.90 |
| Belgium | EUR 52.00 | EUR 52.00 | EUR 52.00 |
| Switzerland | CHF 54.00 | CHF 54.00 | CHF 51.00 |

## Measured results

Eight [sample files](samples/) produced nine import attempts. Three were applied, one was a replay and five were rejected. The rejected cases cover a stale revision, an empty patch, conflicting prices for one key, an unexpected currency and a changed payload reusing a revision.

All six skipped attempts preserved the price rows and current revision. The three accepted batches inserted three prices and updated two. **All nine PostgreSQL results matched SQLite** on decision, changed price count, revision and complete three-market price list. Compare the [SQLite trace](report.json) with the [PostgreSQL trace](pg/report.json).

**18 tests passed** across the two engines. A simulated failure while SQLite recorded the revision rolled back the preceding price change. In PostgreSQL, a temporary price constraint forced the opposite failure and rolled back the preceding revision change. These are separate tests outside the nine-attempt trace.

## Reproduce

Run these commands from this directory. The Python path uses only the standard library and an in-memory SQLite database.

```sh
python -B replay.py
python -B -m unittest -v
```

For PostgreSQL, install the pinned [PGlite](https://pglite.dev/docs/) package once in the pg folder. Both replays then run offline. The PostgreSQL runner reads the file order and expected results from the SQLite report, passes each original sample to [the SQL function](pg/patch.sql), and compares actual results after each attempt.

```sh
npm --prefix pg ci --ignore-scripts --no-audit --no-fund
node pg/replay.mjs
node --test pg/replay.test.mjs
```

Tested with Python 3.13.15 and SQLite 3.50.4, Python 3.12.14 and SQLite 3.53.1, and Node.js 24.19.0 with PostgreSQL 19.0 in PGlite 0.6.3. The Python suite has 13 tests and the PostgreSQL suite has five.

## Scope

These are illustrative rules for a synthetic partner feed. The sample uses one ordered revision stream per partner, partial price updates, exact integer minor units and a key of partner, market and SKU. Omitted offers stay in place. The Swiss currency rule is explicit. No exchange rate or price anomaly detection is applied. A standalone EUR 0.99 French offer would pass.

All inputs are fictional. The PostgreSQL run used single-process WebAssembly in memory. Hosted Supabase, live feed formats, authentication, concurrent writers, performance and deletion policies remain outside this demonstration.
