import sqlite3
from pathlib import Path
from config_reader import config

from logger_config import get_logger

logger = get_logger(__name__)

CUSTOM_STOPWORDS = config.get("STOPWORDS","CUSTOM_STOPWORDS",fallback={"the", "a", "an","is", "are", "was", "were","of", "to", "for","with", "from", "by"})
logger.info(f"CUSTOM_STOPWORDS: {CUSTOM_STOPWORDS}")

IMP_WORDS = config.get("IMPORTANTWORDS","IMPORTANT_WORDS",fallback={"not", "no", "without","error", "failed", "failure","null", "none"})
logger.info(f"IMP_WORDS: {IMP_WORDS}")


DATABASE_PATH = f"{Path(__file__).resolve().parent.parent}/log_DB_store/sqlit3LogDB.db"
logger.debug("DATABASE_PATH: %s", DATABASE_PATH)

def remove_stopwords(text,verbose=False):
    """Filter configured stopwords while retaining configured important words.

    Currently filtering and the return value are inside the verbose branch;
    with verbose=False this function returns None.
    """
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
    """Create the persistent FTS5 table if it does not already exist."""
    logger.debug("Initialising FTS5 table in %s", DATABASE_PATH)
    conn = sqlite3.connect(DATABASE_PATH)

    try:
        # Only text is indexed for full-text search; the other fields are
        # stored alongside it to identify and locate each chunk.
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
    """Insert a version of a file's chunks into the SQLite FTS index.

    Chunk IDs match those used by the vector store. The insert is committed
    before the previous-version cleanup is attempted.
    """

    if not chunks:
        logger.error("Cannot index empty chunk list for file_id=%s (%s)", file_id, file_name)
        raise ValueError("Cannot index empty chunk list.")

    try:
        initialise_fts_db()
        
        conn = sqlite3.connect(DATABASE_PATH)

        # Acquire the write lock before reading the maximum version so another
        # writer cannot choose the same next version concurrently.
        conn.execute("BEGIN IMMEDIATE")
        result = conn.execute("""SELECT COALESCE(MAX(VERSION),0) FROM logs_ftss WHERE file_id = ?""", (file_id,)).fetchone()
    
        if verbose:
            logger.debug("version fetch result: %s", result)
    
        current_version = result[0]+1
    
        rows=[] 
    
        for id,chunk in enumerate(chunks):
            metadata = chunk["meta_data"].copy()
            # The FTS row below stores the original text, not this value.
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

    versionResult = conn.execute("""SELECT version FROM logs_ftss WHERE file_id = ? """,(file_id)).fetchall()    

    if verbose:
        logger.debug("insertCheckResult: %s", insertCheckResult)
        logger.info(f"versionResult: {versionResult}")
        
    # fetchall() returns a row even when COUNT(*) is zero. This cleanup is
    # issued after the insert commit, but is not explicitly committed before
    # the connection is closed.
    if insertCheckResult:
        conn.execute("""DELETE FROM logs_ftss where file_id = ? and CAST(version AS INTEGER) < ?""",(file_id,current_version))
        logger.info("Inserted %d chunks into FTS table for %s (version %s)", len(chunks), file_name, current_version)
    
    conn.close()
    return insertCheckResult,versionResult









        











