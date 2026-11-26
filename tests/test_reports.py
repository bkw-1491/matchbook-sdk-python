from conftest import NOW, WEEK_AGO, FakeMatchbook, check

from matchbook import MatchbookClient
from matchbook.utils import format_datetime


def test_transactions(client: MatchbookClient, http: FakeMatchbook):
    """
    Wallet transactions can be read for a window, sent as UTC timestamps.
    """
    assert check(client.get_transactions(after=WEEK_AGO, before=NOW, per_page=10)).transactions
    params = http.sent[-1]["params"]
    assert (params["after"], params["before"]) == (
        format_datetime(WEEK_AGO), format_datetime(NOW))


def test_current_offers_and_bets(client: MatchbookClient):
    """
    The current offers and bets reports can be read.
    """
    check(client.get_current_offers())
    check(client.get_current_bets())


def test_settled_bets(client: MatchbookClient, http: FakeMatchbook):
    """
    Settled bets can be read for a window.
    """
    assert check(client.get_settled_bets(after=WEEK_AGO, before=NOW)).markets
    assert set(http.sent[-1]["params"]) >= {"after", "before"}
