from pathlib import Path
import schemathesis

SPEC = Path(__file__).parent.parent / "spec" / "pod-rest.yaml"

schema = schemathesis.openapi.from_path(SPEC)


@schemathesis.check
def market_list_is_not_empty(ctx, response, case):
    if case.method != "GET" or response.status_code != 200:
        return
    assert len(response.json()) > 0, "no markets returned"


@schemathesis.check
def market_ids_exist_and_are_unique(ctx, response, case):
    if case.method != "GET" or response.status_code != 200:
        return
    ids = [market.get("id") for market in response.json()]
    assert None not in ids, "a market has no id"
    assert len(ids) == len(set(ids)), "two markets share an id"


@schema.include(operation_id="getMarkets").parametrize()
def test_markets_follow_the_spec(case):
    case.call_and_validate()