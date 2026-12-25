# Spec drift: getMarkets

- **Operation:** `getMarkets` — `GET /clob/markets` (tag: Markets)
- **Date:** 2026-12-16
- **Docs snapshot:** `docs/vendor/pod-docs-markets-2026-12-16.pdf` (pages 5–8: "List Markets", response fields)
- **Spec file:** `spec/pod-rest.yaml` (`MarketStatic`, lines 1044–1081; path lines 73–110)
- **BASE_URL used:** `https://staging-rpc.podtestnet.dev/v1/` (from `env/.env.testnet`)
- **Live call:** `curl -s -i https://staging-rpc.podtestnet.dev/v1/clob/markets` → `HTTP/2 200`, `application/json`, `cache-control: public, max-age=60`, 63 markets, 43980 bytes

## Comparison

| item                                                                             | docs (snapshot p.5–8)                                    | spec                              | live                                                                           |
| -------------------------------------------------------------------------------- | -------------------------------------------------------- | --------------------------------- | ------------------------------------------------------------------------------ |
| Method / route                                                                   | GET `/v1/clob/markets`                                   | GET `clob/markets`                | GET `/v1/clob/markets` ✓                                                       |
| Host                                                                             | `https://brahma.pod.network/v1` (p.5)                    | `https://rpc.podtestnet.dev/v1`   | `staging-rpc.podtestnet.dev` answers; `rpc.podtestnet.dev` gives no response   |
| Query / path params                                                              | none shown                                               | none                              | none sent                                                                      |
| Cache-Control                                                                    | `public, max-age=60`                                     | `public, max-age=60`              | `public, max-age=60` ✓                                                         |
| Responses listed                                                                 | 200 only                                                 | 200 only                          | 200 seen; 503 not tested                                                       |
| Response type                                                                    | array of market objects                                  | array of `MarketStatic`           | array, 63 items ✓                                                              |
| `required` fields                                                                | none (every field "optional")                            | none                              | n/a                                                                            |
| `status`                                                                         | enum `pending, active, disabled, settled`                | same enum                         | `active` (61), `disabled` (2); no `pending`/`settled` seen                     |
| `id`                                                                             | string, `0x` + 64 hex                                    | `Bytes32` (`^0x[a-fA-F0-9]{64}$`) | all 63 match pattern ✓                                                         |
| `owner`                                                                          | string, 40 hex, "only address that may disable/settle/…" | **not in schema**                 | present on 63/63, 40 hex each                                                  |
| `name`                                                                           | `{base_symbol}/{quote_symbol}`                           | string, same pattern text         | e.g. `NVDAx/USD`; pattern not checked                                          |
| `base_token_address` / `quote_token_address`                                     | string, 20-byte hex                                      | `Address` (40 hex)                | all 63 match 40 hex ✓                                                          |
| `base_token_symbol`, `quote_token_symbol`, `base_token_name`, `quote_token_name` | string                                                   | string                            | string ✓                                                                       |
| `market_type`                                                                    | enum `spot, perp`; order rows say `perpetual`            | enum `spot, perp`                 | `spot`, `perp` ✓                                                               |
| `auction_interval_us`                                                            | int64                                                    | integer int64                     | number ✓                                                                       |
| `maker_fee` / `taker_fee`                                                        | decimal fraction, six places                             | string, six places                | all 63 match `^\d\.\d{6}$` ✓                                                   |
| `tick_precision` / `lot_size`                                                    | unsigned 256-bit decimal string, `^[0-9]+$`              | `DecimalUint256`                  | string ✓ (digit pattern not checked)                                           |
| `min_notional`                                                                   | 1e18-scaled decimal string, `"0"` = no floor             | string, same                      | string ✓                                                                       |
| `max_leverage`                                                                   | integer                                                  | integer                           | number; values `20, 40, 2, 0`                                                  |
| `initial_margin`                                                                 | 1e18-scaled decimal string, unrounded                    | string, same                      | string ✓                                                                       |
| `funding_window_us`                                                              | int64                                                    | int64                             | number ✓                                                                       |
| `live_at_us`                                                                     | int64, when `pending` goes live; omitted if none         | int64, same                       | present on 6 markets (all `active` or `disabled`)                              |
| `disable_at_us`                                                                  | int64, scheduled halt; omitted if none                   | int64, same                       | present on 2 (`TEST/USD`, `ANTHROPIC/USD`)                                     |
| `settlement_price`                                                               | 1e18-scaled string, set when a perp halts                | string, same                      | present on 1 (`ANTHROPIC/USD`, perp, disabled) ✓                               |
| Sort order                                                                       | not stated                                               | not stated                        | sorted by `id` ascending (checked: `NVDAx` first, `DEEPSEEK` last by id order) |

