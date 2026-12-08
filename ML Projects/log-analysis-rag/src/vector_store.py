import os

# Set before loading the embedding stack so Hugging Face sees the setting.
os.environ["HF_HUB_DISABLE_XET"] = "1"
import logging
from pathlib import Path
import hashlib
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

from config_reader import config
from log_processing import logText_splitter
from lexical_store import insert_chunks
from logger_config import get_logger


logger = get_logger(__name__)

#Setting the logger levels of the imported libs as warning.
logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
logging.getLogger("chromadb").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)

EMBEDDING_MODEL = config.get("EMBEDDING","model_name",fallback="BAAI/bge-m3")
logger.info(f"Embedding model loaded from config: {EMBEDDING_MODEL}")

# Persist the collection under the project root across runs.
chromaClient = chromadb.PersistentClient(f"{Path(__file__).resolve().parent.parent}/log_DB_store")
logger.info("Chroma persistent client initialised")



# Chroma uses this embedding function for both stored documents and queries.
embeddingFunc = SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)
logger.info(f"Embedding function loaded: {EMBEDDING_MODEL}")

# Reuse the named collection if it already exists; new collections use cosine distance.
collection = chromaClient.get_or_create_collection(name="LogsRepo",embedding_function=embeddingFunc,metadata={"hnsw:space":"cosine"})
logger.info("Collection ready: LogsRepo")


def get_existing_version(file_id,verbose=True) -> int:
        """Return the next version number based on this file's stored chunks."""
        existChunks = collection.get(where={"file_id":file_id},include=["metadatas"])
    
        versions = [metadata["version"] 
                    for metadata in existChunks["metadatas"]
                    if metadata["version"] is not None]
        logger.info(f"versions of {file_id} in collection: {versions}")

        maxPrevVersion = max(versions) if versions else None
        if verbose:
             logger.debug("maxPrevVersion: %s", maxPrevVersion)
    
        nxtVersion = (maxPrevVersion if maxPrevVersion else 0) + 1
        if verbose:
             logger.debug("nxtVersion: %s", nxtVersion)

        return nxtVersion

def process_each_file(file_path,chunk_size,chunk_overlap,verbose=True):
    """Chunk and index one file in Chroma and SQLite; return its chunk count.

    The stores are updated sequentially, not in a shared transaction. A failure
    in the SQLite step can therefore occur after Chroma has been updated.
    """
    path = Path(file_path)
    if verbose:
            logger.debug("path: %s", path)

    if not path.is_file():
        logger.error("Log file not found: %s", path)
        raise FileNotFoundError(f"Log file not found: {path}")

    # Replace undecodable bytes so a malformed UTF-8 sequence does not stop indexing.
    log_text = path.read_text(encoding="utf-8",errors="replace")

    # The immediate parent directory supplies the category.
    log_category = str(path.parent.name)
    if verbose:
        logger.debug("log_category: %s", log_category)
        logger.debug("path.name: %s", path.name)
        logger.debug("path.resolve(): %s", path.resolve())


    chunks = logText_splitter(text=log_text,fileName=str(path.name),chunkSize=chunk_size,chunkOverlap=chunk_overlap,verbose=False)

    if verbose:
         logger.debug("No.of chunks returned for %s: %d", file_path, len(chunks))

    # Hash the resolved path to distinguish files with the same name in
    # different directories; only the first 16 hex characters are stored.
    file_id=hashlib.sha256(
        str(path.resolve()).encode("utf-8")
    ).hexdigest()
    if verbose:
        logger.debug("file_id (16 chars) for %s: %s", file_path, file_id[:16])
    file_id = file_id[:16]

    currentVersion = get_existing_version(file_id=file_id,verbose=True)
    if verbose:
             logger.debug("currentVersion %s", currentVersion)

    ids=[]
    metadatas=[]
    documents=[]

    # Both indexes use file_id plus the chunk's position as the chunk ID.
    # Reindexing can therefore replace existing Chroma records with upsert.
    for id,chunk in enumerate(chunks):
         ids.append(f"{file_id}_{id}")
         documents.append(chunk["text"])

         metadata = chunk["meta_data"].copy()
         metadata["file_id"]=file_id
         metadata["file_name"]=path.name
         metadata["file_path"]=str(path.resolve())
         metadata["log_category"]=log_category
         metadata["version"]=currentVersion

         metadatas.append(metadata)

    if verbose:
         logger.debug("len(ids)=%d, len(metadatas)=%d, len(documents)=%d", len(ids), len(metadatas), len(documents))
                    
    if ids:
         collection.upsert(
              ids=ids,
              documents=documents,
              metadatas=metadatas
         )

    checkChunks = collection.get(
         where={
              "$and":[
                   {"file_id":file_id},
                    {"version":currentVersion}
              ]
         },
         include=["metadatas"]
    )     

    updatedVersion = get_existing_version(file_id=file_id)
    logger.info(f"Current version of {file_id} after inserting updated chunks in collection: {updatedVersion}" )

    # Only delete the immediately preceding version after the new version's
    # stored chunk count matches. Upsert may already have replaced old IDs.
    if len(checkChunks["ids"]) == len(ids):
         logger.info("Insert into collection completed successfully for %s (version %s)", path.name, currentVersion)
         prevVersion = currentVersion - 1

         collection.delete(
              where={
                   "$and":[
                        {"file_id":file_id},
                    {"version":prevVersion}
                   ]
              }
         )
    else:
         logger.warning("Chunk count mismatch for %s: expected %d, found %d. Previous version retained.", path.name, len(ids), len(checkChunks["ids"]))

    sql_insert_result,sql_updated_version=insert_chunks(file_id=file_id,file_name=path.name,file_path=file_path,log_category=log_category,chunks=chunks,verbose=True)
    if verbose:
         logger.debug(f"sql_updated_version: {sql_updated_version}, sql_insert_result: {sql_insert_result}")
             
    return len(chunks)     


def process_All_files(
        root_dir:str = "resources",
        chunk_size:int = 1000,
        chunk_overlap:int = 150,
        verbose=True

) -> dict:
    """Index files recursively under resources/root_dir and return per-file counts.

    Failures are logged per file so processing can continue for other files;
    failed files are omitted from the returned mapping.
    """
    if verbose:
         logger.debug("Path(__file__).resolve().parent: %s", Path(__file__).resolve().parent)
         logger.debug("root: %s", Path(__file__).resolve().parent / root_dir)
    root = Path(__file__).resolve().parent.parent /"resources"/ root_dir
    if verbose:
         logger.info("Root Directory: %s", root)
         

    if not root.is_dir():
        logger.error("Logs directory not found: %s", root)
        raise NotADirectoryError(f"Logs directory not found: {root}")

    total_chunks=0
    results={}

    # Sort recursive traversal for a deterministic processing order.
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue

        try:
            count = process_each_file(file_path=str(path),chunk_size=chunk_size,chunk_overlap=chunk_overlap)
            total_chunks = total_chunks + count
            results[str(path)]=count
            if verbose:
                 logger.info("Indexed file in vector DB: %s present in %s. Chunks returned: %d", path.name, path.resolve(), count)
                  

        except Exception as e:
             logger.exception("Failed inserting chunks: %s :: %s", path, e)

        if verbose:
             logger.debug("Total chunks: %d", total_chunks)

        
    if verbose:
         logger.info("Total chunks: %d, len(results): %d", total_chunks, len(results))
                  
    return results    

  
     



         


    

    










