from retrievallab.ingestion.chunker import FixedChunker, SemanticChunker
from retrievallab.ingestion.loader import Document


def test_fixed_chunker_splits_text():
    doc = Document(doc_id="a.txt", filename="a.txt", text="hello world " * 100, pages=["hello world " * 100])
    chunks = FixedChunker(chunk_size=100, chunk_overlap=20).split(doc)
    assert len(chunks) >= 2
    assert all(c.doc_id == "a.txt" and c.page == 1 for c in chunks)


def test_semantic_chunker_merges_paragraphs():
    doc = Document(doc_id="b.txt", filename="b.txt", text="", pages=["Para one.\n\nPara two.\n\nPara three."])
    chunks = SemanticChunker(max_chars=500).split(doc)
    assert len(chunks) >= 1