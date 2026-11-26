from datetime import datetime
from typing import Any, ClassVar, Literal, cast

import msgspec

from matchbook.utils import decode, encode

OddsType = Literal["DECIMAL", "US", "HK", "MALAY", "INDO", "%"]
ExchangeType = Literal["back-lay", "binary"]
Side = Literal["back", "lay", "win", "lose"]
Currency = Literal["USD", "EUR", "GBP", "AUD", "CAD", "HKD"]
PriceMode = Literal["expanded", "aggregated"]
EventState = Literal["open", "suspended", "closed", "graded"]
MarketState = Literal["open", "suspended", "closed", "graded"]
RunnerState = Literal["open", "suspended", "closed", "graded"]
AggregationType = Literal["average", "summary"]
CancellationReason = Literal["user_request", "heartbeat_expiry"]
SportOrder = Literal["name asc", "name desc", "id asc", "id desc"]

OfferStatus = Literal[
    "open", "cancelled", "edited", "matched", "unmatched", "flushed", "failed", "delayed",
]

TransactionType = Literal["payout", "commission", "transfer", "cancel", "manual", "bonus"]


# The fields a top-level response is stamped with, which do not come from the API.
TIMINGS = ("raw_json", "sent_at", "received_at", "latency_ms")


class BaseModel(msgspec.Struct, rename="kebab", omit_defaults=True, kw_only=True):
    """
    Base class for every model: a ``msgspec.Struct`` whose fields map to
    kebab-case JSON keys.

    Undeclared keys are ignored when decoding; ``omit_defaults`` keeps unset
    request fields out of the JSON sent.
    """

    @classmethod
    def from_json(cls: Any, data: dict[str, Any] | bytes) -> Any:
        """
        Build the model from a JSON body or a decoded JSON object.

        :param data: Object as the API returns it; undeclared keys are ignored.
        :returns: The model.
        """
        return decode(cls, data)

    def to_json(self) -> dict[str, Any]:
        """
        Convert the model to a JSON-ready dict.

        :returns: The fields that are set, with kebab-case keys.
        """
        return encode(self)


class Response(BaseModel, kw_only=True):
    """
    Base class for a model an endpoint can return at the top level.

    Matchbook returns single documents (an offer, an event) bare rather than
    wrapped, so those models are responses too. Only the top level is stamped
    with its body and timings; nested, ``raw`` is empty and the timings ``None``.

    :ivar raw_json: The undecoded response body.
    :ivar sent_at: When the request was sent (UTC).
    :ivar received_at: When the response arrived (UTC).
    :ivar latency_ms: Milliseconds from sending to the response, timed on a
        monotonic clock, so not exactly ``received_at - sent_at``.
    """
    # The field a bare JSON array answer decodes into, for endpoints that send one.
    ARRAY_FIELD: ClassVar[str | None] = None

    raw_json: bytes = b""
    sent_at: datetime = cast(datetime, None)
    received_at: datetime = cast(datetime, None)
    latency_ms: float = cast(float, None)

    @property
    def raw(self) -> dict[str, Any]:
        """
        The decoded body, for fields the model does not declare; decoded on each
        access, so keep the result if reading it often.
        """
        return msgspec.json.decode(self.raw_json) if self.raw_json else {}

    def __eq__(self, other: object) -> bool:
        """
        Compare the models' fields, ignoring the body and timings.
        """
        return type(self) is type(other) and self._fields() == cast(Response, other)._fields()

    def __repr__(self) -> str:
        """
        Show the model's fields without the body and timings.
        """
        fields = ", ".join(f"{k}={v!r}" for k, v in self._fields().items())
        return f"{type(self).__name__}({fields})"

    def _fields(self) -> dict[str, Any]:
        """
        The fields that come from the API.
        """
        return {name: getattr(self, name) for name in self.__struct_fields__
                if name not in TIMINGS}


class PagedResponse(Response, kw_only=True):
    """
    Base class for an offset-paged response.

    :param offset: Position of this page's first row.
    :param per_page: Rows asked for per page.
    :param total: Rows across all pages.
    """
    offset: int | None = None
    per_page: int | None = None
    total: int | None = None


class FieldError(BaseModel, kw_only=True):
    """
    A validation error on one field, e.g. on a failed offer or offer edit.
    """
    messages: list[str] = []
    codes: list[str] = []
    field: str | None = None
