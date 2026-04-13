
# 📄 Document Q&A System

##  Overview
This project implements a **Document Question Answering (Q&A) system** using **BM25-based Information Retrieval**, without relying on any external APIs. The entire system runs locally.

Users can upload a **PDF document** and ask questions related to its content. The system extracts text from the PDF using **pypdf**, processes it into **overlapping chunks (approximately 200–300 words each)**, and applies **BM25 ranking (via rank-bm25)** to identify the most relevant sections.

For each query, the **top 5 highest-scoring chunks** are retrieved, and the **most relevant sentence(s)** are selected and returned as the final answer. The system ensures that responses are strictly derived from the uploaded document.

---

## Key Functionalities
- **Highlighting of query keywords** in the retrieved text  
- **Handling of low-relevance queries** with a fallback response: *"Answer not found in document"*  

---

## Objective
This project is designed to demonstrate a clear understanding of **Information Retrieval techniques** by building a **fully local, efficient, and reliable document-based Q&A system**.

### Tech stack

- **Python**: 3.12.4
- **Streamlit**: web UI (upload, question, results)
- **pypdf**: PDF → plain text
- **rank-bm25**: BM25 ranking (`BM25Okapi`, `get_top_n`)
- **NumPy**: score ordering / array helpers
- **LLM / cloud APIs**: **None** (by design—meets “no external API” constraint)

---

### Project files

- `app.py` — Streamlit entrypoint; file upload, question input, answer + highlighted **passages** (same retrieval units as `chunking.py`; the UI uses the word *passage* for clarity)
- `requirements.txt` — Python dependencies
- `document_qa/__init__.py` — marks `document_qa` as a package; exports `ClassicDocumentQA`
- `document_qa/config.py` — chunk size, overlap, `RETRIEVAL_TOP_K`, `BM25_MIN_SCORE` (single place to tune behaviour)
- `document_qa/pdf_loader.py` — reads PDF bytes → one string (all pages)
- `document_qa/chunking.py` — splits text into overlapping **word** chunks
- `document_qa/classic_qa.py` — builds BM25 index, `get_top_n`, threshold check, sentence selection
- `document_qa/highlight.py` — HTML-escape text + `<mark>` for query terms (safe display in Streamlit)

---

## Setup instructions (step by step)

### 1) Create a virtual environment (recommended)

```bash
py -m venv .venv
```

**Windows (PowerShell)** — activate:

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

If PowerShell blocks scripts:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

(or use `cmd` and `.\.venv\Scripts\activate.bat`)

### 2) Install dependencies

```bash
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

If `py` is not available, use `python` or `python3` instead.

### 3) How to run the Streamlit app

```bash
streamlit run app.py
```

### 4) Open the app

The terminal prints a URL  (usually **http://localhost:8501**). Upload a PDF with **selectable text**, enter a question, click **Search document**.

### Output (what you should see)

- **Terminal:** Streamlit logs and a line like `Local URL: http://localhost:8501` (you may also see “You can now view your Streamlit app in your browser”).
- **Browser — after upload:** A green success message with the PDF name and how many **passages** the text was split into (for search).
- **Browser — after Search:** Either **Answer (from your PDF)** (highlighted excerpt) plus **Same search — full passages for context** (expanders—up to **5**, or fewer if the document is small), or a yellow **Answer not found in document** if the match is too weak. The caption line shows **match strength** and internal **passage slice** numbers (not page numbers).

---

## Configuration

Tuning is done in **`document_qa/config.py`** (no environment variables required):

| Variable | Role |
|----------|------|
| `CHUNK_SIZE_WORDS` | Words per chunk (~**200–300**; default **250**) |
| `CHUNK_OVERLAP_WORDS` | Overlap between chunks (default **50**) |
| `RETRIEVAL_TOP_K` | How many chunks BM25 returns via `get_top_n` (default **5**; fewer if the PDF has fewer chunks) |
| `BM25_MIN_SCORE` | Below this → **“Answer not found in document.”** |

Optional port (PowerShell):

```powershell
$env:STREAMLIT_SERVER_PORT="8502"
streamlit run app.py
```

---

## Application usage (Streamlit)

This app is **not** a REST API by default; interaction is through the **browser UI**.

