# Document Q&A — run with: streamlit run app.py

from __future__ import annotations

import streamlit as st

from document_qa.classic_qa import ClassicDocumentQA
from document_qa.config import RETRIEVAL_TOP_K
from document_qa.highlight import highlight_query_words
from document_qa.pdf_loader import extract_text_from_pdf

st.set_page_config(page_title="Document Q&A", page_icon="📄", layout="centered")

# Yellow highlight for query terms in excerpts (used with highlight_query_words + unsafe_allow_html).
st.markdown(
    """
<style>
mark { background-color: #fff3a0; padding: 0 2px; border-radius: 2px; }
</style>
""",
    unsafe_allow_html=True,
)

st.title("Document Q&A")
st.caption("Answers are taken from your PDF only. Runs on your computer; no paid AI API.")

# Streamlit reruns this file often; session_state keeps the BM25 index until you upload a new PDF.
if "qa" not in st.session_state:
    st.session_state.qa = ClassicDocumentQA()
if "doc_loaded" not in st.session_state:
    st.session_state.doc_loaded = False
if "last_upload_key" not in st.session_state:
    st.session_state.last_upload_key = None

qa: ClassicDocumentQA = st.session_state.qa

with st.sidebar:
    st.header("How it works")
    st.caption(
        "A **passage** = a small slice of your PDF text (~250 words), not a “page”. "
        "Splitting helps the app find the right place quickly."
    )
    st.markdown(
        f"""
        1. Read text from the PDF (`pypdf`).
        2. Split into overlapping **passages** (~200–300 words each).
        3. **BM25** search → keep the **{RETRIEVAL_TOP_K}** passages that best match your question.
        4. Show the **best excerpt**, highlight question words, list those passages below for context.
        """
    )
    st.divider()
    st.caption("Python · Streamlit · pypdf · rank-bm25 · NumPy")

uploaded = st.file_uploader("Upload a PDF", type=["pdf"])

if uploaded is None:
    st.session_state.last_upload_key = None
    st.session_state.doc_loaded = False
    qa.load_document_text("", None)

if uploaded is not None:
    data = uploaded.getvalue()
    # Same name + size ⇒ same upload; avoids rebuilding the index on every rerun.
    upload_key = (uploaded.name, len(data))
    if st.session_state.last_upload_key != upload_key:
        try:
            text = extract_text_from_pdf(data)
        except Exception as e:
            st.error(f"Could not read PDF: {e}")
            st.session_state.doc_loaded = False
            st.session_state.last_upload_key = upload_key
        else:
            st.session_state.last_upload_key = upload_key
            if not text:
                st.warning("No text in this PDF. Try a file with selectable text (not a scan).")
                st.session_state.doc_loaded = False
                qa.load_document_text("", None)
            else:
                n = qa.load_document_text(text, source_name=uploaded.name)
                st.session_state.doc_loaded = n > 0
                st.success(f"Loaded **{uploaded.name}** — split into **{n} passages** for search.")
    elif st.session_state.doc_loaded and qa.source_name == uploaded.name:
        st.info(f"Active file: **{uploaded.name}** ({len(qa.chunks)} passages). Upload again to replace.")

question = st.text_input(
    "Question",
    placeholder="Example: What is the last date to apply?",
    disabled=not st.session_state.doc_loaded,
)

if st.button("Search document", disabled=not st.session_state.doc_loaded or not question.strip()):
    q = question.strip()
    with st.spinner("Searching the document for the best matching passages…"):
        result = qa.answer(q)

    if result.get("message"):
        if result.get("answer"):
            st.info(result["message"])
        else:
            st.warning(result["message"])

    if result.get("answer"):
        st.subheader("Answer (from your PDF)")
        st.caption("Short excerpt picked from the best-matching passage — not AI-generated.")
        st.markdown(highlight_query_words(result["answer"], q), unsafe_allow_html=True)
        score = result.get("bm25_score")
        mx = result.get("bm25_max_score")
        ids = result.get("chunk_indices", [])
        if score is not None and mx is not None:
            st.caption(
                f"Match strength (best passage): **{score:.3f}** · strongest hit in this file: **{mx:.3f}** · "
                f"passage slice # {ids} (internal order, not page numbers)"
            )
        else:
            st.caption(f"Passage slice # {ids} (internal order, not page numbers)")

        top_plain = result.get("top_chunks_plain") or []
        if top_plain:
            st.subheader("Same search — full passages for context")
            st.caption(f"We kept the **{len(top_plain)}** passages that looked most relevant; open any to read the full text.")
            for rank, ch in enumerate(top_plain, start=1):
                with st.expander(f"Passage {rank} of {len(top_plain)} (full text)"):
                    st.markdown(highlight_query_words(ch, q), unsafe_allow_html=True)

st.divider()
st.caption("Local processing only — your file stays on your machine.")
