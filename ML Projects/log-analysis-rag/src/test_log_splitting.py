"""Manual smoke checks for splitting and the configured indexing/search flow."""

from log_processing import logText_splitter1
from main import callManager
from logger_config import get_logger

logger = get_logger(__name__)

def test_log_splitter():
    """Log the chunks produced from a small sample; no assertions are made."""
    sample_logs="""2026-10-20 10:00:01 INFO Service started
    2026-10-20 10:00:05 ERROR Database connection failed
    2026-10-20 10:00:06 INFO Retrying connection
    """

    logger.info("Running test_log_splitter")
    chunks = logText_splitter1(sample_logs,"serverlogs",50,10)
    logger.info("Chunks: %s", chunks)

def test_index_logFiles():
    """Run the configured indexing and search flow; no assertions are made."""
    logger.info("Running test_index_logFiles")
    callManager()
    


if __name__ == "__main__":
    test_index_logFiles()    
