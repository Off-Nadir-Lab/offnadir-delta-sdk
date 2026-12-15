"""verify_webhook — the receiver side of the signed webhook (OFF-215 / OFF-225)."""

from __future__ import annotations

import pytest

from offnadir_delta import WebhookSignatureError, compute_signature, verify_webhook

SECRET = "whsec_test_secret"
T = 1792385726
# Computed by the server's own signWebhookBody (src/lib/notify/deliverChat.ts) for this exact body.
# The em dash checks that both sides sign the UTF-8 bytes.
BODY = (
    '{"type":"watch.notification","replay":false,"watch":{"id":"w1","name":"Kyiv — Ukrenergo"},'
    '"changes":[{"id":"n1","label":"Severity","from":"moderate","to":"high"}]}'
)
SERVER_HEADER = "t=1792385726,v1=b2cf3bcb587172131df797d564b39e2659f5743f76ea8c2b96328c783889b708"


def test_matches_the_server_signature() -> None:
    assert f"t={T},v1={compute_signature(SECRET, T, BODY)}" == SERVER_HEADER


def test_returns_the_parsed_body_for_raw_bytes() -> None:
    event = verify_webhook(BODY.encode("utf-8"), SERVER_HEADER, SECRET, now=T + 10)
    assert event["type"] == "watch.notification"
    assert event["changes"][0]["to"] == "high"


def test_accepts_a_str_body() -> None:
    assert verify_webhook(BODY, SERVER_HEADER, SECRET, now=T)["watch"]["id"] == "w1"


@pytest.mark.parametrize(
    "body,header,secret",
    [
        (BODY + " ", SERVER_HEADER, SECRET),  # body changed after signing
        (BODY, SERVER_HEADER, "whsec_other"),  # wrong secret
        (BODY, f"t={T + 1},v1={SERVER_HEADER.split('v1=')[1]}", SECRET),  # t changed
    ],
)
def test_rejects_a_mismatch(body: str, header: str, secret: str) -> None:
    with pytest.raises(WebhookSignatureError, match="does not match"):
        verify_webhook(body, header, secret, now=T)


@pytest.mark.parametrize("header", [None, "", "v1=abc", f"t={T}", "t=soon,v1=abc"])
def test_rejects_a_missing_or_malformed_header(header: "str | None") -> None:
    with pytest.raises(WebhookSignatureError):
        verify_webhook(BODY, header, SECRET, now=T)


def test_rejects_an_old_timestamp_and_the_check_can_be_turned_off() -> None:
    with pytest.raises(WebhookSignatureError, match="300 seconds"):
        verify_webhook(BODY, SERVER_HEADER, SECRET, now=T + 301)
    event = verify_webhook(BODY, SERVER_HEADER, SECRET, now=T + 10_000, tolerance=0)
    assert event["type"] == "watch.notification"


def test_accepts_any_matching_v1() -> None:
    header = f"t={T},v1=deadbeef,v1={compute_signature(SECRET, T, BODY)}"
    assert verify_webhook(BODY, header, SECRET, now=T)["replay"] is False
