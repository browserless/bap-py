"""Public entry point for creating BAP-backed browser sessions."""

from __future__ import annotations

from .browser import Browser
from .transport import DEFAULT_MAX_MESSAGE_SIZE, TransportFactory


class Browserless:
    """Factory namespace matching the Browserless SDKs."""

    def __new__(cls) -> Browserless:
        raise TypeError("Browserless is a factory and cannot be instantiated")

    @staticmethod
    def connect(
        *,
        browser_ws_endpoint: str | None = None,
        token: str | None = None,
        timeout: float = 30_000,
        transport: TransportFactory | None = None,
        connect_timeout: float | None = None,
        max_message_size: int | None = DEFAULT_MAX_MESSAGE_SIZE,
    ) -> Browser:
        """Create a browser configured for a BAP-compatible WebSocket endpoint.

        ``connect_timeout`` bounds opening the connection in ms; defaults to
        ``timeout``; 0 disables it.
        ``timeout`` is the client-side reply deadline in ms. It doesn't change
        BrowserQL's 30000 ms operation default. Use ``page.preferences(timeout=...)``
        for the session or a per-call ``timeout`` to change the server deadline.
        Exception: BrowserQL has no default limit for ``solve()``, so without a
        per-call ``timeout`` the SDK sends its reply deadline as the solve's limit.
        ``max_message_size`` limits incoming messages in bytes on the default
        transport; defaults to 256 MiB. ``None`` disables the limit.
        """

        return Browser(
            browser_ws_endpoint=browser_ws_endpoint,
            token=token,
            timeout=timeout,
            transport=transport,
            connect_timeout=connect_timeout,
            max_message_size=max_message_size,
        )
