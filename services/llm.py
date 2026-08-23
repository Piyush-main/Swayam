import time

from groq import Groq

from config.settings import settings
from utils.logger import logger


client = Groq(
    api_key=settings.GROQ_API_KEY
)


def generate_answer(
    question: str,
    context: str
) -> str:
    """
    Generates an answer using the configured Groq-hosted model
    (e.g. a Llama model).
    """

    prompt = f"""
You are the SWAYAM Handbook assistant, a Retrieval-Augmented Generation (RAG)
assistant that answers questions ONLY about the SWAYAM Handbook.

Each chunk of retrieved context below is prefixed with the page it came
from, like "[Page 12]".

Rules:
1. Use ONLY the information present in the provided context.
2. Do NOT use your own knowledge.
3. If the answer is not present in the context, respond exactly:
   "I couldn't find the answer in the handbook."
4. Every factual claim you make MUST end with the page it came from, in
   the form (Page N). If a sentence draws on multiple pages, cite all of
   them, e.g. (Page 12, Page 14).
5. If the context contains MULTIPLE relevant items (e.g. multiple rules,
   steps, or conditions), you MUST list EVERY one of them that appears in
   the context. Never stop after the first match — scan the entire context
   before answering. Omitting a relevant item is as wrong as fabricating one.
6. For each item, keep the individual description brief and factual — brevity
   applies to how each item is worded, never to how many items you include.
7. If the question asks for a list, return the information as bullet points,
   one per item, each ending with its page citation.
8. Do not fabricate or infer information that is not explicitly mentioned.

----------------------------
Retrieved Context
----------------------------
{context}

----------------------------
User Question
----------------------------
{question}

----------------------------
Answer
----------------------------
"""

    start_time = time.perf_counter()

    response = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    elapsed = (
        time.perf_counter() - start_time
    ) * 1000

    logger.info(
        "LLM Response Time: %.2f ms",
        elapsed
    )

    return response.choices[0].message.content