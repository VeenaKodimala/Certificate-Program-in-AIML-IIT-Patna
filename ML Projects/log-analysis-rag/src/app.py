
import streamlit as st
from logger_config import get_logger

logger = get_logger(__name__)

st.set_page_config(page_title="Log Analysis Agent")
st.title("Log Analyser")

user_query = st.text_input("Ask a question about the logs")

if st.button("Ask"):
    if not user_query.strip():
        st.warning("Please enter a question.")
    else:
        try:
            with st.spinner("Searching logs..."):
                from main import callManager
                answer = callManager(user_query.strip())

            st.markdown(answer)

        except Exception as e:
            logger.exception("Error while processing the query")
            st.error(f"Something went wrong: {e}")
