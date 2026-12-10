"""Clock port; wall and monotonic time are deliberately separate."""
from typing import Protocol

from host.clea_host.domain.identifiers import HostSessionId
from host.clea_host.domain.value_objects import UInt63, UtcTimestamp


class Clock(Protocol):
    def utc_now(self) -> UtcTimestamp: ...
    def monotonic_ns(self) -> UInt63: ...
    def host_session_id(self) -> HostSessionId: ...
