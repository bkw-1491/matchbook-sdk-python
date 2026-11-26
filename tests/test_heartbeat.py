from conftest import check

from matchbook import MatchbookClient


def test_heartbeat_lifecycle(client: MatchbookClient):
    """
    The heartbeat can be armed, read, refreshed and disarmed.
    """
    try:
        armed = check(client.send_heartbeat(60))
        assert armed.actual_timeout == 60 and armed.timeout_time
        assert check(client.get_heartbeat()).timeout_time == armed.timeout_time
    finally:
        removed = check(client.delete_heartbeat())

    assert removed.action_performed == "HEARTBEAT_TERMINATED"
