from __future__ import annotations

from assistant.parsing import IncomingMessage
from assistant.store import MessageStore


def make(message_id: str = "wamid.S1", **overrides) -> IncomingMessage:
    fields = dict(
        id=message_id,
        chat_id="15550000001",
        sender="15550000001",
        sender_name="Test Person",
        text="hello",
        timestamp=1767225600,
        phone_number_id="100000000000001",
        group_id=None,
        reply_to_id=None,
    )
    fields.update(overrides)
    return IncomingMessage(**fields)


def test_creates_parent_folder_and_round_trips(tmp_path):
    store = MessageStore(tmp_path / "nested" / "data" / "a.db")
    msg = make(group_id="G1", chat_id="G1", reply_to_id="wamid.PREV", sender_name=None)
    assert store.save([msg]) == 1
    assert store.get("wamid.S1") == msg


def test_duplicates_are_ignored_and_first_copy_kept(tmp_path):
    store = MessageStore(tmp_path / "a.db")
    assert store.save([make(text="first")]) == 1
    assert store.save([make(text="second"), make("wamid.S2")]) == 1
    assert store.get("wamid.S1").text == "first"
    assert store.count() == 2


def test_save_nothing(tmp_path):
    store = MessageStore(tmp_path / "a.db")
    assert store.save([]) == 0
    assert store.count() == 0


def test_get_unknown_returns_none(tmp_path):
    assert MessageStore(tmp_path / "a.db").get("wamid.NOPE") is None


def test_reopening_keeps_data(tmp_path):
    path = tmp_path / "a.db"
    MessageStore(path).save([make()])
    assert MessageStore(path).count() == 1
