"""Document loaders using LangChain."""

from pathlib import Path
from typing import Any

from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
    UnstructuredPowerPointLoader,
    WebBaseLoader,
)
from langchain_core.documents import Document


class DocumentLoaderFactory:
    """Factory for creating appropriate document loaders."""

    @staticmethod
    def get_loader(file_path: str, file_type: str) -> Any:
        """
        Get the appropriate loader for a file type.

        Args:
            file_path: Path to the file
            file_type: File extension (pdf, docx, pptx, txt, md, url)

        Returns:
            LangChain document loader

        Raises:
            ValueError: If file type is not supported
        """
        loaders = {
            "pdf": PyPDFLoader,
            "docx": Docx2txtLoader,
            "pptx": UnstructuredPowerPointLoader,
            "txt": TextLoader,
            "md": UnstructuredMarkdownLoader,
        }

        if file_type not in loaders:
            raise ValueError(f"Unsupported file type: {file_type}")

        return loaders[file_type](file_path)

    @staticmethod
    def get_url_loader(url: str) -> WebBaseLoader:
        """
        Get loader for web URLs.

        Args:
            url: Web URL to load

        Returns:
            WebBaseLoader instance
        """
        return WebBaseLoader(url)


async def load_document(file_path: str, file_type: str) -> list[Document]:
    """
    Load a document and return its content (async version).

    Args:
        file_path: Path to the document
        file_type: File extension

    Returns:
        List of LangChain Document objects
    """
    if file_type == "url":
        loader = DocumentLoaderFactory.get_url_loader(file_path)
    else:
        loader = DocumentLoaderFactory.get_loader(file_path, file_type)

    return loader.load()


def load_document_sync(file_path: str, file_type: str) -> list[Document]:
    """
    Load a document and return its content (sync version for Celery).

    Args:
        file_path: Path to the document
        file_type: File extension

    Returns:
        List of LangChain Document objects
    """
    if file_type == "url":
        loader = DocumentLoaderFactory.get_url_loader(file_path)
    else:
        loader = DocumentLoaderFactory.get_loader(file_path, file_type)

    return loader.load()


def extract_metadata(doc: Document, filename: str) -> dict[str, Any]:
    """
    Extract and normalize metadata from a document.

    Args:
        doc: LangChain Document object
        filename: Original filename

    Returns:
        Normalized metadata dictionary
    """
    metadata = dict(doc.metadata) if doc.metadata else {}
    metadata["filename"] = filename

    # Normalize page number
    if "page" in metadata:
        metadata["page_number"] = metadata.pop("page") + 1  # 0-indexed to 1-indexed

    return metadata
