from sentence_transformers import CrossEncoder
from config_reader import config

encoding_model=config.get("RERANKING MODEL","RERANK_MODEL",fallback="BAAI/bge-reranker-v2-m3")

_reranker=None



