# Quote follow-up dry run

This is a local simulation of quote follow-ups. A customer reply or booking stops the sequence. Every event is fictional. Nothing calls a service, schedules a job or sends a message.

## Run locally

With Node.js 24, from this folder, run `node --test --test-reporter=spec followup.test.cjs`. The suite covers decisions, replay, input validation, browser script parity in an isolated JavaScript context and both generated Code node bodies with simulated inputs. No dependencies are required.

For a page next to the `core` folder, load the classic script and replay one prefix at a time.

```html
<script src="core/followup.js"></script>
<script>
  const events = window.QuoteFollowup.scenario('reply');
  const current = window.QuoteFollowup.run(events.slice(0, 5));
  console.log(current.status, current.cancelled); // stopped [2, 3]
</script>
```

In CommonJS, use `const { scenario, run } = require('./followup.js')`. Each call to `run` is independent and consumes the complete event history for a single quote. The simulation uses explicit UTC timestamps and never reads the system clock.

| Scenario | Dry runs | Duplicates | Cancelled steps | Blocked due events |
| --- | ---: | ---: | --- | ---: |
| `reply` | 1 | 1 | 2, 3 | 1 |
| `booking` | 0 | 0 | 1, 2, 3 | 1 |
| `accepted` | 0 | 0 | 1, 2, 3 | 1 |
| `optout` | 0 | 0 | 1, 2, 3 | 1 |
| `noConsent` | 0 | 0 | none created | 1 |

A dry run records one eligible follow-up. A cancelled step is removed from the pending list. A blocked due event shows what happens if a callback still arrives after cancellation.

## Decision rules

- Every event supplies `id`, `quoteId`, `type` and an ISO UTC `at` timestamp with seconds and optional three-digit milliseconds. A `consent` event must have an explicit boolean `granted`, a `quote` must specify `status` as `open`, `accepted` or `closed`, and a `due` must specify `step` as 1, 2 or 3.
- For this demo only, consent must precede an open quote. The example offsets are 24, 72 and 168 elapsed hours after the quote. The caller supplies due events manually. A step must be due, pending and next in sequence.
- A `reply`, `booking`, `accepted`, `closed`, `optout` or withdrawal of consent is terminal. A late stop is honored on arrival. A stop at the exact same instant as a due event wins in either order within a single input batch. A stale non-stop event cannot rearm the sequence.
- Repeating the same event ID or presenting a completed step with a new ID records a duplicate. Conflicting reuse of an ID, mixed quote IDs, malformed dates and invalid fields throw an error. Replaying a full history returns the same simulated decisions.

## n8n Code node

The inactive [workflow JSON](./n8n-dry-run.json) has only a Manual Trigger and two JavaScript Code nodes. The first Code node produces five independent fictional histories. The second runs the shared decision logic and returns five summaries with timelines. The [paste-ready JavaScript](./n8n-code.txt) contains just the second node body. Its mode is **Run Once for All Items**. It accepts a separate complete history for each input item.

```json
[
  {
    "json": {
      "scenario": "early-booking",
      "events": [
        {"id":"C","quoteId":"Q-1","type":"consent","granted":true,"at":"2026-12-14T14:00:00Z"},
        {"id":"Q","quoteId":"Q-1","type":"quote","status":"open","at":"2026-12-14T14:05:00Z"},
        {"id":"B","quoteId":"Q-1","type":"booking","at":"2026-12-14T18:00:00Z"},
        {"id":"D","quoteId":"Q-1","type":"due","step":1,"at":"2026-12-15T14:05:00Z"}
      ]
    }
  }
]
```

The expected result has `status = "stopped"`, `stopReason = "booking"`, zero dry runs and one blocked callback. Running `node build-workflow.cjs` regenerates both files directly from [followup.js](./followup.js).

The Code node bodies ran locally with a simulated `$input.all()`. Import and execution in an actual n8n instance remain unverified. See n8n's [Code node](https://docs.n8n.io/code/code-node/), [input methods](https://docs.n8n.io/code/builtin/current-node-input/), [item structure](https://docs.n8n.io/data/data-structure/), [Manual Trigger](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.manualworkflowtrigger/) and [workflow import](https://docs.n8n.io/workflows/export-import/) documentation.

## Limits

All state lives inside one replay. A live implementation would need persistent customer and quote records, contact-wide opt-out handling, deduplication across concurrent executions and a fresh eligibility check immediately before delivery. No CRM, telephony provider or outbound delivery is connected. These demo intervals are illustrative and require client confirmation.
