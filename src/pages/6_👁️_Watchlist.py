import streamlit as st

# Redirect to external URL
st.markdown(
    """
    <meta http-equiv="refresh" content="0; url=http://localhost:8000">
    """,
    unsafe_allow_html=True
)
st.stop()