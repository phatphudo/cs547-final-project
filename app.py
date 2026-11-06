"""Streamlit chat interface for BayRent Chat."""

import streamlit as st

from bayrent.assistant import answer
from bayrent.store import initialize, stats

st.set_page_config(page_title="BayRent Chat", page_icon="🏠")
initialize()
st.title("🏠 BayRent Chat")
st.caption("AI rental finder prototype for the South Bay.")

with st.sidebar:
    st.subheader("Search settings")
    method = st.radio("Retrieval approach", ["vector", "keyword"], horizontal=True)
    st.info(
        f"Sample corpus: {stats()['count']} listings across {', '.join(stats()['cities'])}."
    )
    st.markdown(
        "Use cities, rent, room type, bedrooms, pet policy, or smoking policy in your request."
    )

if "messages" not in st.session_state:
    st.session_state.messages = []
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Describe the rental you need…"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    result = answer(prompt, method=method)
    with st.chat_message("assistant"):
        st.markdown(result["answer"])
        if result.get("note"):
            st.caption(result["note"])
    st.session_state.messages.append({"role": "assistant", "content": result["answer"]})