### Typical flow

1. **Upload** a `.pdf` file.
2. Type a **question** (e.g. *“What is the deadline?”*).
3. Click **Search document**.

### Example outcome (conceptual)

| UI area | What you see |
|---------|----------------|
| **Answer (from your PDF)** | One or two sentences from the PDF, with **highlighted** query words |
| **Caption** | **Match strength** (BM25-based) + internal passage slice indices (not page numbers) |
| **Same search — full passages for context** | Expandable sections; each passage shown with **highlights** |
| **No match** | Warning: **Answer not found in document.** |

**Wording:** The UI says **passage**; the Python code and `config.py` still use **chunk** for the same idea (split text + BM25 retrieval). No code rename is required.

Example question:

```text
When is the application deadline?
```

Example answer shape (content depends on your PDF):

```text
Applications must be submitted before 30 April 2025.
```

(with words like *application*, *April*, *2025* highlighted if they appear in the question words)

---

## Key features

- **PDF upload** and multi-page **text extraction** (`pypdf`)
- **Chunking** with overlap (~200–300 words per chunk) — avoids cutting facts across chunk boundaries
- **BM25** ranking and **`get_top_n`** for the **top 5** chunks (or all chunks if the PDF produced fewer than 5)
- **Sentence-level** answer selection from those chunks (word overlap with question)
- **Keyword highlighting** (`<mark>`) in answer and chunks
- **Guardrail**: low BM25 score → **Answer not found in document.**
- **Fully local** — satisfies **no external APIs** for inference

---

## Architecture (brief)

- **Streamlit** (`app.py`) handles upload and user input.
- **pdf_loader** turns the file into one string.
- **chunking** builds overlapping word segments (retrieval units).
- **classic_qa** tokenises chunks, builds **BM25**, runs **`get_top_n`**, applies **score threshold**, picks sentences.
- **highlight** prepares HTML-safe marked-up text for Streamlit (`unsafe_allow_html=True`).

Pipeline:

```text
User uploads PDF
        |
        v
   Streamlit (app.py)
        |
        v
   Text Extraction (pypdf)
        |
        v
   Chunking (overlapping ~200-300 words)
        |
        v
   BM25 Ranking + get_top_n (top 5 chunks, or fewer if document is short)
        |
        v
   Sentence pick + threshold ("no answer" if weak)
        |
        v
   Highlight query terms + show chunks (UI)
```

This is **retrieval + extraction**; the UI never shows text that was not present in the uploaded PDF.

---

## Run everything (as requested)

Single sequence after cloning and `cd` into the project folder:

```bash
pip install -r requirements.txt && streamlit run app.py
```

**Windows** — if `python` / `pip` are not on PATH, use `py`:

```bash
py -m pip install -r requirements.txt && streamlit run app.py
```

(Create and activate `.venv` first if you use a virtual environment—see Setup step 1.)

---

## Troubleshooting

- **`python` / `pip` not found (Windows)**  
  Use **`py -m pip`** and **`py -m venv`** instead.

- **`streamlit` is not recognized**  
  Activate your **virtual environment**, then `pip install -r requirements.txt` again.

- **Port already in use**  
  Run: `streamlit run app.py --server.port 8502`

- **“No text in PDF” / empty page text**  
  File may be **scan-only** (images). Use a PDF with **selectable text**, or OCR it elsewhere first.

- **Always “Answer not found in document.”**  
  Lower **`BM25_MIN_SCORE`** slightly in `document_qa/config.py`, or ask using **words that actually appear** in the document.

- **Weak or irrelevant excerpts**  
  Adjust **`CHUNK_SIZE_WORDS`** / overlap in `config.py`, or rephrase the question using words from the PDF. (`RETRIEVAL_TOP_K` is already **5** by default.)

- **`Activate.ps1` cannot be loaded**  
  `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser` or use **Command Prompt** + `activate.bat`.

- **pip install fails**  
  Upgrade pip: `python -m pip install --upgrade pip`; ensure Python **3.10+**.

---

## Limitations

- No **OCR** for image-only PDFs.
- Matching is **lexical** (shared words), not deep semantic search.
- **Single-user local demo**, not a hardened production service.
