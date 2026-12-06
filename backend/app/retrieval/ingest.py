"""
PDF ingestion for RAG.
Parses PDFs, chunks text, creates embeddings, and stores in vector database.
Each chunk keeps its page number, so answers can cite the exact page.
"""

import os
import logging
from typing import List, Dict, Tuple

import pypdf
from google.cloud.firestore_v1.vector import Vector

from config import settings
from llm import EMBEDDING_MODEL, sync_client
from retrieval.retriever import chunks_collection, firestore_client

logger = logging.getLogger(__name__)

openai_client = sync_client(settings.openai_api_key, timeout=120.0)

def safe_name(filename: str) -> str:
    """The file name as stored on chunks: letters, digits, spaces and . - _ only.
    Shared by /rag/upload and the local re-ingest, so both store the same names."""
    return "".join(c for c in filename if c.isalnum() or c in ".-_ ")


def extract_pages(pdf_path: str) -> List[str]:
    """Text of each page, in order (index 0 = page 1)."""
    with open(pdf_path, "rb") as file:
        pages = [page.extract_text() or "" for page in pypdf.PdfReader(file).pages]
    # ponytail: no OCR; a scanned PDF (no text layer) is refused. Add pytesseract if one is ever needed.
    if sum(len(p.strip()) for p in pages) < 100:
        raise Exception("This PDF has no text layer (a scan?). Only text PDFs are supported.")
    return pages


def chunk_text(text: str, chunk_size: int = 300, overlap: int = 50) -> List[str]:
    """Split text into overlapping chunks of `chunk_size` words (300 words is about 400 tokens)."""
    words = text.split()
    return [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), chunk_size - overlap)]


def chunk_pages(pages: List[str], chunk_size: int = 300, overlap: int = 50) -> List[Tuple[int, str]]:
    """(page number, chunk) pairs. Chunks never cross a page, so every citation has one exact page."""
    return [(n, chunk) for n, text in enumerate(pages, 1) for chunk in chunk_text(text, chunk_size, overlap)]


def create_embeddings(texts: List[str]) -> List[List[float]]:
    """Create embeddings for texts using OpenAI."""
    response = openai_client.embeddings.create(
        model=EMBEDDING_MODEL, input=texts
    )
    return [item.embedding for item in response.data]


def ingest_pdf(
    pdf_path: str,
    chunk_size: int = 300,
    chunk_overlap: int = 50,
) -> Dict:
    """Ingest a PDF: extract each page, chunk, embed, and store in Firestore with page numbers."""
    pages = extract_pages(pdf_path)
    chunks = chunk_pages(pages, chunk_size, chunk_overlap)
    if not chunks:
        raise Exception("No chunks created from PDF. Text may be too short.")
    logger.info(f"Created {len(chunks)} chunks from {len(pages)} pages")

    embeddings: List[List[float]] = []
    for i in range(0, len(chunks), 100):  # one embeddings request per 100 chunks
        embeddings += create_embeddings([text for _, text in chunks[i : i + 100]])

    filename = safe_name(os.path.basename(pdf_path))
    writer = firestore_client().bulk_writer()  # batches the writes, no 500-per-batch limit to handle
    for i, ((page, text), embedding) in enumerate(zip(chunks, embeddings)):
        writer.create(
            chunks_collection().document(),
            {
                "source": filename,
                "page": page,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "content": text,
                "embedding": Vector(embedding),
            },
        )
    writer.close()
    logger.info(f"Ingested {len(chunks)} chunks into {settings.rag_collection}")

    return {
        "chunks": len(chunks),
        "filename": filename,
        "extraction_method": "text",
        "text_length": sum(len(p) for p in pages),
    }


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pdf_dir = os.path.join(current_dir, "data", "pdf")

    for filename in os.listdir(pdf_dir):
        if filename.endswith(".pdf"):
            pdf_path = os.path.join(pdf_dir, filename)
            print(f"Ingesting {filename}...")
            result = ingest_pdf(pdf_path)
            print(f"{result['chunks']} chunks from {filename} stored successfully!\n")

    print(f"All PDFs ingested into Firestore collection '{settings.rag_collection}'.")
