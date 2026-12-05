"""Run the configured indexing step followed by an example hybrid search."""

from log_processing import logger
from config_reader import config
from search_docs import search_bm25_sqlite, semantic_search,apply_rrf
from vector_store import process_All_files

FILE_CHANGED = config.getboolean("INDEXING","file_changed",fallback=False)
logger.info(f"FILE_CHANGED: {FILE_CHANGED}")

EMBEDDING_MODEL_CHANGED=config.getboolean("EMBEDDING","embedding_model_changed",fallback="False")
logger.info(f"EMBEDDING_MODEL_CHANGED: {EMBEDDING_MODEL_CHANGED}")

def callManager():
     """Reindex when configured, then combine lexical and semantic rankings."""
     logger.info(f"Inside callManager:FILE_CHANGED: {FILE_CHANGED}, EMBEDDING_MODEL_CHANGED: {EMBEDDING_MODEL_CHANGED}")
     if FILE_CHANGED or EMBEDDING_MODEL_CHANGED:
          process_All_files(root_dir="log_files",chunk_size=1000,chunk_overlap=150,verbose=False) 
     query="nature_of_facility"     
     logger.info(f"Search query: {query}")
     bm25_result=search_bm25_sqlite(query,10,False)
     logger.info(f"chunks from bm25 search:: {bm25_result}")   
     semantic_result = semantic_search(query,5,False)
     logger.info(f"chunks from semantic search:: {semantic_result}") 

     rrf_chunks = apply_rrf(semantic_result,bm25_result,60,10,True)
     logger.info(f"Result on applyimg rrf on bm25 and semantic retrieved chunks: {rrf_chunks}")

if __name__ == "__main__":
     callManager()     