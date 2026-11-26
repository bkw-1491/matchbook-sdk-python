import pytest
from conftest import FakeMatchbook, check

from matchbook import MatchbookAPIError, MatchbookClient
from matchbook.execution import MAX_PRICE, subtract_ticks
from matchbook.markets import Runner


def test_get_offers(client: MatchbookClient):
    """
    Offers can be listed, with their edits.
    """
    check(client.get_offers(include_edits=True, per_page=10))


def test_get_offer_unknown(client: MatchbookClient):
    """
    An unknown offer id is an API error, not a decode failure.
    """
    with pytest.raises(MatchbookAPIError) as error:
        client.get_offer(1)
    assert 400 <= error.value.status_code < 500


def test_aggregated_matched_bets(client: MatchbookClient):
    """
    Matched bets can be read aggregated either way.
    """
    check(client.get_aggregated_matched_bets())
    check(client.get_aggregated_matched_bets(aggregation_type="summary"))


def test_cancelled_matched_bets(client: MatchbookClient):
    """
    Cancelled matched bets can be read.
    """
    check(client.get_cancelled_matched_bets())


def test_positions(client: MatchbookClient):
    """
    Positions can be read.
    """
    check(client.get_positions())


def test_offer_lifecycle(client: MatchbookClient, open_runner: Runner):
    """
    An offer can be submitted, read, edited and cancelled.
    """
    stake = 1.0
    placed = check(client.submit_offer(
        open_runner.id, "back", MAX_PRICE, stake, odds_type="DECIMAL")).offers[0]
    offer_id = placed.id
    assert offer_id is not None, placed.errors
    try:
        assert placed.status == "open"
        assert placed.runner_id == open_runner.id and placed.stake_matched == 0

        assert check(client.get_offer(offer_id)).id == offer_id
        listed = check(client.get_offers(runner_ids=[open_runner.id], statuses=["open"]))
        assert offer_id in [o.id for o in listed.offers]

        new_odds = subtract_ticks(MAX_PRICE, 1)
        edited = check(client.edit_offer(
            offer_id, new_odds=new_odds, new_stake=stake, current_odds=MAX_PRICE,
            current_stake=stake))
        assert edited.offer_edit and edited.offer_edit.status == "applied"
        assert edited.decimal_odds == new_odds

        edits = check(client.get_offer_edits(offer_id)).offer_edits
        assert edits and edits[0].offer_id == offer_id and edits[0].id is not None
        check(client.get_offer_edit(offer_id, edits[0].id))
    finally:
        cancelled = check(client.cancel_offer(offer_id))
    assert cancelled.status == "cancelled"


def test_cancel_offers_by_runner(client: MatchbookClient, http: FakeMatchbook, open_runner: Runner):
    """
    Cancelling by runner sends the runner and cancels only its offers.
    """
    result = check(client.cancel_offers(runner_ids=[open_runner.id]))
    assert http.sent[-1]["params"]["runner-ids"] == str(open_runner.id)
    assert result.offers and {o.runner_id for o in result.offers} == {open_runner.id}
    assert {o.status for o in result.offers} == {"cancelled"}
