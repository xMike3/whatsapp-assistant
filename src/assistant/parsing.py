"""Turn WhatsApp Cloud API webhook payloads into IncomingMessage objects.

Only text messages are kept. Status updates (sent/delivered/read) and other message
types are ignored. Message text is untrusted data from other people: it is stored as-is
and never interpreted here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class IncomingMessage:
    id: str  # WhatsApp message ID (wamid...), unique per message
    chat_id: str  # the group ID for group messages, otherwise the sender
    sender: str  # the sender's WhatsApp number ("from")
    sender_name: str | None  # the sender's WhatsApp profile name
    text: str
    timestamp: int  # Unix seconds, from Meta
    phone_number_id: str | None  # our business number that received it
    group_id: str | None = None
    reply_to_id: str | None = None  # the message this one replies to, if any


def parse_text_messages(payload: Any) -> list[IncomingMessage]:
    """Extract incoming text messages. Malformed parts are skipped, never raised."""
    if not isinstance(payload, dict) or payload.get("object") != "whatsapp_business_account":
        return []

    found: list[IncomingMessage] = []
    for entry in _dicts(payload.get("entry")):
        for change in _dicts(entry.get("changes")):
            if change.get("field") != "messages":
                continue
            value = change.get("value")
            if isinstance(value, dict):
                found.extend(_parse_value(value))
    return found


def _parse_value(value: dict[str, Any]) -> list[IncomingMessage]:
    metadata = value.get("metadata") if isinstance(value.get("metadata"), dict) else {}
    phone_number_id = _str(metadata.get("phone_number_id"))

    contacts = list(_dicts(value.get("contacts")))
    names: dict[str, str] = {}
    for contact in contacts:
        wa_id = _str(contact.get("wa_id"))
        profile = contact.get("profile") if isinstance(contact.get("profile"), dict) else {}
        name = _str(profile.get("name"))
        if wa_id and name:
            names[wa_id] = name
    # wa_id and the phone number in "from" may not match, so with a single contact use it.
    only_name = next(iter(names.values())) if len(contacts) == 1 and names else None

    found = []
    for msg in _dicts(value.get("messages")):
        if msg.get("type") != "text":
            continue
        text_obj = msg.get("text") if isinstance(msg.get("text"), dict) else {}
        text = text_obj.get("body")
        message_id = _str(msg.get("id"))
        sender = _str(msg.get("from"))
        timestamp = _int(msg.get("timestamp"))
        if not isinstance(text, str) or not message_id or not sender or timestamp is None:
            continue

        group_id = _str(msg.get("group_id"))
        context = msg.get("context") if isinstance(msg.get("context"), dict) else {}
        found.append(
            IncomingMessage(
                id=message_id,
                chat_id=group_id or sender,
                sender=sender,
                sender_name=names.get(sender) or only_name,
                text=text,
                timestamp=timestamp,
                phone_number_id=phone_number_id,
                group_id=group_id,
                reply_to_id=_str(context.get("id")),
            )
        )
    return found


def _dicts(items: Any) -> list[dict[str, Any]]:
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def _str(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
