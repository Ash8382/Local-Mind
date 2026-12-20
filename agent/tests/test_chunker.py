from app.chunking.chunker import chunk_pages
from app.core.models import ParsedPage


def test_short_text_single_chunk():
    pages = [ParsedPage(page_number=1, text="hello world")]
    chunks = chunk_pages(pages, chunk_size=100, overlap=10)
    assert len(chunks) == 1
    assert chunks[0].content == "hello world"
    assert chunks[0].page_number == 1


def test_long_text_splits_with_overlap():
    text = " ".join(f"word{i}" for i in range(500))
    pages = [ParsedPage(page_number=1, text=text)]
    chunks = chunk_pages(pages, chunk_size=200, overlap=40)
    assert len(chunks) > 1
    # chunks should be sequential and non-empty
    for i, c in enumerate(chunks):
        assert c.chunk_index == i
        assert c.content


def test_page_number_preserved():
    pages = [
        ParsedPage(page_number=1, text="page one"),
        ParsedPage(page_number=3, text="page three"),
    ]
    chunks = chunk_pages(pages)
    assert chunks[0].page_number == 1
    assert chunks[1].page_number == 3
