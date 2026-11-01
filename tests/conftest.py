"""Shared fixtures. Everything here is synthetic: fake secrets, fake numbers, fake text."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from assistant.config import Settings
from assistant.store import MessageStore
from assistant.webhook import create_app

APP_SECRET = "test-app-secret"
VERIFY_TOKEN = "test-verify-token"
BUSINESS_PHONE_ID = "100000000000001"
SENDER = "15550000001"


def sign(body: bytes, secret: str = APP_SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def text_message(
    text: str = "Hi, is the owner free on Friday?",
    *,
    message_id: str = "wamid.TEST0001",
    sender: str = SENDER,
    timestamp: str = "1767225600",
    **extra: Any,
) -> dict[str, Any]:
    return {
        "from": sender,
        "id": message_id,
        "timestamp": timestamp,
        "type": "text",
        "text": {"body": text},
        **extra,
    }


def webhook_payload(
    messages: list[dict[str, Any]] | None = None,
    *,
    contacts: list[dict[str, Any]] | None = None,
    statuses: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    value: dict[str, Any] = {
        "messaging_product": "whatsapp",
        "metadata": {"display_phone_number": "15550009999", "phone_number_id": BUSINESS_PHONE_ID},
    }
    if messages is not None:
        value["messages"] = messages
        value["contacts"] = (
            contacts
            if contacts is not None
            else [{"profile": {"name": "Test Person"}, "wa_id": SENDER}]
        )
    if statuses is not None:
        value["statuses"] = statuses
    return {
        "object": "whatsapp_business_account",
        "entry": [{"id": "200000000000002", "changes": [{"value": value, "field": "messages"}]}],
    }


def encode(payload: Any) -> bytes:
    return json.dumps(payload).encode()


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        db_path=tmp_path / "data" / "test.db",
        verify_token=VERIFY_TOKEN,
        app_secret=APP_SECRET,
    )


@pytest.fixture
def store(settings) -> MessageStore:
    return MessageStore(settings.db_path)


@pytest.fixture
def client(settings, store) -> TestClient:
    return TestClient(create_app(settings, store))


@pytest.fixture
def post_signed(client):
    def _post(payload: Any, *, secret: str = APP_SECRET):
        body = payload if isinstance(payload, bytes) else encode(payload)
        return client.post(
            "/webhook",
            content=body,
            headers={"Content-Type": "application/json", "X-Hub-Signature-256": sign(body, secret)},
        )

    return _post
