import html
import re


def _words_from_query(query: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", query.lower())


def highlight_query_words(text: str, query: str) -> str:
    # Caller must pass this into Streamlit with unsafe_allow_html=True — we only escape user/PDF text here.
    if not text:
        return ""
    tokens = sorted(set(_words_from_query(query)), key=len, reverse=True)
    escaped = html.escape(text)
    out = escaped
    for tok in tokens:
        if len(tok) < 2:
            continue
        pat = re.compile(f"({re.escape(tok)})", re.IGNORECASE)
        out = pat.sub(r"<mark>\1</mark>", out)
    return out
