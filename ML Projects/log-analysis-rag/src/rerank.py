from sentence_transformers import CrossEncoder
from config_reader import config
from logger_config import get_logger


RERANK_MODEL=config.get("RERANKING MODEL","RERANK_MODEL",fallback="BAAI/bge-reranker-v2-m3")
logger=get_logger(__name__)

_reranker=None

def get_reranker():
    global _reranker
    if _reranker is None:
        _reranker = CrossEncoder(RERANK_MODEL,max_length=512)
    return _reranker

def rerank(question,chunks,top_n=5,verbose=True):
    if not chunks:
        return []
    pairs = [(question, c["text"]) for c in chunks]
    if verbose:
            logger.info(f"pairs: {pairs}")
    scores = get_reranker().predict(pairs)
    if verbose:
            logger.info(f"scores: {scores}")

    ranked = sorted(zip(chunks,scores),key=lambda p: p[1],reverse=True)
    if verbose:
        logger.info(f"ranked: {ranked}")
    ranked_result = [{**c,"rerank_score":float(s)} for c,s in ranked[:top_n]]  
    if verbose:
         logger.info(f"ranked_result: {ranked_result}")
    return ranked_result








