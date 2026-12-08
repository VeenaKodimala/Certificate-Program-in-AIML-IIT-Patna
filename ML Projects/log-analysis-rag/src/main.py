"""Run the configured indexing step followed by an example hybrid search."""

from log_processing import logger
from config_reader import config
from search_docs import search_bm25_sqlite, semantic_search,apply_rrf,dedupe_chunks
from vector_store import process_All_files
from rerank import rerank
from llm_initialization import generate_answer

FILE_CHANGED = config.getboolean("INDEXING","file_changed",fallback=False)
logger.info(f"FILE_CHANGED: {FILE_CHANGED}")

EMBEDDING_MODEL_CHANGED=config.getboolean("EMBEDDING","embedding_model_changed",fallback="False")
logger.info(f"EMBEDDING_MODEL_CHANGED: {EMBEDDING_MODEL_CHANGED}")

def callManager():
     """Reindex when configured, then combine lexical and semantic rankings."""
     logger.info(f"Inside callManager:FILE_CHANGED: {FILE_CHANGED}, EMBEDDING_MODEL_CHANGED: {EMBEDDING_MODEL_CHANGED}")
     if FILE_CHANGED or EMBEDDING_MODEL_CHANGED:
          process_All_files(root_dir="log_files",chunk_size=1000,chunk_overlap=150,verbose=False) 

     query=input("Question:: ").strip()
     logger.info(f"Search query: {query}")


     bm25_result=search_bm25_sqlite(query,50,False)
     logger.info(f"chunks from bm25 search:: \n{bm25_result}")   
     bm25_result_deduped = dedupe_chunks(bm25_result)
     logger.info(f"chunks from bm25 search deduped:: \n{bm25_result_deduped}") 
     logger.info(f"length of chunks from bm25 search deduped:: \n{len(bm25_result_deduped)}") 



     semantic_result = semantic_search(query,50,False)
     logger.info(f"chunks from semantic search:: \n{semantic_result}") 
     semantic_result_deduped = dedupe_chunks(semantic_result)
     logger.info(f"chunks from semantic search deduped:: \n{semantic_result_deduped}") 
     logger.info(f"length of chunks from semantic search deduped:: \n{len(semantic_result_deduped)}") 

     #rrf_chunks = apply_rrf(semantic_result,bm25_result,60,15,False)
     rrf_chunks = apply_rrf(semantic_result_deduped,bm25_result_deduped,60,15,False)
     logger.info(f"Result on applyimg rrf on bm25 and semantic retrieved chunks: \n{rrf_chunks}")

     rerank_results = rerank(query,rrf_chunks,10,False)
     logger.info(f"Results from rerank: \n{rerank_results}")

     llm_answer = generate_answer(query,rerank_results,True)
     logger.info(f"llm_answer: {llm_answer}")


if __name__ == "__main__":
     callManager()     