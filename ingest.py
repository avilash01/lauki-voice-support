"""Check that the support documents can be indexed for retrieval."""

from voiceagent.knowledge import _load_chunks


if __name__ == "__main__":
    chunks = _load_chunks()
    print(f"Indexed {len(chunks)} searchable passages from the Lauki PDFs.")
    if not chunks:
        raise SystemExit("No searchable text found. Check the PDF files in docs/.")

