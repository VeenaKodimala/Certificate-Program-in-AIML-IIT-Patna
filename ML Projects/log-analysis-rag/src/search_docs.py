import hashlib
import sqlite3
import re


from logger_config import get_logger
from lexical_store import remove_stopwords
from lexical_store import DATABASE_PATH
from vector_store import collection

logger=get_logger(__name__)

def dedupe_chunks(results,verbose=True):
    '''To eliminate chunks with duplicate data, even though they are diff chunks.'''
    if verbose:
        logger.info(f"Inside dedupe_chunks: LENGTH OF RESULT: {len(results)}")
    seen={}
    kept=[]

    for item in results:
        message = " ".join(item["text"].split())
        message = re.sub(r"\d+","#", message)

        key = hashlib.sha256(message.encode("utf-8")).hexdigest()

        if verbose:
            logger.info(f"message:::: {message} --------- key::: {key}")

        if key in seen:
            seen[key]["occurances"] += 1
        else:
            item["occurances"] = 1
            seen[key] = {"occurances":1}
            kept.append(item)
    if verbose:
        logger.info(f"SEEN CHUNKS: {seen}")
        logger.info(f"LENGTH OF KEPT CHUNKS: {len(kept)}")
    return kept

def search_bm25_sqlite(query:str, limit:int = 10,verbose=True):
    """Return log chunks ranked by SQLite FTS5 BM25.

    The query is split into alphanumeric terms and joined with OR, so a chunk
    can match any term. FTS5 BM25 scores sort ascending: lower scores rank
    higher. Highlighted terms are extracted from FTS5's marked-up text.
    """
    filteredQuery = remove_stopwords(query,verbose)
    if verbose:
        logger.info(f"filteredQuery from remove_stopwords: {filteredQuery}")
    # Match terms from the original query; the stopword-filtered value above
    # is currently used for logging only.
    terms = re.findall(r"[A-Za-z0-9]+",query)
    if verbose:
        logger.info(f"terms: {terms}")

    if not terms:
        return []

    if limit < 0:
        raise ValueError("Invalid value provided for limit")

    match_qry = " OR ".join(f'"{term}"'for term in terms)  

    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """SELECT 
            chunk_id,
            file_name,
            start_line,
            end_line,
            log_category,
            text,
            -- FTS5 wraps each matched term in these control characters.
            highlight(logs_ftss, 10, char(2), char(3)) AS highlighted_text,
            bm25(logs_ftss) AS score
            from logs_ftss
            WHERE logs_ftss MATCH ?
            -- BM25 uses smaller scores for better matches.
            ORDER BY score ASC
            LIMIT ?
            """,
            (match_qry,limit),
        ).fetchall()

        
    if verbose:
        logger.info(f"Rows returned from bm25 search: {rows}")

    # Convert the database rows into the shared search-result shape and
    # recover the matched terms from FTS5's highlight markers.
    results = [{
            "chunk_id":row["chunk_id"],
            "file_name":row["file_name"],
            "start_line":row["start_line"],
            "end_line":row["end_line"],
            "log_category":row["log_category"],
            "text":row["text"],
            "matched words" : sorted(set(re.findall(r"\x02(.*?)\x03", row["highlighted_text"], flags=re.S))),
            "score":row["score"]
        } for row in rows]
    if verbose:
        logger.debug(f"Results of bm25 search: {results}")
    return results

def format_semantic_results(semantic_results,verbose=True):
    """Flatten the first query's vector-store results into the shared shape.

    Vector-store responses group each returned field by query, so index zero
    selects the result batch for this single-query search.
    """
    try:
        logger.info("Inside format_semantic_results")
        formatted=[]
        # Keep IDs, distances, metadata, and documents aligned by result index.
        for chunkid,distance,mdata,doc in zip(semantic_results["ids"][0],semantic_results["distances"][0],semantic_results["metadatas"][0],semantic_results["documents"][0]):
            formatted.append({
                "chunk_id":chunkid,
                "file_name":mdata["file_name"],
                "start_line":mdata["Start Line"],
                "end_line":mdata["End Line"],
                "log_category":mdata["log_category"],
                "text":doc
            })
        if verbose:
            logger.info(f"formatted semantic results: {formatted}")
        return formatted
    
    except Exception as e:
        logger.error(f"Exception in format_semantic_results: {e}")    


def semantic_search(search_query,limit=5,verbose=True):
    """Search the vector collection and return normalized log chunks."""
    try:
        vector_results = collection.query(
            query_texts=search_query,
            n_results=limit,
            include=["documents","metadatas","distances"]
            )
        
        if verbose:
                # The collection returns one nested result list per query.
                for chunk_id,distance,mdata in zip(vector_results["ids"][0],vector_results["distances"][0],vector_results["metadatas"][0]):
                    logger.info(f"Chunk id: {chunk_id}, file name: {mdata["file_name"]}, distance from search query: {distance}")
        formatted_vector_results=format_semantic_results(vector_results,verbose)                                         
        return formatted_vector_results
    except Exception as e:
        logger.exception("Exception in semantic_search: %s ", e)


def apply_rrf(semantic_results,bm25_results,k=60,limit=10,verbose=True):
    """Fuse ranked semantic and lexical results with reciprocal-rank scoring.

    Each appearance contributes 1 / (k + rank), so a chunk ranked highly by
    either search gets a larger combined score. ``k`` smooths rank differences.
    """
    logger.info(f"Inside apply_rrf") 
    scores={}
    chunks={}

    # Scores are rank-based rather than based on either search's raw score.
    for results in (semantic_results,bm25_results):
        for rank,item in enumerate(results,start=1):
            chunk_id=item["chunk_id"]
            scores[chunk_id] = scores.get(chunk_id,0.0)+1.0 / (k+rank)
            # Semantic results are visited first, so their payload is retained
            # when the same chunk also appears in the BM25 results.
            chunks.setdefault(chunk_id,item)

    sorted_rank_chunks = sorted(scores,key=scores.get,reverse=True)[:limit]

    if verbose:
        logger.info(f"sorted_rank_chunks: {sorted_rank_chunks}")

    # Copy each retained result and attach its fused score without mutating the
    # original result dictionaries.
    return [{**chunks[cid], "rrf_score": scores[cid]} for cid in sorted_rank_chunks] 










                       
                       
    
        
    


