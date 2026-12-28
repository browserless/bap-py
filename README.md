# browserless-bap

The Python client for Browserless's Browser Automation Protocol (BAP).
`browserless-bap` provides Playwright-style async and sync APIs over Browserless's
GraphQL-over-WebSocket transport.

Part of **[Browserless](https://www.browserless.io/?utm_source=github&utm_medium=referral&utm_campaign=bap-py&utm_content=top-banner)**: real browsers for AI agents and automation, in our cloud or yours.

**[Get a free API key](https://www.browserless.io/signup/email?plan=free&utm_source=github&utm_medium=referral&utm_campaign=bap-py&utm_content=cta-api-key)** · **[Docs](https://docs.browserless.io/bap/python?utm_source=github&utm_medium=referral&utm_campaign=bap-py&utm_content=cta-docs)** · **[PyPI](https://pypi.org/project/browserless-bap/)**

## Why BAP

- **One message per call.** Each method sends a single frame over a WebSocket, where a CDP session can send thousands of small messages for one interaction.
- **Managed by Browserless.** Stealth, residential proxies, CAPTCHA solving and live debugging URLs, without writing BrowserQL by hand.
- **Familiar and typed.** Async and sync APIs with Playwright-style names, and options generated from the schema.

Also in TypeScript: [`@browserless.io/bap-ts`](https://www.npmjs.com/package/@browserless.io/bap-ts) ([reference](https://docs.browserless.io/bap/typescript/reference?utm_source=github&utm_medium=referral&utm_campaign=bap-py&utm_content=typescript)).

## Requirements

- Python 3.11 or newer
- A Browserless API token for live use

## Install

```bash
pip install browserless-bap
```

## Quick start

```python
import asyncio

import browserless_bap as bap


async def run() -> None:
    async with bap.Browserless.connect(
        browser_ws_endpoint="wss://production-sfo.browserless.io/chromium/bql",
        token="your-api-token",
    ) as browser:
        async with browser.page() as page:
            await page.goto("https://example.com")
            print(await page.title())


asyncio.run(run())
```

The same script with the sync API, from `browserless_bap.sync_api`:

```python
import browserless_bap.sync_api as bap

with bap.Browserless.connect(
    browser_ws_endpoint="wss://production-sfo.browserless.io/chromium/bql",
    token="your-api-token",
) as browser:
    with browser.page() as page:
        page.goto("https://example.com")
        print(page.title())
```

> [!TIP]
> Jupyter notebooks already run an asyncio event loop, so use the async API
> there and replace `asyncio.run(run())` with `await run()`. The sync API
> raises `RuntimeError` inside a running event loop.

Both async and sync `Browserless.connect()` accept `max_message_size`, a byte
limit for incoming WebSocket messages. The default is 256 MiB. The WebSocket
library checks both decoded message size and frame payloads before decompression,
so a compressed fragment can be rejected even if the decoded message would fit.
When the limit is hit, the connection closes and pending operations raise
`BAPConnectionError`. To accept larger results, pass a higher limit (for
example, `max_message_size=512 * 1024**2`) or explicitly pass `None` to disable
the limit. Custom transports manage their own limits.

## Coming from Playwright?

Most method names match Playwright for Python. The main differences:

| Playwright | BAP |
| --- | --- |
| `evaluate(expression, arg)` | `evaluate(expression)` takes only an expression string and returns `str \| None`. |
| `eval_on_selector(selector, expression)` | Returns the matched element's text. No expression. |
| `press_sequentially()` | `type()`, which clicks the element before typing rather than only focusing it. Its `delay` is a `[min, max]` range in milliseconds, picked at random per key (default `[50, 200]`), not a single number. |
| `fill()` | No direct equivalent. `type()` adds to any existing text rather than replacing it. |
| `page.route()` | `fulfill()` returns a fixed response and `reject()` blocks matching requests; `request()` and `response()` read them. All match by URL, method or type, and none takes a handler function. |
| `new_context()` | `browser.new_page()` opens a page directly. |
| `page.keyboard`, `page.mouse`, frames | Not available. `reconnect()` returns a CDP endpoint for the same browser if you need them. |

See the [migration guide](https://docs.browserless.io/bap/migrate?utm_source=github&utm_medium=referral&utm_campaign=bap-py&utm_content=migrate) for the full list.

## Click-triggered navigation

<details>
<summary>Wait for the page a click opens</summary>

For a click that loads a new document, pass `wait_until` to the click itself:

```python
# Async API, using an existing page
result = await page.click("a", wait_until="networkIdle", timeout=30_000)
navigation = result.get("navigation")
if navigation is not None:
    print(navigation["status"], navigation["url"])
```

```python
# Sync API, using an existing sync page
result = page.click("a", wait_until="networkIdle", timeout=30_000)
navigation = result.get("navigation")
if navigation is not None:
    print(navigation["status"], navigation["url"])
```

`wait_until` accepts `"load"`, `"domContentLoaded"`, or `"networkIdle"` and has no
default. The server starts waiting before pressing and shares one `timeout`
budget across finding the element and waiting for navigation. If the click does
not navigate, it fails with a timeout error. Do not pair a click with a separate
`wait_for_navigation()` call: a fast navigation can be missed between operations.

Omit `wait_until` for an ordinary click. The SDK then sends the same query as
before, without selecting `navigation`, and remains compatible with older servers.
Paired navigation requires a server supporting `click(waitUntil:)`; the optional
`navigation` response may be `None`. Same-document navigation (`pushState` or hash
changes) is not detected. For those interactions, click without `wait_until` and
wait for a destination element instead.

</details>

## Logging

<details>
<summary>Turn on SDK and WebSocket frame logs</summary>

The SDK uses Python's `logging` module with the `browserless_bap` logger.
WebSocket frame logs use its child logger, `browserless_bap.websockets`;
setting the parent to `DEBUG` enables both SDK diagnostics and frame logs.

```python
import logging

logging.basicConfig(level=logging.INFO)
logging.getLogger("browserless_bap").setLevel(logging.DEBUG)
```

The `browserless_bap.websockets` logger redacts tokens and `Authorization` header
values. Frame logs can still contain page content and other application data;
review them before sharing.

</details>

## Timeouts

<details>
<summary>Default timeouts and connection deadlines</summary>

Timeout values are in milliseconds. The connect `timeout` sets the SDK's reply
deadline (default `30000`). It doesn't change BrowserQL's `30000` ms operation
default. Use `page.preferences(timeout=...)` for the session or pass an
operation's own `timeout` to change the server deadline. For timeout-bearing
operations, the SDK uses the per-call value if given. Otherwise, an enabled
client deadline uses the higher of the connect and session values. The SDK adds
`5000` ms of headroom once to a positive deadline for the server's response.

`solve()` is the exception, because BrowserQL has no default limit for it. Without
a per-call `timeout`, the SDK sends the client deadline above as the limit for
that solve (`35000` ms by default) and waits another `5000` ms for the answer, so
the server ends a slow solve before the client gives up. With the client deadline
disabled, it sends no limit.

`connect_timeout` defaults to `timeout` and bounds the entire WebSocket dial,
including connection setup and handshake. A value of `0` or less disables that
connection deadline. Connection timeouts raise the SDK's `browserless_bap.BAPTimeoutError`
with `operation == "connect"`.

A connect deadline expiring is terminal for that page's connection. To retry,
create a new page rather than reusing the timed-out page. These rules apply to
both the async and sync APIs. Live URL completion waits have their own timeout
behavior, described below.

</details>

## API methods

<details>
<summary>Every page method, its BrowserQL mutation and return type</summary>

This table is generated from the vendored GraphQL schema. Do not edit the
contents between the markers by hand.

<!-- AUTOGEN:method-table START -->

| Method | Source mutation | Returns | Playwright-named |
| ------ | --------------- | ------- | ---------------- |
| `add_cookies` | `cookies` | `CookieResponse` | ✅ |
| `add_script_tag` | `addScriptTag` | `AddScriptTagResponse` | ✅ |
| `add_style_tag` | `addStyleTag` | `AddStyleTagResponse` | ✅ |
| `authenticate` | `authenticate` | `HTTPResponse \| None` | — |
| `check` | `checkbox` | `ClickResponse` | — |
| `click` | `click` | `ClickResponse` | ✅ |
| `close` | `—` | `None` | ✅ |
| `close_live_url` | `closeLiveURL` | `CloseLiveURLResponse` | — |
| `content` | `html` | `str` | ✅ |
| `cookies` | `cookies` | `list[StandardCookie]` | ✅ |
| `emulate_media` | `emulateMediaType` | `EmulateMediaTypeResponse` | ✅ |
| `eval_on_selector` | `text` | `str` | — |
| `eval_on_selector_all` | `mapSelector` | `list[MapSelectorResponse]` | — |
| `evaluate` | `evaluate` | `str \| None` | ✅ |
| `fulfill` | `fulfill` | `FulfillResponse` | — |
| `go_back` | `back` | `HTTPResponse \| None` | ✅ |
| `go_forward` | `forward` | `HTTPResponse \| None` | ✅ |
| `goto` | `goto` | `HTTPResponse \| None` | ✅ |
| `hover` | `hover` | `HoverResponse` | ✅ |
| `html` | `html` | `HTMLResponse` | — |
| `live_url` | `liveURL` | `LiveURLResponse` | — |
| `load_secret` | `loadSecret` | `LoadSecretResponse` | — |
| `map_selector` | `mapSelector` | `list[MapSelectorResponse]` | — |
| `markdown` | `markdown` | `MarkdownResponse` | — |
| `pdf` | `pdf` | `bytes` | ✅ |
| `preferences` | `preferences` | `DefaultResponse` | — |
| `proxy` | `proxy` | `ProxyResponse` | — |
| `query_selector` | `querySelector` | `ElementHandle \| None` | ✅ |
| `query_selector_all` | `querySelectorAll` | `list[ElementHandle]` | ✅ |
| `reconnect` | `reconnect` | `ReconnectionResponse` | — |
| `reject` | `reject` | `RejectResponse` | — |
| `reload` | `reload` | `HTTPResponse \| None` | ✅ |
| `request` | `request` | `list[RequestResponse]` | — |
| `response` | `response` | `list[ResponseResponse]` | — |
| `screenshot` | `screenshot` | `bytes` | ✅ |
| `scroll` | `scroll` | `ScrollResponse` | — |
| `select_option` | `select` | `SelectResponse` | ✅ |
| `send` | `—` | `T` | — |
| `set_content` | `content` | `HTTPResponse \| None` | ✅ |
| `set_extra_http_headers` | `setExtraHTTPHeaders` | `HTTPHeadersResponse` | ✅ |
| `set_java_script_enabled` | `javaScriptEnabled` | `JavaScriptResponse` | — |
| `set_user_agent` | `userAgent` | `UserAgentResponse` | ✅ |
| `set_viewport_size` | `viewport` | `ViewportResponse` | ✅ |
| `solve` | `solve` | `CaptchaResponse` | — |
| `solve_image_captcha` | `solveImageCaptcha` | `CaptchaResponse` | — |
| `stop_session_recording` | `stopSessionRecording` | `StopSessionRecordingResponse` | — |
| `switch_to_window` | `switchToWindow` | `SwitchWindowResponse` | — |
| `text` | `text` | `TextResponse` | — |
| `title` | `title` | `str` | ✅ |
| `type` | `type` | `TypeResponse` | ✅ |
| `uncheck` | `checkbox` | `ClickResponse` | — |
| `url` | `url` | `str` | ✅ |
| `wait_for_event` | `waitForEvent` | `WaitForEvent` | — |
| `wait_for_function` | `waitForFunction` | `WaitForFunction` | ✅ |
| `wait_for_live_complete` | `liveComplete` | `LiveURLCompleteEvent` | — |
| `wait_for_navigation` | `waitForNavigation` | `HTTPResponse` | ✅ |
| `wait_for_network_idle` | `waitForNetworkIdle` | `WaitForTimeoutResponse` | — |
| `wait_for_request` | `waitForRequest` | `WaitForRequestResponse` | ✅ |
| `wait_for_response` | `waitForResponse` | `WaitForResponseResponse` | ✅ |
| `wait_for_selector` | `waitForSelector` | `WaitForSelectorResponse` | ✅ |
| `wait_for_timeout` | `waitForTimeout` | `None` | ✅ |
| `watch_event` | `watchEvent` | `WaitForEvent` | — |

<!-- AUTOGEN:method-table END -->

</details>

## Response keys and optional fields

<details>
<summary>Field names, optional fields and SDK exceptions</summary>

Options and keyword arguments use `snake_case`; returned dictionaries keep the
server's field names (`liveURLId`, `httpOnly`, `childElementCount`), as Playwright
for Python does for cookies.

`query_selector()` and `query_selector_all()` fetch element HTML only with
`html=True`. Reading a handle's `inner_html` or `outer_html` without requesting it
raises `BAPValueError` with a hint. This also applies to element-scoped queries.
`response()` omits bodies by default; pass `body=True` to fetch them, or
`body_encoding=True` to fetch both the body and its `base64Encoded` flag.

`eval_on_selector()` returns the first matching element's text, and
`eval_on_selector_all()` returns element details. Unlike Playwright's methods,
neither accepts a page function.

SDK exceptions are `BAPTimeoutError`, `BAPConnectionError` and `BAPValueError`.
They still subclass Python's matching built-in exceptions; the builtin-named SDK
exports have been removed.

</details>

## Wait for a Live URL handoff

<details>
<summary>Hand a page to a person and wait for them to finish</summary>

```python
link = await page.live_url(instructions="Sign in, then click Done.", timeout=120_000)
print(link["liveURL"])
completion = await page.wait_for_live_complete(timeout=120_000)
if completion["reason"] != "userDone":
    raise RuntimeError(f"Handoff ended: {completion['reason']}")
# To cancel a link instead: await page.close_live_url(link["liveURLId"])
```

The sync facade uses the same calls without `await`.

For a richer human handoff, pass an instructions card:

```python
link = await page.live_url(
    instructions={
        "layout": "panel",
        "format": "markdown",
        "title": "Complete sign in",
        "summary": "**Sign in** to continue.",
        "steps": ["Open your inbox", "Enter the code"],
        "currentStep": 2,
    },
    done_label="Continue",
    fail_label="Need help",
    requester_name="Support",
)
```

With string instructions, use the top-level `instructions_title`, `steps`,
`current_step` and `instructions_format`. With a card, put `title`, `steps`,
`currentStep` and `format` inside it. Button labels and `requester_name` always
stay top-level. The server validates card limits. For an explicitly annotated
card, import `LiveURLInstructions` from `browserless_bap.types`.

The SDK subscribes before minting and retains completion until the next mint,
so a quick completion is not lost between `live_url()` and `wait_for_live_complete()`.
Wait timeouts are in milliseconds and raise `BAPTimeoutError`. By default
there is no client wait deadline; pass a positive timeout to bound the wait.
`timeout=0` also disables the wait deadline. Timing out or cancelling a wait does
not close the live URL.

Completion reasons are `userDone`, `userFailed`, `timeout`, `closed`, and
`viewerDisconnected`. Only `userDone` explicitly means the person finished.
Use `close_live_url(id)` to end a link programmatically;
the response contains `liveURLId`. Await each mint before starting another one.
A re-mint starts a new wait even when the server reuses its ID; existing waits
remain associated with the preceding handoff. Closing the page or losing the
connection rejects pending waits. The completion subscription closes when no pending handoffs or public listeners
remain; cached results remain available. Public listeners use `on`/`off`.
For reused IDs, the server emits the preceding handoff’s completion before the
replacement’s completion on the same ordered subscription stream.

Live URL handoffs need a Browserless server that supports
`wait_for_live_complete()` (the `liveComplete` event), `close_live_url()` and
instruction cards. When a live URL call passes `instructions`, this client sends
them in the newer format, which older servers reject even for a plain string.
Older clients send a format that newer servers reject. Upgrading is
therefore a coordinated client/server cutover, not a rolling server-first
upgrade.

For self-hosted upgrades, pause new handoffs and drain active ones, upgrade the
server and all clients together, then verify mint, completion, and close before
resuming handoffs. Handoffs remain unavailable during this cutover. To roll back,
pause and drain again and restore both the previous server and previous clients;
rolling back only one side leaves an incompatible pair. No mixed-version
compatibility path is provided by this SDK.

</details>

## Sync API events

<details>
<summary>How sync callbacks are run and buffered</summary>

Callbacks run on a background thread per page, in event order for that page.
A slow callback delays only its own page. Each page buffers up to 1,024 pending
callbacks; beyond that it drops the newest callback with a logged warning.
A `once` listener stays registered until one event is actually queued.
`browser.get_pages()` returns the same page objects, so `off()` works through any
reference to that page.
Register listeners before closing the page or browser; registering on a closed
object does not restart callback delivery.

</details>

## Development

See [CONTRIBUTING.md](./CONTRIBUTING.md) for setup, testing, and contribution
instructions.

### Schema and generated code

`src/browserless_bap/mutations.graphql` is the vendored GraphQL schema. Its full digest,
line count, and source provenance are committed in `schema.lock`. Verify the
vendored schema without requiring any sibling checkout:

```bash
python scripts/sync_schema.py --check
```

Syncing downloads `src/mutations.graphql` from a named `@browserless.io/bap-ts`
npm release (version 2.2.0 or later), verifies npm's integrity hash, and records
the resolved version and integrity hash in `schema.lock`. No Node.js or private
checkout is required:

```bash
python scripts/sync_schema.py --from-npm 2.2.0
python scripts/sync_schema.py --from-npm latest
```

For an unreleased schema, pass a schema file with `--schema`; its provenance
records only the file name:

```bash
python scripts/sync_schema.py --schema mutations.graphql
```

Generated Python modules are committed to git. Update the schema or generator,
run `python scripts/codegen.py`, and commit the inputs and generated outputs
together.

## More from Browserless

- [`browserless`](https://github.com/browserless/browserless): headless browsers for Puppeteer and Playwright, in Docker or our cloud.
- [`browserless-mcp`](https://github.com/browserless/browserless-mcp): give any AI agent a real browser through the Model Context Protocol.
- [`browserless-cli`](https://github.com/browserless/browserless-cli): manage profiles, sessions and the browser agent from your terminal.
- Plugins: [Claude Code](https://github.com/browserless/claude-plugin), [Cursor](https://github.com/browserless/cursor-mcp-plugin), [Gemini CLI](https://github.com/browserless/gemini-extension), [n8n](https://github.com/browserless/n8n-nodes-browserless-api), [Dify](https://github.com/browserless/dify-plugin).
- Framework examples: [LangChain](https://github.com/browserless/browserless-langchain), [LlamaIndex](https://github.com/browserless/browserless-llamaindex), [Agno](https://github.com/browserless/browserless-agno), [Mastra](https://github.com/browserless/mastra-cookbook).
- [All repositories](https://github.com/browserless)

[YouTube](https://www.youtube.com/@browserless) · [Blog](https://www.browserless.io/blog?utm_source=github&utm_medium=referral&utm_campaign=bap-py&utm_content=footer) · [Changelog](https://www.browserless.io/changelog?utm_source=github&utm_medium=referral&utm_campaign=bap-py&utm_content=footer) · [Status](https://status.browserless.io/) · [X](https://x.com/browserless) · [LinkedIn](https://www.linkedin.com/company/browserless)

## License

[MIT](https://github.com/browserless/bap-py/blob/main/LICENSE)
