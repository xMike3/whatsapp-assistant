from __future__ import annotations

from conftest import BUSINESS_PHONE_ID, SENDER, text_message, webhook_payload

from assistant.parsing import parse_text_messages


def test_parses_basic_text_message():
    [msg] = parse_text_messages(webhook_payload([text_message("Hello")]))
    assert msg.id == "wamid.TEST0001"
    assert msg.text == "Hello"
    assert msg.sender == SENDER
    assert msg.chat_id == SENDER
    assert msg.sender_name == "Test Person"
    assert msg.timestamp == 1767225600
    assert msg.phone_number_id == BUSINESS_PHONE_ID
    assert msg.group_id is None
    assert msg.reply_to_id is None


def test_reply_context_is_kept():
    message = text_message("Yes", context={"from": "15550009999", "id": "wamid.EARLIER"})
    [msg] = parse_text_messages(webhook_payload([message]))
    assert msg.reply_to_id == "wamid.EARLIER"


def test_forwarded_context_without_id_is_not_a_reply():
    message = text_message("fwd", context={"forwarded": True})
    [msg] = parse_text_messages(webhook_payload([message]))
    assert msg.reply_to_id is None


def test_names_matched_by_wa_id_with_several_contacts():
    contacts = [
        {"profile": {"name": "First"}, "wa_id": "15550000001"},
        {"profile": {"name": "Second"}, "wa_id": "15550000002"},
    ]
    messages = [
        text_message("a", message_id="wamid.A", sender="15550000002"),
        text_message("b", message_id="wamid.B", sender="15550000003"),
    ]
    a, b = parse_text_messages(webhook_payload(messages, contacts=contacts))
    assert a.sender_name == "Second"
    assert b.sender_name is None  # no match and more than one contact: don't guess


def test_single_contact_name_used_when_wa_id_differs_from_number():
    contacts = [{"profile": {"name": "Only One"}, "wa_id": "15550000077"}]
    [msg] = parse_text_messages(webhook_payload([text_message()], contacts=contacts))
    assert msg.sender_name == "Only One"


def test_missing_contacts_gives_no_name():
    [msg] = parse_text_messages(webhook_payload([text_message()], contacts=[]))
    assert msg.sender_name is None


def test_multiple_entries_and_changes():
    first = webhook_payload([text_message("one", message_id="wamid.1")])
    second = webhook_payload([text_message("two", message_id="wamid.2")])
    first["entry"].append(second["entry"][0])
    first["entry"][0]["changes"].append(second["entry"][0]["changes"][0])
    ids = [m.id for m in parse_text_messages(first)]
    assert ids == ["wamid.1", "wamid.2", "wamid.2"]


def test_other_fields_are_ignored():
    payload = webhook_payload([text_message()])
    payload["entry"][0]["changes"][0]["field"] = "message_template_status_update"
    assert parse_text_messages(payload) == []


def test_malformed_messages_are_skipped():
    messages = [
        text_message("ok", message_id="wamid.GOOD"),
        {"type": "text", "text": {"body": "no id or sender"}},
        text_message("bad ts", message_id="wamid.BADTS", timestamp="soon"),
        {**text_message(message_id="wamid.NOBODY"), "text": {}},
        {**text_message(message_id="wamid.NUMBODY"), "text": {"body": 42}},
        "not a dict",
    ]
    assert [m.id for m in parse_text_messages(webhook_payload(messages))] == ["wamid.GOOD"]


def test_garbage_payloads_give_nothing():
    for payload in (
        None,
        [],
        "x",
        {},
        {"object": "page", "entry": []},
        {"object": "whatsapp_business_account", "entry": [{"changes": "x"}]},
    ):
        assert parse_text_messages(payload) == []


def test_empty_text_is_kept():
    [msg] = parse_text_messages(webhook_payload([text_message("")]))
    assert msg.text == ""
