from __future__ import annotations

import os
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

# Load project .env so ADMIN_API_KEY matches the API server
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

API_PORT = os.getenv("API_PORT", "8080")
API_URL = os.getenv("API_URL", f"http://localhost:{API_PORT}")
API_KEY = os.getenv("ADMIN_API_KEY", "")

HEADERS = {"x-api-key": API_KEY}


def upload_page() -> None:
    st.header("Document Upload")
    uploaded_file = st.file_uploader("Upload PDF, DOCX, or TXT", type=["pdf", "docx", "txt"])
    if uploaded_file is not None:
        with st.spinner("Uploading document..."):
            response = requests.post(
                f"{API_URL}/documents/upload",
                files={"file": (uploaded_file.name, uploaded_file.getvalue())},
                headers=HEADERS,
                timeout=120,
            )
            if response.status_code == 200:
                data = response.json()
                st.success(f"Uploaded {data['filename']} with {data['ingested_chunks']} chunks.")
            else:
                st.error(response.text)


def chat_page() -> None:
    st.header("RegIntel Chat")
    query = st.text_area("Ask a regulatory question", height=120)
    if st.button("Submit") and query.strip():
        with st.spinner("Generating answer..."):
            response = requests.post(
                f"{API_URL}/query",
                json={"query": query},
                headers=HEADERS,
                timeout=180,
            )
            if response.status_code == 200:
                payload = response.json()
                st.markdown("### Answer")
                st.write(payload["answer"])
                st.markdown("### Citations")
                for citation in payload["citations"]:
                    st.write(citation)
            else:
                st.error(response.text)


def evaluation_dashboard() -> None:
    st.header("Evaluation Dashboard")
    st.markdown("This page summarizes basic system metrics.")
    response = requests.get(f"{API_URL}/metrics", headers=HEADERS, timeout=30)
    if response.status_code == 200:
        metrics = response.json()
        st.metric("Chunk Count", metrics.get("document_count", 0))
        st.metric("Vector Count", metrics.get("vector_count", 0))
        st.metric("Corpus Version", metrics.get("corpus_version", 0))
        st.text(f"Environment: {metrics.get('environment')}")
    else:
        st.error("Unable to load metrics")

    health = requests.get(f"{API_URL}/health", headers=HEADERS, timeout=30)
    if health.status_code == 200:
        st.json(health.json())


def main() -> None:
    st.sidebar.title("RegIntel RAG")
    page = st.sidebar.selectbox("Navigate", ["Chat", "Upload", "Evaluation"])
    if page == "Chat":
        chat_page()
    elif page == "Upload":
        upload_page()
    else:
        evaluation_dashboard()


if __name__ == "__main__":
    main()
