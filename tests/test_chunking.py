import pytest

from app.services.chunk_service import chunk_pages, split_text


def make_text(words: int = 500) -> str:
    return " ".join(f"word{i}" for i in range(words))


def test_empty_text_returns_no_chunks():
    assert split_text("") == []
    assert split_text("   \n  ") == []


def test_short_text_is_one_chunk():
    assert split_text("Hello world", chunk_size=100, overlap=10) == ["Hello world"]


def test_long_text_is_split_and_respects_size():
    chunks = split_text(make_text(), chunk_size=200, overlap=40)
    assert len(chunks) > 1
    assert all(len(chunk) <= 200 for chunk in chunks)


def test_consecutive_chunks_overlap():
    chunks = split_text(make_text(), chunk_size=200, overlap=40)
    for first, second in zip(chunks, chunks[1:]):
        assert first.split()[-1] in second.split()


def test_no_words_are_lost():
    text = make_text()
    chunks = split_text(text, chunk_size=200, overlap=40)
    words_in_chunks = set(" ".join(chunks).split())
    assert words_in_chunks == set(text.split())


def test_invalid_settings_raise_error():
    with pytest.raises(ValueError):
        split_text("some text", chunk_size=100, overlap=100)


def test_chunk_pages_keeps_page_numbers():
    pages = [
        {"page_number": 1, "text": make_text(100)},
        {"page_number": 2, "text": "Short page"},
    ]
    chunks = chunk_pages(pages, chunk_size=200, overlap=40)
    assert {c["page_number"] for c in chunks} == {1, 2}
    assert [c["text"] for c in chunks if c["page_number"] == 2] == ["Short page"]