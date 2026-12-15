from retrievallab.ingestion.chunker import Chunk
from retrievallab.retrieval.reranker import Reranker
from retrievallab.retrieval.retriever import Retriever
from retrievallab.retrieval.vector_store import SearchHit, VectorStore


def test_hybrid_retrieval_and_rerank(tmp_path):
    store = VectorStore(db_path=tmp_path / "test.db")
    store.upsert(
        [
            Chunk(chunk_id="c1", doc_id="d1.txt", page=1, text="revenue fiscal 2023 was five billion dollars"),
            Chunk(chunk_id="c2", doc_id="d1.txt", page=2, text="unrelated office furniture policy"),
        ]
    )
    retriever = Retriever(store=store)
    hits = retriever.retrieve("revenue in fiscal 2023", k=2, mode="hybrid")
    assert len(hits) == 2
    assert hits[0].chunk_id == "c1"

    reranked = Reranker().rerank("revenue fiscal 2023", hits, top_k=2)
    assert reranked[0].chunk_id == "c1"