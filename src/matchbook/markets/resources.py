from datetime import datetime
from typing import ClassVar

from msgspec import field

from matchbook.resources import BaseModel, PagedResponse, Response


class Sport(BaseModel, kw_only=True):
    """
    A sport.
    """
    id: int
    name: str
    type: str | None = None
    slug: str | None = None
    url_name: str | None = None


class SportsResponse(PagedResponse, kw_only=True):
    """
    One page of sports.
    """
    sports: list[Sport] = []


class MetaTag(BaseModel, kw_only=True):
    """
    A navigation tag: a sport, country, competition, location or date.

    :param type: e.g. ``"SPORT"``, ``"COUNTRY"``, ``"COMPETITION"``, ``"DATE"``.
    :param url_name: Usable as an ``get_events(tag_url_names=...)`` filter.
    :param meta_tags: Child tags, in the navigation tree.
    """
    id: int
    name: str
    type: str | None = None
    url_name: str | None = None
    meta_tags: "list[MetaTag]" = []


class PopularSportsResponse(Response, kw_only=True):
    """
    The most popular sports in the caller's country.
    """
    sports: list[Sport] = []
    # Sent in snake_case, unlike the other keys
    country_id: str | None = field(default=None, name="country_id")
    last_updated: datetime | None = None
    meta_tags: list[MetaTag] = []


class NavigationTree(BaseModel, kw_only=True):
    """
    The root of one navigation tree; walk ``meta_tags`` down to events' tags.
    """
    id: int
    name: str
    tree_id: int | None = None
    url_name: str | None = None
    meta_tags: list[MetaTag] = []


class Navigation(Response, kw_only=True):
    """
    The navigation trees, which Matchbook sends as a bare array.
    """
    ARRAY_FIELD: ClassVar[str | None] = "trees"

    trees: list[NavigationTree] = []


class Price(BaseModel, kw_only=True):
    """
    One level of a runner's book.

    :param available_amount: Stake available at ``odds``.
    :param side: ``"back"`` (or ``"win"``) prices can be backed; ``"lay"`` (or ``"lose"``) laid.
    :param odds: In ``odds_type`` format.
    :param decimal_odds: ``odds`` in decimal.
    """
    available_amount: float
    odds: float
    side: str
    decimal_odds: float | None = None
    odds_type: str | None = None
    exchange_type: str | None = None
    currency: str | None = None


def side_of(prices: list[Price], sides: tuple[str, ...]) -> list[Price]:
    """
    The prices on the given sides, in the order the API gave them (best first).
    """
    return [p for p in prices if p.side in sides]


class Runner(Response, kw_only=True):
    """
    A selection in a market.

    :param prices: The book, if prices were requested; see ``available_to_back``.
    :param handicap: Line, on handicap and total markets.
    """
    id: int
    name: str
    event_id: int | None = None
    market_id: int | None = None
    status: str | None = None
    withdrawn: bool | None = None
    volume: float | None = None
    handicap: float | None = None
    event_participant_id: int | None = None
    prices: list[Price] = []
    last_price_update_time: datetime | None = None

    def available_to_back(self) -> list[Price]:
        """
        Prices you can back at, best (highest) first.

        :returns: The ``back`` and ``win`` side prices.
        """
        return side_of(self.prices, ("back", "win"))

    def available_to_lay(self) -> list[Price]:
        """
        Prices you can lay at, best (lowest) first.

        :returns: The ``lay`` and ``lose`` side prices.
        """
        return side_of(self.prices, ("lay", "lose"))


class RunnersResponse(PagedResponse, kw_only=True):
    """
    A market's runners.
    """
    runners: list[Runner] = []


class Market(Response, kw_only=True):
    """
    A market on an event.

    :param market_type: e.g. ``"one_x_two"``, ``"handicap"``, ``"total"``, ``"outright"``.
    :param type: ``"multirunner"`` or ``"binary"``.
    :param in_running_flag: Whether the market is in play now.
    :param allow_live_betting: Whether the market stays open in play.
    :param back_overround: Sum of implied probabilities of the best backs, in percent.
    :param lay_overround: Sum of implied probabilities of the best lays, in percent.
    """
    id: int
    name: str
    event_id: int | None = None
    status: str | None = None
    market_type: str | None = None
    product: str | None = None
    type: str | None = None
    start: datetime | None = None
    live: bool | None = None
    in_running_flag: bool | None = None
    allow_live_betting: bool | None = None
    short_listed: bool | None = None
    volume: float | None = None
    handicap: float | None = None
    number_of_winners: int | None = None
    back_overround: float | None = None
    lay_overround: float | None = None
    runners: list[Runner] = []

    def runner(self, runner_id: int) -> Runner | None:
        """
        Find a runner by id.

        :param runner_id: Runner id.
        :returns: The runner, or ``None`` if it isn't in this market.
        """
        return next((r for r in self.runners if r.id == runner_id), None)


class MarketsResponse(PagedResponse, kw_only=True):
    """
    One page of an event's markets.
    """
    markets: list[Market] = []


class EventParticipant(BaseModel, kw_only=True):
    """
    A team or competitor in an event.
    """
    id: int
    participant_name: str | None = None
    # The cloth number, which Matchbook sends as a string or a bare integer
    number: str | int | None = None
    event_id: int | None = None
    is_home_participant: bool | None = None


class Event(Response, kw_only=True):
    """
    A sporting event.

    :param category_id: Ids of the tags the event sits under (sport, country, ...).
    :param in_running_flag: Whether the event is in play now.
    :param markets: Its markets, on the event endpoints.
    :param market_ids: Its markets' ids, on ``get_popular_markets``.
    """
    id: int
    name: str
    sport_id: int | None = None
    start: datetime | None = None
    status: str | None = None
    in_running_flag: bool | None = None
    allow_live_betting: bool | None = None
    volume: float | None = None
    trendable: bool | None = None
    external_source_id: str | None = None
    category_id: list[int] = []
    markets: list[Market] = []
    market_ids: list[int] = []
    meta_tags: list[MetaTag] = []
    event_participants: list[EventParticipant] = []

    def market(self, market_id: int) -> Market | None:
        """
        Find a market by id.

        :param market_id: Market id.
        :returns: The market, or ``None`` if it isn't in ``markets``.
        """
        return next((m for m in self.markets if m.id == market_id), None)


class EventsResponse(PagedResponse, kw_only=True):
    """
    One page of events, ordered by start time.
    """
    events: list[Event] = []


class PopularMarketsResponse(Response, kw_only=True):
    """
    The most popular markets, with their events.

    By default ``events`` and ``markets`` are flat lists joined on ``Event.market_ids``;
    with ``old_format=True`` the markets are nested in ``Event.markets`` instead.
    """
    events: list[Event] = []
    markets: list[Market] = []


class PricesResponse(Response, kw_only=True):
    """
    A runner's book.
    """
    prices: list[Price] = []

    def available_to_back(self) -> list[Price]:
        """
        Prices you can back at, best (highest) first.

        :returns: The ``back`` and ``win`` side prices.
        """
        return side_of(self.prices, ("back", "win"))

    def available_to_lay(self) -> list[Price]:
        """
        Prices you can lay at, best (lowest) first.

        :returns: The ``lay`` and ``lose`` side prices.
        """
        return side_of(self.prices, ("lay", "lose"))
