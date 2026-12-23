from browserless_bap.page import Page as AsyncPage
from browserless_bap.sync_api.page import Page as SyncPage


def test_wait_for_event_documents_dom_events() -> None:
    for page in (AsyncPage, SyncPage):
        doc = page.wait_for_event.__doc__ or ""
        assert "document" in doc
        assert "wait_for_request()" in doc
        assert "next event payload" not in doc
