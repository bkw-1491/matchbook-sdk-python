import json
import types
import typing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import msgspec
import pytest
import requests

from matchbook import MatchbookClient
from matchbook.markets import Event, Market, Runner
from matchbook.resources import TIMINGS, BaseModel

M = typing.TypeVar("M", bound=BaseModel)
NOW = datetime.now(timezone.utc)
WEEK_AGO = NOW - timedelta(days=7)

# Example response bodies, keyed by ``"METHOD /path"``. Each entry is a response
# ``{"body": ..., "status": 200}``, or a list of them told apart by ``"params"``:
# the first whose params are all in the request's query answers it.
SAMPLES: dict[str, Any] = json.loads((Path(__file__).parent / "samples.json").read_text())

# Paths answered without a session token.
PUBLIC = {"POST /bpapi/rest/security/session", "GET /bpapi/rest/lookups/countries"}
UNAUTHORIZED = {"errors": [{"messages": ["You are not logged in."], "codes": ["UNAUTHORIZED"]}]}
NOT_FOUND = {"errors": [{"messages": ["Not found."], "codes": ["NOT_FOUND"]}]}


class FakeMatchbook(requests.Session):
    """
    Answers each request with its sample from ``samples.json`` and records what was sent.

    Requests other than ``PUBLIC`` ones without a ``session-token`` get a 401; a
    path with no sample gets a 404.
    """

    def __init__(self) -> None:
        super().__init__()
        self.sent: list[dict[str, Any]] = []

    def request(self, method, url, params=None, data=None, headers=None, **kwargs):  # type: ignore[override]
        params = dict(params or {})
        body = None if data is None else json.loads(data)
        self.sent.append({"method": method, "url": url, "params": params,
                          "json": body, "headers": headers or {}})
        route = f"{method} {urlsplit(url).path}"
        status, reply = self.answer(route, params, headers or {})
        response = requests.Response()
        response.status_code = status
        response._content = json.dumps(reply).encode()
        response.reason = requests.status_codes._codes[status][0].replace("_", " ").title()
        response.url = url
        return response

    def answer(
        self,
        route: str,
        params: dict[str, Any],
        headers: dict[str, str],
    ) -> tuple[int, Any]:
        if route not in PUBLIC and "session-token" not in headers:
            return 401, UNAUTHORIZED
        options = SAMPLES.get(route)
        if options is None:
            return 404, NOT_FOUND
        for option in options if isinstance(options, list) else [options]:
            wanted = option.get("params", {})
            if all(params.get(k) == v for k, v in wanted.items()):
                return option.get("status", 200), option["body"]
        return 404, NOT_FOUND


@pytest.fixture
def http() -> FakeMatchbook:
    """
    The fake API the ``client`` fixture sends to.
    """
    return FakeMatchbook()


@pytest.fixture
def client(http: FakeMatchbook) -> MatchbookClient:
    """
    A logged-in client talking to the fake API.
    """
    fake = MatchbookClient("user", "pass", session=http)
    fake.login()
    return fake


@pytest.fixture
def open_event(client: MatchbookClient) -> Event:
    """
    An open soccer event with priced markets.
    """
    page = client.get_events(sport_ids=[15], states=["open"], include_prices=True)
    return next(e for e in page.events
                if any(r.prices for m in e.markets for r in m.runners))


@pytest.fixture
def open_market(open_event: Event) -> Market:
    """
    An open market on ``open_event`` with runners.
    """
    return next(m for m in open_event.markets if m.status == "open" and m.runners)


@pytest.fixture
def open_runner(open_market: Market) -> Runner:
    """
    An open runner on ``open_market``.
    """
    return next(r for r in open_market.runners if r.status == "open")


def schema_errors(tp: typing.Any, value: typing.Any, path: str = "$") -> list[str]:
    """
    Ways a decoded JSON ``value`` doesn't match type ``tp``: keys the model doesn't
    declare, required fields missing or null, wrong types, unparseable timestamps
    and enum values outside the declared set.
    """
    args = [a for a in typing.get_args(tp) if a is not type(None)]
    origin = typing.get_origin(tp)
    optional = origin in (typing.Union, types.UnionType) and len(args) < len(typing.get_args(tp))
    if value is None:
        return [] if optional or tp is typing.Any else [f"{path}: null for non-optional {tp}"]
    if origin in (typing.Union, types.UnionType):
        return schema_errors(args[0], value, path) if len(args) == 1 else []
    if origin is typing.Literal:
        return [] if value in typing.get_args(tp) else [f"{path}: {value!r} not in {tp}"]
    if origin is list:
        if not isinstance(value, list):
            return [f"{path}: expected a list, got {type(value).__name__}"]
        return [p for i, v in enumerate(value) for p in schema_errors(args[0], v, f"{path}[{i}]")]
    if origin is dict:
        if not isinstance(value, dict):
            return [f"{path}: expected an object, got {type(value).__name__}"]
        return [p for k, v in value.items() for p in schema_errors(args[1], v, f"{path}.{k}")]
    if isinstance(tp, type) and issubclass(tp, msgspec.Struct):
        if not isinstance(value, dict):
            return [f"{path}: expected an object, got {type(value).__name__}"]
        # Keys must match exactly: one in another case would decode as unset.
        model_fields = {f.encode_name: f for f in msgspec.structs.fields(tp)
                        if f.name not in TIMINGS}
        found = [f"{path}.{k}: not declared by {tp.__name__}"
                 for k in value if k not in model_fields]
        for key, field in model_fields.items():
            if key not in value:
                if field.required:
                    found.append(f"{path}: {tp.__name__}.{field.name} missing")
                continue
            found += schema_errors(field.type, value[key], f"{path}.{key}")
        return found
    if tp is datetime:
        try:
            msgspec.convert(value, datetime)
        except msgspec.ValidationError:
            return [f"{path}: {value!r} is not a timestamp"]
        return []
    if tp is float:
        ok = isinstance(value, (int, float)) and not isinstance(value, bool)
        return [] if ok else [f"{path}: expected a number, got {value!r}"]
    if tp is int:
        ok = (isinstance(value, int) and not isinstance(value, bool)) or (
            isinstance(value, str) and value.lstrip("-").isdigit())
        return [] if ok else [f"{path}: expected int, got {value!r}"]
    if tp in (str, bool):
        return [] if isinstance(value, tp) else [f"{path}: expected {tp.__name__}, got {value!r}"]
    return []


def check(result: M) -> M:
    """
    Assert a response matches its model exactly, and return it.
    """
    raw = getattr(result, "raw", None)
    field = getattr(result, "ARRAY_FIELD", None)
    if field and isinstance(raw, list):
        raw = {field: raw}
    found = schema_errors(type(result), raw)
    assert not found, f"{type(result).__name__} doesn't match its sample:\n" + "\n".join(found[:20])
    return result
