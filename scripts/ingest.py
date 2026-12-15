from __future__ import annotations

import sys
from pathlib import Path

from retrievallab.config import settings
from retrievallab.retrieval.indexer import Indexer


def main() -> None:
    args = sys.argv[1:]
    paths = [Path(a) for a in args] if args else list(settings.raw_dir.glob("*"))
    paths = [p for p in paths if p.is_file() and p.suffix.lower() in {".pdf", ".txt", ".md", ".markdown"}]
    if not paths:
        print(f"No supported files found in {settings.raw_dir}. Drop PDF/TXT/MD files there first.")
        return
    indexer = Indexer()
    total = indexer.index_paths(paths)
    stats = indexer.store.corpus_stats()
    print(f"Indexed {len(paths)} files -> {total} chunks. Corpus now: {stats}")


if __name__ == "__main__":
    main()