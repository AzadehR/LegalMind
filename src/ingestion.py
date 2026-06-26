"""
ingestion.py – Load, chunk, and embed CUAD contracts into ChromaDB.

Usage:
    python -m src.ingestion --source data/sample_contracts/
    python -m src.ingestion --cuad   # download & ingest CUAD dataset via kaggle API
"""
import os
import sys
import argparse
from pathlib import Path
from typing import List

from langchain_community.document_loaders import PyPDFLoader, DirectoryLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
import chromadb

# Allow running as script from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import (
    GOOGLE_API_KEY, CHROMA_DIR, CONTRACTS_DIR,
    CHUNK_SIZE, CHUNK_OVERLAP, CHROMA_COLLECTION, EMBEDDING_MODEL
)


def load_documents(source_dir: Path):
    """Load all PDFs and .txt files from directory."""
    docs = []

    # PDF files
    pdf_files = list(source_dir.rglob("*.pdf"))
    for pdf_path in pdf_files:
        try:
            loader = PyPDFLoader(str(pdf_path))
            pages = loader.load()
            for page in pages:
                page.metadata["source_file"] = pdf_path.name
                page.metadata["contract_name"] = pdf_path.stem
            docs.extend(pages)
            print(f"  ✓ Loaded {pdf_path.name} ({len(pages)} pages)")
        except Exception as e:
            print(f"  ✗ Failed {pdf_path.name}: {e}")

    # Text files (CUAD also ships as .txt)
    txt_files = list(source_dir.rglob("*.txt"))
    for txt_path in txt_files:
        try:
            loader = TextLoader(str(txt_path), encoding="utf-8")
            pages = loader.load()
            for page in pages:
                page.metadata["source_file"] = txt_path.name
                page.metadata["contract_name"] = txt_path.stem
            docs.extend(pages)
            print(f"  ✓ Loaded {txt_path.name}")
        except Exception as e:
            print(f"  ✗ Failed {txt_path.name}: {e}")

    return docs


def split_documents(docs):
    """Chunk documents with overlap for better retrieval."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ".", " "],
        length_function=len,
    )
    chunks = splitter.split_documents(docs)
    print(f"\n[Splitter] {len(docs)} docs → {len(chunks)} chunks")
    return chunks


def build_vectorstore(chunks, reset: bool = False):
    """Embed chunks and store in ChromaDB."""
    os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

    embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    if reset:
        try:
            client.delete_collection(CHROMA_COLLECTION)
            print(f"[Chroma] Existing collection '{CHROMA_COLLECTION}' deleted.")
        except Exception:
            pass

    collection = client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        metadata={"hnsw:space": "cosine"}
    )

    # Batch embed to avoid rate limits
    BATCH = 50
    total = 0
    for i in range(0, len(chunks), BATCH):
        batch = chunks[i: i + BATCH]
        texts = [c.page_content for c in batch]
        metadatas = [c.metadata for c in batch]
        ids = [f"chunk_{i + j}" for j in range(len(batch))]

        embedded = embeddings.embed_documents(texts)

        collection.add(
            ids=ids,
            embeddings=embedded,
            documents=texts,
            metadatas=metadatas,
        )
        total += len(batch)
        print(f"  Embedded {total}/{len(chunks)} chunks...", end="\r")

    print(f"\n[Chroma] ✓ {total} chunks stored in collection '{CHROMA_COLLECTION}'")
    return collection


def ingest(source_dir: Path = CONTRACTS_DIR, reset: bool = False):
    print(f"\n{'='*50}")
    print(f"LegalMind Ingestion Pipeline")
    print(f"Source : {source_dir}")
    print(f"{'='*50}\n")

    docs = load_documents(source_dir)
    if not docs:
        print("⚠ No documents found. Add PDFs/TXTs to data/sample_contracts/")
        return None

    chunks = split_documents(docs)
    collection = build_vectorstore(chunks, reset=reset)
    print("\n✅ Ingestion complete.\n")
    return collection


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default=str(CONTRACTS_DIR))
    parser.add_argument("--reset", action="store_true", help="Delete and rebuild vector store")
    args = parser.parse_args()
    ingest(Path(args.source), reset=args.reset)
