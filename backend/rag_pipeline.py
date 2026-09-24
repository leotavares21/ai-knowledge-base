import os

from langchain_community.document_loaders import PyPDFLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import QdrantClient
from qdrant_client.http import models

COLLECTION_NAME = "tech_docs"
QDRANT_PATH = os.path.join(os.path.dirname(__file__), "qdrant_db")

embeddings = HuggingFaceEmbeddings(
    model_name="all-MiniLM-L6-v2",
    model_kwargs={"device": "cpu"},
)

# Variáveis globais para reutilizar as instâncias e evitar travamento do banco de dados local
_client_instance = None
_vectorstore_instance = None


def _get_client() -> QdrantClient:
    global _client_instance
    if _client_instance is None:
        _client_instance = QdrantClient(path=QDRANT_PATH)
    return _client_instance


def _get_vectorstore() -> QdrantVectorStore:
    global _vectorstore_instance
    if _vectorstore_instance is None:
        client = _get_client()

        if not client.collection_exists(COLLECTION_NAME):
            vector_size = len(embeddings.embed_query("test"))

            client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE,
                ),
            )

        _vectorstore_instance = QdrantVectorStore(
            client=client,
            collection_name=COLLECTION_NAME,
            embedding=embeddings,
        )

    return _vectorstore_instance


def ingest_document(file_path: str) -> None:
    loader = PyPDFLoader(file_path)
    documents = loader.load()

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
    )
    chunks = text_splitter.split_documents(documents)

    vectorstore = _get_vectorstore()
    vectorstore.add_documents(chunks)


def get_retriever():
    vectorstore = _get_vectorstore()
    return vectorstore.as_retriever(search_kwargs={"k": 3})