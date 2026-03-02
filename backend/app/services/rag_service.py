
try:
    __import__('pysqlite3')
    import sys
    sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
except ImportError:
    pass

import os

from llama_index.core import (
    VectorStoreIndex,
    SimpleDirectoryReader,
    StorageContext,
    load_index_from_storage,
    Settings,
)
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.chat_engine import ContextChatEngine
from llama_index.core.memory import ChatMemoryBuffer
from llama_index.llms.openai_like import OpenAILike
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.retrievers.bm25 import BM25Retriever
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.vector_stores.chroma import ChromaVectorStore
import chromadb
from backend.app.core.config import settings

# Ensure data directories exist
DATA_DIR = "./data"
STORAGE_DIR = "./storage" # ChromaDB persistence path
DOCSTORE_DIR = "./storage/docstore" # Filesystem docstore for BM25
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(STORAGE_DIR, exist_ok=True)
os.makedirs(DOCSTORE_DIR, exist_ok=True)

class RagService:
    def __init__(self):
        self.configure_llm()
        self.chroma_client = chromadb.PersistentClient(path=STORAGE_DIR)
        self.chroma_collection = self.chroma_client.get_or_create_collection("rag_knowledge_base")
        self.vector_store = ChromaVectorStore(chroma_collection=self.chroma_collection)
        
        self.index = self.load_or_create_index()
        
        # Initialize BM25 Retriever
        # BM25 requires access to the full document store (text)
        self.bm25_retriever = None
        if self.index:
            try:
                # Build BM25 from existing docstore if available
                self.bm25_retriever = BM25Retriever.from_defaults(
                    docstore=self.index.docstore, 
                    similarity_top_k=2
                )
            except Exception:
                pass


    def configure_llm(self):
        if settings.OPENAI_API_BASE and "deepseek" in settings.OPENAI_API_BASE:
            print(f"Using DeepSeek API: {settings.OPENAI_API_BASE}")
            Settings.llm = OpenAILike(
                model="deepseek-chat",
                api_key=settings.OPENAI_API_KEY,
                api_base=settings.OPENAI_API_BASE,
                temperature=0.2,
                is_chat_model=True
            )
        else:
            openai_kwargs = {
                "model": "gpt-3.5-turbo",
                "api_key": settings.OPENAI_API_KEY,
                "temperature": 0.2,
            }
            if settings.OPENAI_API_BASE:
                openai_kwargs["api_base"] = settings.OPENAI_API_BASE
            Settings.llm = OpenAI(**openai_kwargs)

        # Try to use a mirror for huggingface model download in China
        # Or you can pre-download the model and mount it to /app/models
        os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
        
        Settings.embed_model = HuggingFaceEmbedding(
            model_name="BAAI/bge-small-zh-v1.5"
        )

    def load_or_create_index(self):
        try:
            # Load docstore from disk if exists (needed for BM25 and metadata)
            storage_context = StorageContext.from_defaults(
                vector_store=self.vector_store,
                persist_dir=DOCSTORE_DIR
            )
            # Load index from storage context (connects vector store + docstore)
            index = load_index_from_storage(storage_context)
            print("Loaded existing index and docstore.")
            return index
        except Exception:
            print("No existing index found. Creating new empty index with ChromaDB.")
            storage_context = StorageContext.from_defaults(vector_store=self.vector_store)
            return VectorStoreIndex.from_vector_store(
                self.vector_store, 
                storage_context=storage_context
            )

    def get_chat_engine(self, conversation_id: int = None):
        from llama_index.core.vector_stores import MetadataFilters, MetadataFilter
        from llama_index.core.retrievers import VectorIndexRetriever
        
        # 1. Vector Retriever (with Filter if conv_id provided)
        filters = None
        if conversation_id:
            filters = MetadataFilters(
                filters=[
                    MetadataFilter(key="conversation_id", value=str(conversation_id))
                ]
            )
        
        vector_retriever = VectorIndexRetriever(
                index=self.index,
                similarity_top_k=5,
                filters=filters
            )
        
        # 2. Hybrid Fusion (Combine Vector + BM25)
        # Note: Standard BM25Retriever in LlamaIndex builds an in-memory index from docstore.
        # It doesn't easily support metadata filtering at query time without custom implementation.
        # For Strict Isolation, we will SKIP BM25 if conversation_id is set
        # OR we accept that BM25 might return results from other docs (but we can filter them post-retrieval).
        # To be safe and simple: If specific conversation, use ONLY Vector Search with Filter.
        
        if conversation_id:
            final_retriever = vector_retriever
        else:
            # Global search (Admin/Debug)
            retrievers = [vector_retriever]
            if self.bm25_retriever:
                 retrievers.append(self.bm25_retriever)

            if len(retrievers) > 1:
                final_retriever = QueryFusionRetriever(
                    retrievers,
                    retriever_weights=[0.6, 0.4],
                    similarity_top_k=5,
                    num_queries=1,
                    use_async=False, 
                    mode="reciprocal_rerank", 
                )
            else:
                final_retriever = vector_retriever

        # Manually assemble ContextChatEngine
        memory = ChatMemoryBuffer.from_defaults(token_limit=3000)
        
        return ContextChatEngine.from_defaults(
            retriever=final_retriever,
            llm=Settings.llm,
            memory=memory,
            system_prompt="You are an intelligent knowledge base assistant. Answer accurately based on the provided context.",
        )

    def add_document(self, file_path: str, conversation_id: int = None):
        try:
            from llama_index.readers.file import PDFReader
            reader = PDFReader()
            documents = reader.load_data(file=file_path)
        except Exception:
            print("PDFReader failed, falling back to default.")
            reader = SimpleDirectoryReader(input_files=[file_path])
            documents = reader.load_data()

        file_name = os.path.basename(file_path)
        for doc in documents:
            doc.metadata["file_name"] = file_name
            if conversation_id:
                doc.metadata["conversation_id"] = str(conversation_id)
            
        # Advanced Chunking Strategy
        splitter = SentenceSplitter(chunk_size=512, chunk_overlap=50)
        nodes = splitter.get_nodes_from_documents(documents)

        # Add to Vector Index (automatically updates ChromaDB)
        self.index.insert_nodes(nodes)
        
        # Rebuild/Update BM25 Retriever
        try:
             self.bm25_retriever = BM25Retriever.from_defaults(
                docstore=self.index.docstore, 
                similarity_top_k=2
            )
        except Exception as e:
            print(f"BM25 Update Failed: {e}")

        # Persist Docstore (Crucial for BM25 and metadata persistence)
        # Chroma persists itself, but we need text store for hybrid search
        self.index.storage_context.persist(persist_dir=DOCSTORE_DIR)
        
        return len(nodes)

# Singleton
rag_service = RagService()

