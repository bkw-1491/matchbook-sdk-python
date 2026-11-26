import json
from datetime import datetime, timezone
from typing import Any

import pytest
from msgspec import field

from matchbook.account import Balance
from matchbook.betting import OfferRequest
from matchbook.exceptions import MatchbookDecodeError
from matchbook.markets.resources import EventParticipant, Price, Runner
from matchbook.resources import BaseModel
from matchbook.utils import decode


class Inner(BaseModel, kw_only=True):
    seen_at: datetime
    price: float = 0.0


class Outer(BaseModel, kw_only=True):
    name: str
    inners: list[Inner | None] = []
    by_id: dict[str, Inner] = field(default_factory=dict, name="byId")
    inner: Inner | None = None
    extra: Any = None


PRICE = {"available-amount": 10, "odds": 2, "side": "back", "decimal-odds": 2.0}


def test_decodes_nested_models_from_kebab_and_renamed_keys_ignoring_unknown_ones():
    outer = decode(Outer, {"name": "a", "unknown-key": 1, "extra": {"x": [1]},
                           "inners": [{"seen-at": "2026-10-22T13:41:15Z", "price": 2}, None],
                           "byId": {"k": {"seen-at": "2026-10-22T13:41:15.5+0100"}},
                           "inner": None})
    assert outer.inners[0] == Inner(seen_at=datetime(2026, 10, 22, 13, 41, 15,
                                                     tzinfo=timezone.utc), price=2.0)
    assert type(outer.inners[0].price) is float and outer.inners[1] is None
    assert outer.by_id["k"].seen_at.utcoffset().total_seconds() == 3600
    assert (outer.inner, outer.extra) == (None, {"x": [1]})


def test_a_list_sent_as_null_keeps_its_default():
    assert decode(Outer, {"name": "a", "inners": None}).inners == []


def test_ints_become_floats_but_bools_do_not():
    assert decode(float, 2) == 2.0 and type(decode(float, 2)) is float
    with pytest.raises(MatchbookDecodeError):
        decode(float, True)
    assert type(decode(Price, PRICE).available_amount) is float


def test_numeric_string_ids_become_ints_and_other_strings_stay():
    runner = decode(Runner, {"id": "123", "name": "Home", "event-id": "-4", "prices": [PRICE]})
    assert (runner.id, runner.event_id) == (123, -4)
    assert decode(int, 7) == 7
    with pytest.raises(MatchbookDecodeError):
        decode(int, "12a")


@pytest.mark.parametrize("tp, value", [
    (Price, {"side": "back"}),  # required fields missing
    (Price, "not an object"),
    (list[int], 5),
    (Inner, {"seen-at": "yesterday"}),
])
def test_a_wrong_shape_is_a_decode_error(tp, value):
    with pytest.raises(MatchbookDecodeError):
        decode(tp, value)


def test_decoding_again_gives_the_same():
    assert decode(Runner, {"id": 1, "name": "a", "prices": [PRICE]}) == decode(
        Runner, {"id": 1, "name": "a", "prices": [dict(PRICE)]})


@pytest.mark.parametrize("number", [5, "5", None])
def test_a_participant_number_decodes_as_an_int_or_a_string(number: object):
    """
    A participant's cloth number decodes whether Matchbook sends it as an
    integer or a string.
    """
    body = {"id": 1, "participant-name": "Alpha", "number": number}
    assert decode(EventParticipant, body).number == number


def test_decodes_a_body_from_bytes_like_its_json():
    body = (b'{"id": "1", "name": "a",'
            b' "prices": [{"side": "back", "odds": 2, "available-amount": 1}]}')
    assert decode(Runner, body) == decode(Runner, json.loads(body))


def test_a_null_in_a_body_keeps_its_default():
    assert decode(Outer, b'{"name": "a", "inners": null}').inners == []


def test_a_request_encodes_set_fields_with_kebab_case_keys():
    offer = OfferRequest(runner_id=1, side="back", odds=2.0, stake=5.0)
    assert offer.to_json() == {"runner-id": 1, "side": "back", "odds": 2.0, "stake": 5.0}


def test_a_response_compares_and_shows_its_fields_without_its_timings():
    body = b'{"id": 1, "balance": 10, "exposure": 0, "commission-reserve": 0, "free-funds": 10}'
    a, b = decode(Balance, body), decode(Balance, json.loads(body))
    a.raw_json, a.latency_ms = body, 5.0
    assert a == b and repr(a) == repr(b) and "latency" not in repr(a)
    assert a.raw == json.loads(body) and b.raw == {}
