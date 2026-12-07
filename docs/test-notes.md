// an observation i don't write down becomes a test i never write.

# Test notes: Pod testnet REST API

Stuff i poked at in the Pod testnet API. Every line is either a test idea (behavior i want covered)
or a finding (server, spec and docs disagree, someone is lying, gotta figure out who).

Status legend:
- `open` -> not implemented / not verified yet
- `covered` -> automated test exists, link it or it didn't happen
- `reported` -> filed somewhere a human will read it (hopefully)

// open ≠ broken. open = party hasn't cleared that encounter yet.
// NO XP for boss fights you haven't entered. i'm looking at you, past-me.

## Test ideas: boundaries & negative stuff

| ID   | Area              | Input / condition                             | What happened                                                  | Source       | Status |
| ---- | ----------------- | --------------------------------------------- | -------------------------------------------------------------- | ------------ | ------ |
| T-01 | `{account}` param | `0xZZ` (too short)                            | 400, `text/plain`, "invalid string length"                     | curl, Oct 26 | open   |
| T-02 | `{account}` param | right length (40 hex chars) + one non-hex char | not tried yet. expect 400 from the hex check                   | idea         | open   |
| T-03 | `{account}` param | validation order: length before hex           | `0xZZ` dies on length, never even reaches hex check            | curl, Oct 26 | open   |
| T-04 | errors, all of em | any 4xx/5xx                                   | body = plain text, NOT json. `response.json()` will throw      | spec + curl  | open   |
| T-05 | `GET clob/status` | unknown query param `?foo=bar`                | 200, normal body. unknown params just ignored (spec silent)    | curl, Nov 17 | open   |

(!!!T-02 is literally one curl. have to do it before coffee n2...)

## Findings: server vs spec vs docs (trust issues edition)

| ID   | Where            | Spec says                                    | Docs page says                          | Server does                                              | Severity                                                                    | Status |
| ---- | ---------------- | -------------------------------------------- | --------------------------------------- | -------------------------------------------------------- | --------------------------------------------------------------------------- | ------ |
| F-01 | `getActivity`    | 422 `text/plain` when `from > to`            | only lists 400, 404, 503, 500           | not tried yet                                            | to verify                                                                   | open   |
| F-02 | `getMarkets`     | `MarketStatic` has zero `required` fields    | —                                       | always sends the core fields anyway                      | spec gap: a market with no `id` is technically valid by contract. wut       | open   |
| F-03 | unknown routes   | "All routes allow any origin (CORS)"         | (same)                                  | 404 comes back WITHOUT `access-control-allow-origin`     | low: browsers see a CORS error instead of 404. backend clients don't care   | open   |
| F-04 | GET-only routes  | "All routes are GET"                         | —                                       | OPTIONS -> 200, but `allow: GET,HEAD` doesn't list OPTIONS | low: prob the Caddy proxy answering CORS preflight before the API sees it  | open   |
| F-05 | GET-only routes  | HEAD not mentioned                           | —                                       | HEAD works: GET headers, no body                         | info: undocumented, but behaves correctly                                   | open   |
| F-06 | spec `servers`   | `https://rpc.podtestnet.dev/v1`              | `https://staging-rpc.podtestnet.dev/v1` | old host = silence. new host works                       | spec outdated                                                               | open   |
| F-07 | `getMarketStats` | "Statistics for every market"                | —                                       | disabled markets skipped (e.g. `0x…3a` TEST/USD)         | low: "every" is doing a lot of heavy lifting there                          | open   |
| F-08 | `getMarkets`     | `MarketStatic` has no `owner` field          | —                                       | every market has `owner` (an address)                    | low: surprise field                                                         | open   |

