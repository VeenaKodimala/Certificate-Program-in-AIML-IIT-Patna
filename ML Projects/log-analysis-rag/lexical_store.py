import sqlite3
from pathlib import Path
import re
import bm25s

from logger_config import get_logger
from vector_store import config

logger = get_logger(__name__)

CUSTOM_STOPWORDS = config.get("STOPWORDS","CUSTOM_STOPWORDS",fallback={"the", "a", "an","is", "are", "was", "were","of", "to", "for","with", "from", "by"})
logger.info(f"CUSTOM_STOPWORDS: {CUSTOM_STOPWORDS}")

IMP_WORDS = config.get("IMPORTANTWORDS","IMPORTANT_WORDS",fallback={"not", "no", "without","error", "failed", "failure","null", "none"})
logger.info(f"IMP_WORDS: {IMP_WORDS}")


DATABASE_PATH = f"{Path(__file__).resolve().parent}/log_DB_store/sqlit3LogDB.db"
logger.debug("DATABASE_PATH: %s", DATABASE_PATH)

def remove_stopwords(text,verbose=False):
    if verbose:
        logger.info(f"text in remove_stopwords: {text}")
        words=text.split()
        logger.info(f"words:: {words}")

        filtered_text= " ".join(
            word for word in words
            if word.lower() not in CUSTOM_STOPWORDS 
            or word.lower() in IMP_WORDS)

        if verbose:
            logger.info(f"filtered_text: {filtered_text}")

        return filtered_text





def initialise_fts_db():
    """Create a persistant FTS5 table if does noyt exists already."""
    logger.debug("Initialising FTS5 table in %s", DATABASE_PATH)
    conn = sqlite3.connect(DATABASE_PATH)

    try:
        conn.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS logs_ftss USING FTS5(
        chunk_id UNINDEXED,
        file_id UNINDEXED,
        start UNINDEXED,
        end UNINDEXED,
        start_line UNINDEXED,
        end_line UNINDEXED,
        version UNINDEXED,
        file_name UNINDEXED,
        file_path UNINDEXED,
        log_category UNINDEXED,
        text
        )""")

        conn.commit()
    finally:
        conn.close()

def insert_chunks(file_id,file_name,file_path,log_category,chunks,verbose=True):
    """Insert chunks into the sql FTS table, the same that are inserted into vector DB."""

    if not chunks:
        logger.error("Cannot index empty chunk list for file_id=%s (%s)", file_id, file_name)
        raise ValueError("Cannot index empty chunk list.")

    try:
        initialise_fts_db()
        
        conn = sqlite3.connect(DATABASE_PATH)

        conn.execute("BEGIN IMMEDIATE")
        result = conn.execute("""SELECT COALESCE(MAX(VERSION),0) FROM logs_ftss WHERE file_id = ?""", (file_id,)).fetchone()
    
        if verbose:
            logger.debug("version fetch result: %s", result)
    
        current_version = result[0]+1
    
        rows=[] 
    
        for id,chunk in enumerate(chunks):
            metadata = chunk["meta_data"].copy()
            filtered_text = remove_stopwords(chunk["text"])
            #logger.info(f"filtered_text in insert_chunks: {filtered_text}")

            rows.append((
                f"{file_id}_{id}",
                file_id,
                metadata["Start Index"],
                metadata["End Index"],
                metadata["Start Line"],
                metadata["End Line"],
                current_version,
                file_name,
                file_path,
                log_category,
                chunk["text"]
            ))   

        if verbose:
            logger.debug("length of rows: %s", len(rows))
    
        conn.executemany("""INSERT INTO logs_ftss(
                    chunk_id,
                    file_id,
                    start,
                    end,
                    start_line,
                    end_line,
                    version,
                    file_name,
                    file_path,
                    log_category,
                    text
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)""", rows)

        conn.commit()

    except Exception as e:
            logger.exception("Failed inserting chunks into FTS table for file_id=%s", file_id)
            conn.rollback()
            raise        

    insertCheckResult = conn.execute("""SELECT COUNT(*) FROM logs_ftss WHERE file_id = ? AND version = ?""",(file_id,current_version)).fetchall()

    versionResult = conn.execute("""SELECT COUNT(*) FROM logs_ftss WHERE file_id = ? """,(file_id)).fetchall()    

    if verbose:
        logger.debug("insertCheckResult: %s", insertCheckResult)
        logger.info(f"versionResult: {versionResult}")
        
    if insertCheckResult:
        conn.execute("""DELETE FROM logs_ftss where file_id = ? and CAST(version AS INTEGER) < ?""",(file_id,current_version))
        logger.info("Inserted %d chunks into FTS table for %s (version %s)", len(chunks), file_name, current_version)
    
    conn.close()
    return insertCheckResult



def search_bm25_sqlite(query:str, limit:int = 10):
    """Return log chunks ranked by SQLite FTS5 BM25."""
    filteredQuery = remove_stopwords(query,True)
    logger.info(f"filteredQuery from remove_stopwords: {filteredQuery}")
    terms = re.findall(r"[A-Za-z0-9]+",query)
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
            bm25(logs_ftss) AS score
            from logs_ftss
            WHERE logs_ftss MATCH ?
            ORDER BY score ASC
            LIMIT ?
            """,
            (match_qry,limit),
        ).fetchall()

    logger.info(f"Rows returned from bm25 search: {rows}")

    results = [{
            "chunk_id":row["chunk_id"],
            "file_name":row["file_name"],
            "start_line":row["start_line"],
            "end_line":row["end_line"],
            "log_category":row["log_category"],
            "text":row["text"],
            "score":row["score"]
        } for row in rows]
    logger.debug(f"Results of bm25 search: {results}")
    return results






        











