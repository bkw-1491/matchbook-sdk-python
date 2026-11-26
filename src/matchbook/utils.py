import inspect
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import datetime, timezone
from functools import cache
from typing import Any, TypeVar, cast

import msgspec

from matchbook.exceptions import MatchbookDecodeError, MatchbookInvalidRequestError

T = TypeVar("T")
Item = TypeVar("Item")


def format_datetime(value: datetime) -> str:
    """
    Format a datetime for a query filter.

    :param value: Aware datetime, or naive meaning UTC.
    :returns: UTC with milliseconds, e.g. ``"2017-01-01T12:00:00.000Z"``.
    """
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc)
    return value.strftime("%Y-%m-%dT%H:%M:%S.") + f"{value.microsecond // 1000:03d}Z"


def to_epoch(value: datetime) -> int:
    """
    Convert a datetime to whole Unix seconds, for filters that take epochs.

    :param value: Aware datetime, or naive meaning UTC.
    :returns: Seconds since 1970-01-01 UTC.
    """
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return int(value.timestamp())


@cache
def decoder(tp: Any) -> msgspec.json.Decoder[Any]:
    """
    A JSON decoder for ``tp``, built once per type.
    """
    # Not strict: ids the API sends as numeric strings become ints where the model
    # says so.
    return msgspec.json.Decoder(tp, strict=False)


def decode(tp: Any, value: Any) -> Any:
    """
    Convert a JSON body, or decoded JSON, into ``tp``.

    Models ignore keys they don't declare. Ids the API sends as numeric strings
    become ``int`` where the model declares one, and a field sent as ``null``
    keeps its default.

    :param tp: A model, ``list[...]``, ``dict[str, ...]``, ``X | None``, ``datetime``,
        ``Literal`` alias or scalar.
    :param value: A JSON body as ``bytes``, or decoded JSON.
    :returns: The converted value; ``None`` stays ``None``.
    :raises MatchbookDecodeError: If ``value`` doesn't have the shape of ``tp``.
    """
    if value is None:
        return None
    try:
        try:
            if isinstance(value, bytes):
                return decoder(tp).decode(value)
            return msgspec.convert(value, tp, strict=False)
        # A field the API sent as null keeps its default, which msgspec only does
        # for an absent key. Tried last, as it is rare.
        except msgspec.ValidationError:
            data = msgspec.json.decode(value) if isinstance(value, bytes) else value
            return msgspec.convert(drop_nulls(data), tp, strict=False)
    except msgspec.MsgspecError as exc:
        raise MatchbookDecodeError(f"cannot decode {value!r:.100} as {tp}: {exc}") from exc


def drop_nulls(value: Any) -> Any:
    """
    Remove every null object member from decoded JSON.
    """
    if isinstance(value, dict):
        return {k: drop_nulls(v) for k, v in cast(dict[str, Any], value).items()
                if v is not None}
    if isinstance(value, list):
        return [drop_nulls(v) for v in cast(list[Any], value)]
    return value


def encode(value: Any) -> Any:
    """
    Convert a model, or a structure of models, to JSON-ready data.

    Fields left at their default are omitted, so optional request fields are only
    sent when set.

    :param value: Model, list, dict, datetime or scalar.
    :returns: The JSON-ready equivalent, with kebab-case keys.
    """
    return msgspec.to_builtins(value)


def format_query_params(params: Mapping[str, Any]) -> dict[str, Any]:
    """
    Encode query parameters the way the API expects.

    :param params: Raw parameters; ``None`` values are dropped, lists comma-joined,
        booleans lower-case and datetimes UTC ISO 8601.
    :returns: Parameters ready for ``requests``.
    """
    out: dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, str):
            out[key] = value
        elif isinstance(value, bool):
            out[key] = "true" if value else "false"
        elif isinstance(value, datetime):
            out[key] = format_datetime(value)
        elif isinstance(value, Sequence):
            out[key] = ",".join(str(v) for v in value)
        else:
            out[key] = str(value)
    return out


def paginate(method: Callable[..., T], *args: Any, **kwargs: Any) -> Iterator[T]:
    """
    Call a paged endpoint repeatedly, yielding each page's response.

    Matchbook pages by ``offset`` and ``per_page``; each response says how many
    rows exist in ``total``. Stop early with ``itertools.islice`` or ``break``.

    :param method: A client method, e.g. ``client.get_events``.
    :param args: Positional arguments for ``method``.
    :param kwargs: Keyword arguments for ``method``; ``offset`` sets where to start
        and ``per_page`` the page size (the endpoint's default if omitted).
    :returns: An iterator of page responses, in order.
    :raises MatchbookInvalidRequestError: If ``method`` is not paged (on first iteration).
    """
    if "offset" not in inspect.signature(method).parameters:
        raise MatchbookInvalidRequestError(f"{getattr(method, '__name__', method)} is not paged")
    offset = kwargs.pop("offset", None) or 0
    while True:
        response: Any = method(*args, offset=offset, **kwargs)
        yield response
        total, per_page = response.total, response.per_page
        if total is None or not per_page:
            return
        offset += per_page
        if offset >= total:
            return


def batch(
    method: Callable[[Sequence[Item]], T],
    items: Sequence[Item],
    size: int,
) -> Iterator[T]:
    """
    Send ``items`` through a list-taking endpoint ``size`` at a time, yielding each response.

    Nothing is sent until the iterator is consumed, one call per step, so you
    can see what each batch did before the next goes, and ``break`` to stop.
    If a call raises, the batches before it have already been sent::

        for result in batch(client.submit_offers, offers, 10):
            placed += [o for o in result.offers if o.status != "failed"]

    :param method: A client method taking a list, e.g. ``client.submit_offers``.
    :param items: Everything to send, in order.
    :param size: Items per call, at least 1.
    :returns: An iterator of responses, one per batch, in order.
    :raises MatchbookInvalidRequestError: If ``size`` is below 1 (on first iteration).
    """
    if size < 1:
        raise MatchbookInvalidRequestError(f"size must be at least 1, not {size}")
    for start in range(0, len(items), size):
        yield method(items[start:start + size])
