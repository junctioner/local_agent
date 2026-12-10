"""System clock adapter."""
from datetime import datetime, timezone
import time

from host.clea_host.domain.identifiers import HostSessionId
from host.clea_host.domain.value_objects import UInt63, UtcTimestamp


class SystemClock:
    def __init__(self, host_session_id: HostSessionId):
        if not isinstance(host_session_id, HostSessionId):
            raise TypeError("host_session_id must be HostSessionId")
        self._host_session_id = host_session_id

    def utc_now(self) -> UtcTimestamp:
        now = datetime.now(timezone.utc)
        return UtcTimestamp(now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z")

    def monotonic_ns(self) -> UInt63:
        return UInt63(time.monotonic_ns())

    def host_session_id(self) -> HostSessionId:
        return self._host_session_id
