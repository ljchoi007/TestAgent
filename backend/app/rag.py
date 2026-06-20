# backend/app/rag.py
from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, StorageContext
from llama_index.vector_stores.postgres import PGVectorStore
 
vector_store = PGVectorStore.from_params(
    database="agent", host="localhost", port=5432,
    user="agent", password="agent",
    table_name="documents", embed_dim=1536,
)
 
_index = None
 
def get_index():
    global _index
    if _index is None:
        storage = StorageContext.from_defaults(vector_store=vector_store)
        _index = VectorStoreIndex.from_vector_store(
            vector_store=vector_store, storage_context=storage,
        )
    return _index
 
def ingest_folder(folder: str):
    docs = SimpleDirectoryReader(folder).load_data()
    storage = StorageContext.from_defaults(vector_store=vector_store)
    VectorStoreIndex.from_documents(docs, storage_context=storage)
 
def retrieve_context(query: str, k: int = 4) -> str:
    retriever = get_index().as_retriever(similarity_top_k=k)
    nodes = retriever.retrieve(query)
    return "\n\n".join(n.text for n in nodes)