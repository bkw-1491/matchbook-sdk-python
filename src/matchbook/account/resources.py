from datetime import date, datetime
from typing import ClassVar

from matchbook.markets.resources import Sport
from matchbook.resources import BaseModel, Response


class Name(BaseModel, kw_only=True):
    """
    An account holder's name.
    """
    first: str | None = None
    last: str | None = None


class Country(BaseModel, kw_only=True):
    """
    A country, as used for account registration.
    """
    country_id: int
    name: str
    country_code: str | None = None


class Region(BaseModel, kw_only=True):
    """
    A region within a country, as used for account registration.
    """
    region_id: int
    name: str


class Address(BaseModel, kw_only=True):
    """
    An account holder's address.
    """
    address_id: int | None = None
    address_line_1: str | None = None
    address_line_2: str | None = None
    address_line_3: str | None = None
    city: str | None = None
    region_name: str | None = None
    post_code: str | None = None
    country: Country | None = None


class SessionAccount(BaseModel, kw_only=True):
    """
    The account summary returned on login.
    """
    id: int
    username: str
    name: Name | None = None
    email: str | None = None
    phone_number: str | None = None
    address: Address | None = None
    date_of_birth: datetime | None = None
    currency: str | None = None
    balance: float | None = None
    exposure: float | None = None
    commission_credit: float | None = None
    free_funds: float | None = None
    language: str | None = None
    odds_type: str | None = None
    exchange_type: str | None = None
    bet_confirmation: bool | None = None
    display_p_and_l: bool | None = None
    odds_rounding: bool | None = None
    bet_slip_pinned: bool | None = None


class Session(Response, kw_only=True):
    """
    A Matchbook session; ``session_token`` authenticates later calls.

    Login fills in ``account`` and the MFA fields; ``get_session`` and ``logout``
    return only the token and user.
    """
    session_token: str
    user_id: int
    username: str | None = None
    role: str | None = None
    account: SessionAccount | None = None
    mfa_enabled: bool | None = None
    mfa_enabled_time: datetime | None = None
    mfa_disabled_time: datetime | None = None
    last_login: datetime | None = None


class Account(Response, kw_only=True):
    """
    The logged-in account's details, preferences and funds.
    """
    id: int
    user_id: int | None = None
    username: str
    given_names: str | None = None
    family_names: str | None = None
    email: str | None = None
    date_of_birth: date | None = None
    exclude_casino: bool | None = None
    status: str | None = None
    commission_type: str | None = None
    currency: str | None = None
    country: str | None = None
    balance: float | None = None
    exposure: float | None = None
    commission_reserve: float | None = None
    free_funds: float | None = None
    language: str | None = None
    exchange_type: str | None = None
    odds_type: str | None = None
    show_bet_confirmation: bool | None = None
    show_position: bool | None = None
    show_odds_rounding_message: bool | None = None
    bet_slip_pinned: bool | None = None
    roles: list[str] = []


class Balance(Response, kw_only=True):
    """
    The logged-in account's funds.

    :param exposure: Funds at risk on open offers and bets.
    :param free_funds: Funds available to bet with.
    """
    id: int
    balance: float
    exposure: float
    commission_reserve: float
    free_funds: float
    bonus_free_funds: float | None = None


class AccountSportsResponse(Response, kw_only=True):
    """
    The sports the account has placed offers on; Matchbook sends them as a bare array.
    """
    ARRAY_FIELD: ClassVar[str | None] = "sports"

    sports: list[Sport] = []


class CountriesResponse(Response, kw_only=True):
    """
    Every country.
    """
    countries: list[Country] = []
    total: int | None = None


class RegionsResponse(Response, kw_only=True):
    """
    A country's regions.
    """
    regions: list[Region] = []
    total: int | None = None
