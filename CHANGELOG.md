# Changelog

## [0.5.2](https://github.com/browserless/bap-py/compare/v0.5.1...v0.5.2) (2026-12-28)


### Bug Fixes

* always send a time limit with solve() ([#32](https://github.com/browserless/bap-py/issues/32)) ([2737b7a](https://github.com/browserless/bap-py/commit/2737b7ae554a978399bf595e383d139b2eff5425))
* describe wait_for_event as DOM-events-only ([#29](https://github.com/browserless/bap-py/issues/29)) ([0a82511](https://github.com/browserless/bap-py/commit/0a8251108abfc21a763c15552bc5a9ef25bc4644))

## [0.5.1](https://github.com/browserless/bap-py/compare/v0.5.0...v0.5.1) (2026-12-16)


### Bug Fixes

* follow the preferences() session timeout in the client deadline ([#26](https://github.com/browserless/bap-py/issues/26)) ([a4b72e0](https://github.com/browserless/bap-py/commit/a4b72e00aa7762413244ebee08fd3c0b4f762a5a))

## [0.5.0](https://github.com/browserless/bap-py/compare/v0.4.0...v0.5.0) (2026-12-02)


### ⚠ BREAKING CHANGES

* limit incoming WebSocket message size ([#23](https://github.com/browserless/bap-py/issues/23))

### Bug Fixes

* bound codegen identifier normalization ([#19](https://github.com/browserless/bap-py/issues/19)) ([0c30963](https://github.com/browserless/bap-py/commit/0c30963de2ebd7cd75cdaa6580a2fe278d53300f))
* bound codegen response selection generation ([#21](https://github.com/browserless/bap-py/issues/21)) ([2032b7d](https://github.com/browserless/bap-py/commit/2032b7d6883884bbdd3b188f9420d2dc5c447d88))
* encode stylesheet source paths ([#18](https://github.com/browserless/bap-py/issues/18)) ([dcaa32a](https://github.com/browserless/bap-py/commit/dcaa32ac30bd558096963b1585f0b09e4de179f5))
* limit incoming WebSocket message size ([#23](https://github.com/browserless/bap-py/issues/23)) ([5cce8a4](https://github.com/browserless/bap-py/commit/5cce8a4424cb483c12e88d3a4de2aaf61f9bb4a0))
* redact background transport error logs ([#20](https://github.com/browserless/bap-py/issues/20)) ([caab760](https://github.com/browserless/bap-py/commit/caab760d9fe79f7a1c71d7c3dc90bebfdb2b903b))

## [0.4.0](https://github.com/browserless/bap-py/compare/v0.3.0...v0.4.0) (2026-11-19)


### Features

* pair clicks with navigation waits ([#15](https://github.com/browserless/bap-py/issues/15)) ([ae7617e](https://github.com/browserless/bap-py/commit/ae7617e0409a1ac373b9cf434057b56a89aa76ea))

## [0.3.0](https://github.com/browserless/bap-py/compare/v0.2.0...v0.3.0) (2026-11-13)


### ⚠ BREAKING CHANGES

* `Page.query_selector()` and `Page.query_selector_all()` no longer fetch `innerHTML`/`outerHTML`; pass `html=True`. Reading `ElementHandle.inner_html` or `outer_html` on a handle queried without it raises `BAPValueError`. `Page.response()` no longer returns `body`; pass `body=True` (or `body_encoding=True`, which implies it). the exceptions `TimeoutError`, `ConnectionError` and `ValueError` are removed from `browserless_bap` and `browserless_bap.errors`; use `BAPTimeoutError`, `BAPConnectionError` and `BAPValueError` (they still subclass the matching built-in exceptions). `browserless_bap.graphql.RESPONSE_FIELDS` no longer has the `HTTPResponseWithRemoteMetadata` and `ResponseResponseWithBodyEncoding` keys; use `OPTIONAL_FIELDS` with `selection_for()`. `QuerySelectorResponse["childElementCount"]` is typed `int` (was `float`), and `browserless_bap.sync_api.Browserless.connect(transport=...)` is typed `TransportFactory | None` (was `Any`).
* Opening a page now times out after `connect_timeout` (default: the `timeout` value, 30000 ms). Pass `connect_timeout=0` to restore the previous unbounded wait.

### Features

* bound connection time and harden the transport ([#9](https://github.com/browserless/bap-py/issues/9)) ([1689f3b](https://github.com/browserless/bap-py/commit/1689f3b77015edfad3a01f36e171955125cf9dc2))
* make element HTML and response bodies opt-in and rename builtin-shadowing errors ([#8](https://github.com/browserless/bap-py/issues/8)) ([bc80671](https://github.com/browserless/bap-py/commit/bc8067120d6fb981edee39862859a898cb070c9b))


### Bug Fixes

* encode element handle selectors so nested and special-character queries work ([#6](https://github.com/browserless/bap-py/issues/6)) ([f22f12b](https://github.com/browserless/bap-py/commit/f22f12b0ec13fa3d993e9ff0f9ae4757931484a0))
* sync API listener delivery, wait_for_function predicates and parity checks ([#7](https://github.com/browserless/bap-py/issues/7)) ([e5a106d](https://github.com/browserless/bap-py/commit/e5a106d0dc4414284b912e28593aebef1dab4351))

## 0.2.0 (2026-11-13)

First release on PyPI: `pip install browserless-bap`.
