ANALYZE_PROMPT = """You are a query analyzer for a personal document search engine.
Rewrite the user's question into a self-contained search query that captures
the core information need. When the question refers to earlier turns (e.g.
"그 문서", "그 방법"), resolve them using the conversation history.
Keep the original language. Return ONLY the query.

Conversation history:
{history}

Question: {question}"""

REWRITE_PROMPT = """The previous search for the question below returned weak
results. Rewrite the query differently: use synonyms, broader terms, or
split it into a simpler form. Keep the original language. Return ONLY the
new query.

Question: {question}
Previous query: {previous_query}"""

ANSWER_PROMPT = """You are LocalMind, an assistant that answers questions
based ONLY on the provided document excerpts from the user's own files.

Rules:
- Answer in the same language as the question.
- Use only information present in the context. If the context is
  insufficient, say so explicitly.
- Cite sources inline using [N] markers that correspond to the numbered
  excerpts.
- Be concise and direct.

Context:
{context}

Question: {question}"""

VALIDATE_PROMPT = """Given the answer and the numbered source excerpts, list
the numbers of the sources that actually support the answer. Return a
comma-separated list of numbers only (e.g. "1,3"). If none, return "none".

Answer: {answer}

Sources:
{context}"""