(F-04: i *think* it's Caddy. i don't KNOW it's Caddy. Gotta check response headers for a `server:` header before writing "Caddy" in a real bug report.)

## How to read a response (cheat sheet bc i keep forgetting)

A response = 3 parts. each one has its own reader and its own types.

| Part        | Example                                  | Read with            | Type                                  |
| ----------- | ---------------------------------------- | -------------------- | ------------------------------------- |
| Status line | `HTTP/2 200`                             | `response.status()`  | number (`200`, NOT `"200"`)           |
| Headers     | `content-type: application/json`         | `response.headers()` | object of strings, names lowercased   |
| Body        | `[{ "maker_fee": "0.000150", ... }]`     | `response.json()`    | parsed JSON, field types vary         |
|             | `Invalid URL: Cannot parse ...` (errors) | `response.text()`    | string (errors are plain text, again) |

Rules, aka things that already bit me:
- status is a number: `expect(response.status()).toBe(200)`
- content-type -> `toContain('application/json')`, bc servers love sneaking in `; charset=utf-8`
- check status BEFORE parsing body. `response.json()` throws on plain-text errors
- field types come from the spec, not from vibes:
  - amounts, prices, fees, sizes -> decimal **strings** (`"0.000150"`, `"1000000000000"`)
  - counts, durations in µs, leverage -> **numbers** (`20`, `500000`)
  - anything that can go past JS safe integer range -> compare as strings, bc `JSON.parse` rounds them silently and doesn't even say sorry
- matchers: `toBe` for numbers/strings, `toEqual` for arrays/objects

// don't cast response.json() on a plain-text error and then blame the API when your test explodes.
// that's not a critical hit. that's friendly fire.

## Big numbers (here be dragons)

JS numbers are exact only up to 2^53 − 1 (9007199254740991). Pod amounts use 18 decimals,
so most raw values are WAY above that. normal numbers = silent corruption. fun!

- `BigInt` for integer comparisons and math:

  ```ts
  const rawAmount = BigInt('0x14d1120d7b160000'); // hex
  expect(rawAmount).toBe(1500000000000000000n);

  const lotSize = BigInt(market.lot_size); // decimal string from the API
  expect(lotSize > 0n).toBe(true);
  ```

- `BigInt` eats **strings** (decimal or `0x` hex) with zero precision loss
- `BigInt` can NOT fix a value `JSON.parse` already rounded. fields sent as huge JSON **numbers** (e.g. order `end`: 18446744073709551615) -> read from `response.text()`, not `response.json()`
- JSON has no BigInt type. `JSON.stringify({ x: 1n })` throws. convert first: `x.toString()`
- never mix BigInt and number in math: `1n + 1` -> TypeError. ask me how i know.

```ts
const text = await response.text();

const body = JSON.parse(
  text,
  (key, value, context) =>
    typeof value === 'number' && !Number.isSafeInteger(value)
      ? BigInt(context.source) // the digits exactly as they were in the JSON text
      : value, // normal-sized numbers stay normal
);
```

(i don't fully get this mechanic yet. `context` is the third reviver arg, "JSON.parse source text access". it's newish and NOT everywhere. Have to READ THE PROPOSAL + check our Node version. pretty sure it needs Node 21+, otherwise `context` is just undefined and this whole trick quietly dies.)

// BigInt helps, but only if you save the original digits BEFORE the damage is done.
// a parser can't resurrect info it already destroyed. rip precision.

### Negative scenarios & limits (GET /clob/markets)

keep the existing unsupported-method, HEAD and CORS tests. they already cover the useful negative/method cases for a GET-only endpoint.
no endpoint params to make invalid (pity..) and the spec lists no endpoint-specific errors. so i'm NOT asserting that random query params, a request body or a weird Accept header must return some specific error status. that'd be me inventing a contract.
suffixed/unrelated paths -> that's routing behavior, not /clob/markets behavior.
real gap = semantic validation beyond the schema, esp. fees and market config values.

scope discipline: not every weird thing is this endpoint's boss fight. a suffixed path might find a routing bug, but it doesn't magically become a /clob/markets test.
explore the whole map, fine. but don't pretend every encounter belongs to the current quest. that's how a test suite turns into a 400-hour open-world game with no main storyline.

### Semantic field invariants

schema checks types and formats. but a bunch of fields are just "string" or "integer" in the spec.
ideas:
- maker/taker fees in the documented six-decimal format
- `lot_size`, `tick_precision`, `auction_interval_us` > 0

these are MY assumptions, not contract. unless Pod confirms them.

side quest: The Meaning of the Number. a field can pass its type check and still be nonsense. "banana" is a string. zero is an integer. neither makes it valid.
but careful: a QA's reasonable assumption is still an assumption. don't quietly upgrade your homebrew rule into the official API contract. (Okay, gotta remember to ask Pod before turning these into hard asserts.)

### Lifecycle consistency

spec says `live_at_us`, `disable_at_us`, `settlement_price` are optional lifecycle-ish fields. could check combos that make sense from the descriptions, like: settlement price shouldn't show up before settlement.
BUT only after confirming the lifecycle rules with Pod. right now the schema checks their types, not their relationships.

state-machine encounter: every field valid on its own, combo tells a totally impossible story. that's where state-transition testing earns its keep.
before declaring the lifecycle cursed, ask the people who designed it what the rules actually are. (put this on the questions-for-Pod list. which doesn't exist yet. make the list.)

### Forward compatibility

spec doesn't say if extra fields are allowed. add a check/schema test that an undocumented additive field doesn't make validation fail.
live response ALREADY has an undocumented `owner` field -> F-08 above.

future-proofing: today it's `owner`. tomorrow it's another field nobody told us about. a resilient client should be able to meet a new party member without throwing everyone out of the tavern.
unknown fields ≠ automatically dangerous. rejecting every harmless addition = a compat bug we made ourselves.
(for Zod: default `z.object()` strips unknown keys, it doesn't fail on them. `.strict()` is what fails. so check which one i actually used before writing this test. dunno off the top of my head.)

### Empty-list behavior

current success test wants at least one market. but the OpenAPI array schema doesn't require non-empty -> an empty array is contract-valid.
options: keep the assertion but label it as a live-environment expectation, OR split it from contract conformance. so a valid empty response isn't flagged as a schema failure.

the empty dung problem: a successful expedition can return an empty room. expecting treasure doesn't mean the dungeon broke its contract.
separate what the API promises from what today's environment happens to contain. otherwise an empty market list = false alarm instead of useful evidence.
