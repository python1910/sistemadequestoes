import os
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from django.conf import settings


class ChromaManager:
    _instance = None
    _embedding_model = None
    _client = None
    _collection = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ChromaManager, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        os.makedirs(settings.CHROMA_PERSIST_DIRECTORY, exist_ok=True)

        print(f"Inicializando modelo de embedding: {settings.EMBEDDING_MODEL_NAME}")
        self._embedding_model = SentenceTransformer(
            settings.EMBEDDING_MODEL_NAME,
            device=settings.EMBEDDING_DEVICE
        )

        print(f"Conectando ao ChromaDB em: {settings.CHROMA_PERSIST_DIRECTORY}")
        self._client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIRECTORY,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        self._collection = self._client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        print(f"Coleção '{settings.CHROMA_COLLECTION_NAME}' carregada com {self._collection.count()} documentos")

    def get_embedding(self, text):
        if isinstance(text, str):
            return self._embedding_model.encode(text).tolist()
        return self._embedding_model.encode(text).tolist()

    def add_question(self, question_id, question_text, metadata):
        embedding = self.get_embedding(question_text)

        self._collection.add(
            ids=[str(question_id)],
            embeddings=[embedding],
            documents=[question_text],
            metadatas=[metadata]
        )
        return str(question_id)

    def update_question(self, question_id, question_text, metadata):
        embedding = self.get_embedding(question_text)

        self._collection.update(
            ids=[str(question_id)],
            embeddings=[embedding],
            documents=[question_text],
            metadatas=[metadata]
        )

    def delete_question(self, question_id):
        try:
            self._collection.delete(ids=[str(question_id)])
            return True
        except Exception as e:
            print(f"Erro ao deletar questão {question_id}: {e}")
            return False

    def search_questions(self, query_text, n_results=10, filters=None):
        query_embedding = self.get_embedding(query_text)

        where_filter = None
        if filters:
            where_conditions = []
            for key, value in filters.items():
                if value:
                    where_conditions.append({key: value})

            if len(where_conditions) == 1:
                where_filter = where_conditions[0]
            elif len(where_conditions) > 1:
                where_filter = {"$and": where_conditions}

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        return results

    def get_questions_by_metadata(self, filters, n_results=100):
        where_conditions = []
        for key, value in filters.items():
            if value:
                where_conditions.append({key: value})

        if not where_conditions:
            return self._collection.get(limit=n_results, include=["documents", "metadatas"])

        if len(where_conditions) == 1:
            where_filter = where_conditions[0]
        else:
            where_filter = {"$and": where_conditions}

        return self._collection.get(
            where=where_filter,
            limit=n_results,
            include=["documents", "metadatas"]
        )

    def get_collection_count(self):
        return self._collection.count()

    def reset_collection(self):
        self._client.delete_collection(settings.CHROMA_COLLECTION_NAME)
        self._collection = self._client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
