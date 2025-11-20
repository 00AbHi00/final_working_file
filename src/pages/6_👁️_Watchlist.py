import streamlit as st

st.info('Go to watchlist to get automated messages when your stocks reach alert prices you set  ')

st.markdown(
    """
    <div style="display: flex; justify-content: center;">
        <a href="http://localhost:8000" target="_blank" style="width: 80%;">
            <button style="
                width: 100%;
                padding: 0.75em;
                font-size: 1.1em;
                background-color: #ff4b4b;
                color: white;
                border: none;
                border-radius: 6px;
                cursor: pointer;
            ">
                Go to watchlist
            </button>
        </a>
    </div>
    """,
    unsafe_allow_html=True
)
