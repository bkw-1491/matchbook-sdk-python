from datetime import datetime

from matchbook.resources import BaseModel, PagedResponse


class Transaction(BaseModel, kw_only=True):
    """
    A wallet transaction.

    :param balance: Balance after the transaction.
    :param transaction_type: e.g. ``"Payout"``, ``"Commission"``, ``"Transfer"``.
    :param product: e.g. ``"Exchange"``, ``"Account"``.
    """
    id: int
    time: datetime
    balance: float | None = None
    credit: float | None = None
    debit: float | None = None
    detail: str | None = None
    transaction_type: str | None = None
    product: str | None = None


class TransactionsResponse(PagedResponse, kw_only=True):
    """
    One page of wallet transactions.
    """
    currency: str | None = None
    net_deposit: float | None = None
    language: str | None = None
    transactions: list[Transaction] = []


class CurrentBet(BaseModel, kw_only=True):
    """
    A matched bet on a market not yet settled.
    """
    id: int
    odds: float
    stake: float
    in_play: bool | None = None
    matched_time: datetime | None = None
    adjusted: bool | None = None
    potential_profit: float | None = None
    liability: float | None = None


class CurrentOffer(BaseModel, kw_only=True):
    """
    An offer on a market not yet settled.
    """
    id: int
    odds: float
    stake: float
    in_play: bool | None = None
    submitted_time: datetime | None = None
    potential_profit: float | None = None
    liability: float | None = None


class CurrentSelection(BaseModel, kw_only=True):
    """
    Bets or offers on one runner and side, with their totals.

    :param bets: On ``get_current_bets``.
    :param offers: On ``get_current_offers``.
    """
    runner_id: int
    runner_name: str | None = None
    side: str | None = None
    odds: float | None = None
    stake: float | None = None
    liability: float | None = None
    potential_profit: float | None = None
    bets: list[CurrentBet] = []
    offers: list[CurrentOffer] = []


class CurrentMarket(BaseModel, kw_only=True):
    """
    An unsettled market's bets or offers, with totals.
    """
    id: int
    name: str | None = None
    event_id: int | None = None
    event_name: str | None = None
    sport_id: int | None = None
    start_time: datetime | None = None
    liability: float | None = None
    potential_profit: float | None = None
    selections: list[CurrentSelection] = []


class CurrentMarketsResponse(PagedResponse, kw_only=True):
    """
    One page of unsettled markets with their bets or offers, and grand totals.
    """
    language: str | None = None
    currency: str | None = None
    odds_type: str | None = None
    liability: float | None = None
    potential_profit: float | None = None
    markets: list[CurrentMarket] = []


class SettledBet(BaseModel, kw_only=True):
    """
    A settled bet.

    :param result: e.g. ``"WIN"``, ``"LOSE"``.
    :param originator: Whether this side's offer was in the market first.
    """
    id: int
    offer_id: int | None = None
    offer_reference_id: str | None = None
    odds: float | None = None
    decimal_odds: float | None = None
    stake: float | None = None
    adjusted: bool | None = None
    originator: bool | None = None
    in_play: bool | None = None
    use_bonus: bool | None = None
    submitted_time: datetime | None = None
    matched_time: datetime | None = None
    settled_time: datetime | None = None
    result: str | None = None
    profit_and_loss: float | None = None
    commission_type: str | None = None
    commission: float | None = None
    net_profit_and_loss: float | None = None


class SettledSelection(BaseModel, kw_only=True):
    """
    Settled bets on one runner and side, with totals.
    """
    runner_id: int
    runner_name: str | None = None
    side: str | None = None
    odds: float | None = None
    stake: float | None = None
    profit_and_loss: float | None = None
    commission: float | None = None
    net_profit_and_loss: float | None = None
    bets: list[SettledBet] = []


class SettledMarket(BaseModel, kw_only=True):
    """
    A settled market's bets, with totals.
    """
    id: int
    name: str | None = None
    event_id: int | None = None
    event_name: str | None = None
    sport_id: int | None = None
    product: str | None = None
    stake: float | None = None
    start_time: datetime | None = None
    settled_time: datetime | None = None
    profit_and_loss: float | None = None
    commission_type: str | None = None
    commission: float | None = None
    net_profit_and_loss: float | None = None
    selections: list[SettledSelection] = []


class SettledBetsResponse(PagedResponse, kw_only=True):
    """
    One page of settled markets with their bets, and grand totals.
    """
    language: str | None = None
    currency: str | None = None
    odds_type: str | None = None
    profit_and_loss: float | None = None
    commission: float | None = None
    net_profit_and_loss: float | None = None
    markets: list[SettledMarket] = []
