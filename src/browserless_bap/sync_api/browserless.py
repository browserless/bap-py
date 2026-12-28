"""Synchronous package entry point."""

from __future__ import annotations

from browserless_bap.browserless import Browserless as AsyncBrowserless
from browserless_bap.transport import DEFAULT_MAX_MESSAGE_SIZE, TransportFactory

from ._bridge import get_loop_thread
from .browser import Browser


class Browserless:
    """Factory namespace for blocking browser sessions."""

    def __new__(cls) -> Browserless:
        raise TypeError("Browserless is a namespace; call Browserless.connect(...)")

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
        """Create a blocking browser for a BAP-compatible WebSocket endpoint.

        ``connect_timeout`` bounds opening the connection in ms; defaults to
        ``timeout``; 0 disables it.
        ``timeout`` is the client-side reply deadline in ms. It doesn't change
        BrowserQL's 30000 ms operation default. Use ``page.preferences(timeout=...)``
        for the session or a per-call ``timeout`` to change the server deadline.
        Exception: BrowserQL has no default limit for ``solve()``, so without a
        per-call ``timeout`` the SDK sends its reply deadline as the solve's limit.
        """

        bridge = get_loop_thread()
        impl = AsyncBrowserless.connect(
            browser_ws_endpoint=browser_ws_endpoint,
            token=token,
            timeout=timeout,
            transport=transport,
            connect_timeout=connect_timeout,
            max_message_size=max_message_size,
        )
        bridge.track_browser(impl)
        return Browser(impl, bridge)
