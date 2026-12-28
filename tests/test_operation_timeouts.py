from collections.abc import Callable, Mapping
from typing import Any, cast

import pytest

from browserless_bap.page import Page
from browserless_bap.transport import MessageListener, Transport


class RecordingTransport:
    closed = False

    def __init__(self, default_timeout: float = 30_000) -> None:
        self.calls: list[tuple[str, Mapping[str, Any] | None, float | None]] = []
        self.default_timeout = default_timeout
        self.preferences_responses: list[object] = []

    def on_message(self, _listener: MessageListener) -> Callable[[], None]:
        return lambda: None

    def operation_timeout(self, timeout: float | None, cushion: float = 0) -> float:
        resolved = self.default_timeout if timeout is None else timeout
        return resolved + cushion if resolved > 0 else resolved

    async def send(
        self,
        query: str,
        variables: Mapping[str, Any] | None = None,
        _timeout: float | None = None,
    ) -> dict[str, Any]:
        self.calls.append((query, variables, _timeout))
        if "preferences" in query:
            response = self.preferences_responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return {"preferences": {"timeout": response}}
        if "title" in query:
            return {"title": {"title": "t"}}
        return {}

    async def close(self) -> None:
        self.closed = True


@pytest.mark.parametrize(
    ("method", "args", "kwargs", "expected"),
    [
        ("goto", ("https://example.com",), {"timeout": 1500}, 6500),
        ("goto", ("https://example.com",), {}, 35000),
        ("wait_for_selector", ("#missing",), {"timeout": 0}, 0),
        ("content", (), {}, 35000),
        ("select_option", ("select", "value"), {}, 35000),
        ("evaluate", ("1 + 1",), {"timeout": 1500}, 6500),
        ("wait_for_request", (), {"timeout": 1500}, 6500),
        ("wait_for_function", ("() => true",), {"timeout": 500}, 5500),
        ("wait_for_event", ("load",), {"timeout": 500}, 5500),
        ("wait_for_timeout", (1000,), {}, 6000),
        ("wait_for_response", (), {"timeout": 1500}, 1500),
        ("send", ("query { title { title } }",), {"timeout": 1500}, 1500),
    ],
)
async def test_operation_deadline_cushions_only_remote_timeouts(
    method: str,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    expected: float,
) -> None:
    transport = RecordingTransport()
    page = Page(cast(Transport, transport))

    await getattr(page, method)(*args, **kwargs)

    assert len(transport.calls) == 1
    _, variables, deadline = transport.calls[0]
    assert deadline == expected
    if "timeout" in kwargs and method not in {"send", "wait_for_response"}:
        assert variables is not None
        assert variables["timeout"] == kwargs["timeout"]
    await page.close()


@pytest.mark.parametrize(
    ("connect", "responses", "override", "expected"),
    [
        (30_000, [], None, 35_000),
        (30_000, [45_000], None, 50_000),
        (30_000, [2_147_483_648.0], None, 2_147_488_648.0),
        (60_000, [5000], None, 65_000),
        (30_000, [45_000], 3000, 8000),
        (0, [45_000], None, 0),
        (30_000, [45_000, 40_000], None, 45_000),
        *[
            (30_000, [45_000, invalid], None, 50_000)
            for invalid in (None, 0, -1, float("inf"), "45000", True, ValueError())
        ],
    ],
)
async def test_session_default_extends_operation_deadline(
    connect: float, responses: list[object], override: int | None, expected: float
) -> None:
    transport = RecordingTransport(connect)
    transport.preferences_responses = responses.copy()
    page = Page(cast(Transport, transport))
    for value in responses:
        if isinstance(value, Exception):
            with pytest.raises(type(value)):
                await page.preferences(timeout=45_000)
        else:
            await page.preferences(timeout=45_000)
        assert transport.calls[-1][2] == 50_000

    if override is None:
        await page.wait_for_selector("#missing")
    else:
        await page.wait_for_selector("#missing", timeout=override)
    _, variables, deadline = transport.calls[-1]
    assert deadline == expected
    assert variables is not None
    assert variables.get("timeout") == override
    assert sum("preferences" in query for query, _, _ in transport.calls) == len(
        responses
    )
    await page.close()


async def test_session_default_extends_content_but_not_title() -> None:
    transport = RecordingTransport()
    transport.preferences_responses = [45_000]
    page = Page(cast(Transport, transport))
    await page.preferences(timeout=45_000)
    await page.content()
    assert transport.calls[-1][2] == 50_000
    await page.title()
    assert transport.calls[-1][2] is None
    await page.close()


@pytest.mark.parametrize(
    ("connect", "session", "kwargs", "sent", "deadline"),
    [
        (15_000, None, {}, 20_000, 25_000),
        (30_000, None, {}, 35_000, 40_000),
        (60_000, None, {}, 65_000, 70_000),
        (15_000, 45_000, {}, 50_000, 55_000),
        (15_000, 5000, {}, 20_000, 25_000),
        (15_000, None, {"timeout": 8000}, 8000, 13_000),
        (15_000, None, {"timeout": 0}, 0, 0),
        (0, None, {}, None, 0),
        (0, 45_000, {}, None, 0),
        # A larger limit would overflow the server's timer and fire at once.
        (3_000_000_000, None, {}, 2_147_483_647, 2_147_488_647),
    ],
)
async def test_solve_always_sends_the_server_a_limit(
    connect: float,
    session: int | None,
    kwargs: dict[str, Any],
    sent: float | None,
    deadline: float,
) -> None:
    transport = RecordingTransport(connect)
    page = Page(cast(Transport, transport))
    if session is not None:
        transport.preferences_responses = [session]
        await page.preferences(timeout=session)

    await page.solve(**kwargs)

    _, variables, applied = transport.calls[-1]
    assert (variables or {}).get("timeout") == sent
    assert applied == deadline
    await page.close()


async def test_only_solve_sends_the_client_deadline() -> None:
    transport = RecordingTransport(15_000)
    page = Page(cast(Transport, transport))

    await page.wait_for_selector("#missing")
    assert "timeout" not in (transport.calls[-1][1] or {})
    await page.solve_image_captcha(captcha_selector="#captcha", input_selector="#input")
    assert "timeout" not in (transport.calls[-1][1] or {})
    await page.close()
