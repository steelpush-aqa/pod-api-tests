---
name: spec-drift
description: Compare one Pod API operation across three sources of truth — the vendor docs snapshot, the OpenAPI spec, and the live testnet response — and report every mismatch as a finding row for docs/test-notes.md. Use when asked to check drift, compare docs/spec/live, or audit an endpoint.
---

# spec-drift

Compare ONE operation at a time (e.g. `getMarkets`). Never batch all endpoints.

## Sources

| #   | Source       | Where                                          |
| --- | ------------ | ---------------------------------------------- |
| 1   | Docs page    | newest file in `docs/vendor/` (dated snapshot) |
| 2   | OpenAPI spec | `spec/pod-rest.yaml`                           |
| 3   | Live API     | `BASE_URL` from `env/.env.testnet` + route     |

State the docs snapshot filename in the report. A finding is only valid against that snapshot.

## Steps

1. Find the operation in `spec/pod-rest.yaml` (by operationId or path). List: path, method,
   query/path params, every response status, response schema fields, which fields are `required`,
   types, patterns, enums, `servers`.
2. Find the same operation in the docs snapshot. List the same items as the docs present them,
   with page numbers.
3. Call the live API once with curl and keep the raw output:
   `curl -s -i "${BASE_URL}<route>"`
   - Routes have NO leading slash after `/v1/`.
   - Errors are plain text: do not parse the body as JSON before checking the status.
   - Some integers exceed JS safe range: compare large numbers as strings from the raw body.
   - Live data changes: compare structure, types and presence of fields, not values.
4. Build a comparison per item: docs vs spec vs live.
5. Check the existing findings in `docs/test-notes.md`. For each mismatch say whether it is:
   - NEW — not yet recorded
   - CONFIRMS F-xx — already recorded, still true
   - CHANGES F-xx — recorded, but a source now says something different (e.g. docs updated)

## Classify each mismatch

- `spec gap` — live/docs have it, spec does not
- `docs gap` — live/spec have it, docs do not
- `undocumented behaviour` — only live has it
- `conflict` — two sources state different things
- `info` — difference with no practical effect

## Output

Write the report to `docs/drift/<operation>-<YYYY-MM-DD>.md` containing:

1. Header: operation, date, docs snapshot filename, spec file, BASE_URL used.
2. The comparison table (item | docs | spec | live).
3. Proposed finding rows, in exactly the test-notes format:
   `| F-?? | <operation> | <docs says> | <spec says> | <live does> | <impact / notes> | open |`
   Use `F-??` for new rows — numbering is decided by the user.
4. A short list of items that could NOT be checked live (e.g. a 503 or 422 that needs special input).

## Rules

- REPORT ONLY. Never edit `spec/pod-rest.yaml`, tests, schemas or `docs/test-notes.md`.
  Show proposed rows; the user copies them in.
- Do not decide which source is "right". A mismatch is a finding, whichever way it goes.
- Do not guess. If something is unclear in a source, write "unclear" and quote the line.
- Do not claim a cause you have not verified (e.g. which proxy sent a header) — say "possible cause".
- Plain language. Short rows.
