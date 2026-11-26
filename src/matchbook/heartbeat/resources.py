from datetime import datetime

from matchbook.resources import Response


class Heartbeat(Response, kw_only=True):
    """
    The account's dead-man's switch.

    :param action_performed: ``"HEARTBEAT_ACTIVATED"``, ``"HEARTBEAT_TERMINATED"``, or
        ``"NONE"`` when nothing changed, e.g. on a read.
    :param actual_timeout: Seconds the server applied, which may differ from the
        one asked for; pace later heartbeats by it.
    :param timeout_time: When open offers are cancelled unless another heartbeat arrives.
    """
    action_performed: str
    actual_timeout: int | None = None
    timeout_time: datetime | None = None