## Proposed finding rows

Rows are for the user to copy into `docs/test-notes.md`. Existing rows are cited by ID.

| F-?? | getMarkets | docs: `owner` is a documented field, optional | spec: `MarketStatic` has no `owner` | live: `owner` on 63/63 markets | spec gap: docs and live both have `owner`, spec does not. Test-notes F-08 is still true; docs now document it (the F-08 docs column was blank). | open |

Existing-finding checks (not new rows):

| Finding | Status   | Evidence                                                                                                                                                              |
| ------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| F-02    | CONFIRMS | Spec and docs both have no required fields. Live sends `id`, `status`, `name`, etc. on every market (63/63).                                                          |
| F-06    | CONFIRMS | Spec `servers` still `https://rpc.podtestnet.dev/v1`. That host gave no response; `staging-rpc.podtestnet.dev` answered 200.                                          |
| F-08    | CHANGES  | Docs column was "—" in test-notes. This snapshot documents `owner` (p.6), so the note's "spec has no owner" stays true but the docs now say something. See row above. |

Other mismatches (proposed as new rows, same format):

| F-?? | getMarkets | docs: host `https://brahma.pod.network/v1` | spec: `https://rpc.podtestnet.dev/v1` | live: `staging-rpc.podtestnet.dev` answers, `rpc.podtestnet.dev` silent | conflict: three different hosts for the same API. Live was not tested against `brahma.pod.network` (out of scope for one call). | open |

| F-?? | getMarkets | no statement on sort order | no statement | sorted by `id` ascending | undocumented behaviour: order is stable but not promised. Only `getMarketStats` documents a sort (by `orderbook_id`). | open |

| F-?? | getMarkets | `max_leverage` integer, no range | `max_leverage: { type: integer }`, no range | one market (`TEST/USD`, disabled, spot) has `max_leverage: 0` and `initial_margin: "0"` | undocumented behaviour: `0` is not explained. Possibly a disabled/test market; impact unclear. | open |

| F-?? | getMarkets | example response: `NVDA/USD`, `perp`, id `…01` | example: `BTC/USD`, `perp`, id `…01` | first live market: `NVDAx/USD`, `spot`, id `…01` | info: examples are illustrative, names/types differ from live. No practical effect. | open |

## Items not checked live

- **503 `clob indexer unavailable`:** the spec lists no 503 for getMarkets, and the docs don't either. Not tested because it needs the indexer to be down.
- **400:** not sent. No query parameters exist for this route, so the spec's "bad query" 400 rule does not apply.
- **`status` = `pending` / `settled`:** the spec enum lists them, but no market in this response had either status. Not a mismatch, just not observed.
- **`market_type` = `perpetual` in order rows:** the docs say order rows spell it `perpetual`. Out of scope for this route (checked on `getOrders` instead).
- **Docs host `brahma.pod.network`:** not called. The skill asks for one live call, so this stays unverified.
- **`tick_precision` / `lot_size` digit pattern (`^[0-9]+$`):** not checked against every market, only the decimal-string type.
