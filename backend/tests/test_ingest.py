"""Chunking: ~400-token chunks that never cross a page, so each citation has one exact page."""

from chat.analysis import sources_list
from retrieval.ingest import chunk_pages


def test_chunks_carry_their_page_and_never_cross_one():
    pages = [" ".join(f"a{i}" for i in range(400)), "", "short page"]
    chunks = chunk_pages(pages, chunk_size=300, overlap=50)
    assert [p for p, _ in chunks] == [1, 1, 3]  # 400 words -> 2 overlapping chunks; empty page skipped
    assert chunks[1][1].split()[0] == "a250"  # second chunk starts 50 words back
    assert chunks[2] == (3, "short page")


def test_sources_list_shows_each_file_once_with_its_pages():
    chunks = [
        {"source": "a.pdf", "page": 8},
        {"source": "b.pdf", "page": 2},
        {"source": "a.pdf", "page": 3},
        {"source": "a.pdf", "page": 8},
        {"source": "old.pdf"},  # ingested before page numbers
    ]
    assert sources_list(chunks) == "\n\n**Sources:**\n1. a.pdf, p. 3, 8\n2. b.pdf, p. 2\n3. old.pdf"
    assert sources_list([]) == ""
