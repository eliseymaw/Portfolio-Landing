# Two local hotels · reservation API

A fictional guest can review the total for one room, request it, and see an operator's decision. No login, identity, payment, notification or external hotel service is involved. All rates, fees and taxes are invented for this demonstration. They do not represent Indian tax rules.

## Run locally

From the `backend` directory, use Python 3.13 with its standard library.

```sh
python -B server.py --port 8770
```

Open [the demo](http://127.0.0.1:8770/) or [the JSON state](http://127.0.0.1:8770/api/state?arrival=2027-01-18&departure=2027-01-20). The server binds to 127.0.0.1. It serves `../frontend/index.html` at `/` and local assets from `../frontend/assets/`. Stop with Ctrl+C. Restarting clears the in-memory SQLite database. All tabs share one demo.

## Check the total

The example date is fixed at 16 December 2026. A stay can last 1 to 30 nights and end by 31 December 2027. The guest occupies each night from arrival until the morning of departure. Another guest can arrive that day. A single room must be free throughout the stay.

All values use whole INR. For 18–20 January 2027 the totals are

| Hotel ID | Rooms | Two nights | Fictional tax | One fee | Guest total |
| --- | ---: | ---: | ---: | ---: | ---: |
| pine | 1 | 2 × 4,200 | 2 × 380 | 240 | 9,400 |
| cedar | 2 | 2 × 4,700 | 2 × 420 | 260 | 10,500 |

1. Read the offers, then set the pine nightly rate to 4,500.
2. Submit the previous 9,400 quote. HTTP 409 returns `price_changed`, with a fresh total of 10,000 and the room still free.
3. Clear the consent checkbox and present the new quote. Once the guest agrees, submit the current quote ID, total and explicit consent. The pending request now holds the room.
4. Retry the identical body. The response includes the same request code and `replayed: true`.
5. Confirm the request. Its accepted price stays fixed through later rate changes. Cancellation releases the room. The operator can also reject a pending request.

## API

For every POST send `Content-Type: application/json` and a JSON object. Dates are ISO calendar dates. Supply both dates together. The default range is 18–20 January 2027.

| Route | Request |
| --- | --- |
| `GET /api/state` | Optional query parameters `arrival` and `departure` |
| `POST /api/requests` | `hotelId`, `arrival`, `departure`, the current `quoteId`, `expectedTotal`, `consent: true` and a unique `requestId` |
| `POST /api/admin/rate` | `{"hotelId":"pine","rate":4500}` |
| `POST /api/admin/decision` | `{"id":"R-0001","action":"confirm"}`. Actions are `confirm`, `reject` and `cancel` |
| `POST /api/reset` | `{}` restores rates and availability. Quote revisions and request numbers continue to advance |

For rate, decision and reset, optional `arrival` and `departure` in the JSON body select the dates returned in the response. They never alter existing reservations.

Every successful call returns `ok: true` with `state`. The latter contains `today`, `arrival`, `departure`, `nights`, `currency`, `offers` and newest-first `requests`. Each offer supplies `hotelId`, `rate`, `taxPerNight`, `fee`, `subtotal`, `tax`, `total`, `capacity`, `available` and an opaque `quoteId`. Request and decision responses also return `request` and `replayed`.

### Example request

Run this example only after reviewing a current offer. In the UI, read the agreement checkbox from the guest. Keep the payload unchanged when retrying after a missing response.

```js
const {state} = await fetch('/api/state').then(r => r.json());
const offer = state.offers.find(row => row.hotelId === 'pine');
const payload = {
  hotelId: offer.hotelId, arrival: state.arrival, departure: state.departure,
  quoteId: offer.quoteId, expectedTotal: offer.total,
  consent: true, requestId: crypto.randomUUID()
};
const result = await fetch('/api/requests', {
  method: 'POST', headers: {'Content-Type': 'application/json'},
  body: JSON.stringify(payload)
}).then(r => r.json());
```

Use a new guest-generated request ID for each distinct submission. IDs may contain 1–80 letters, digits, underscores or hyphens. The returned `R-0001` style code identifies the reservation for subsequent decisions. The same action repeated on the same status returns `replayed: true`.

### Conflicts

An API error returns `ok: false`, an `error` object with `code` and `message`, and the current `state`. An invalid date range returns HTTP 400 with `invalid_dates` and the default range. A missing request code returns HTTP 404. HTTP 409 covers `price_changed`, `consent_required`, `sold_out`, `request_conflict` or `request_closed`. A changed rate invalidates the old quote even if the rate is later restored. Both `pending` and `confirmed` occupy nights. Rejected and cancelled requests are final.

## Verification and limits

Run `python -B -m unittest -v` in this directory. The 24 tests include a temporary loopback HTTP server, simultaneous submissions, identical retries, rollback after a simulated second-night failure, adjacent dates and a case where different rooms are free on different nights.

The availability check, price check and occupied nights share a local transaction. A unique database key prevents two holds for the same room and night. Quotes alone hold no inventory. The demo has no automatic expiry, access controls, permanent storage or integration with live inventory. The server requires explicit consent on a current quote. The UI is responsible for showing the changed price before collecting new consent.
