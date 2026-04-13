# Central place to tune behaviour without hunting through logic.

# Each chunk should stay roughly in the 200–300 word range for stable retrieval.
CHUNK_SIZE_WORDS = 250
CHUNK_OVERLAP_WORDS = 50

# How many best-matching chunks BM25 returns (get_top_n). Default 5.
RETRIEVAL_TOP_K = 5

# Below this score we treat the hit as too weak and tell the user there is no answer.
BM25_MIN_SCORE = 0.05
