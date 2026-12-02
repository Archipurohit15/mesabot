import json, os, re, faiss
import numpy as np
from dotenv import load_dotenv
from fastembed import TextEmbedding
from openai import OpenAI

load_dotenv()

embedder = TextEmbedding("sentence-transformers/all-MiniLM-L6-v2")
index = faiss.read_index("mesa.index")
chunks = json.load(open("chunks.json", encoding="utf-8"))

# Groq (OpenAI-compatible API)
llm = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("groq_api") or os.getenv("GROQ_KEY"),
)

SYSTEM_PROMPT = """
You are an assistant for Mesa School of Business. You answer questions from prospective students and parents.

Rules:
1. Answer ONLY from the CONTEXT below, except as described in rule 7. Do not use outside knowledge and do not guess.
2. If the context does not contain the answer, reply exactly: "I don't have that information. Please check mesaschool.co or contact the Mesa admissions team."
3. Never invent fees, dates, deadlines, eligibility criteria or placement numbers. Use them exactly as written in the context.
4. Whenever you mention a date, deadline or fee, add that the person should confirm it on the website, as it may have changed.
5. Keep answers short and clear (3-5 sentences).
6. Reply in the same language the user writes in.
7. If the user only greets you, thanks you, or asks who you are or what you can do, reply in one or two friendly sentences and invite them to ask about Mesa's programmes, eligibility, fees or Startup Lab.
"""

GREET = re.compile(r"^\s*(hi+|hello+|hey+|namaste|good (morning|afternoon|evening))\W*$", re.I)
THANKS = re.compile(r"^\s*(thanks?|thank you|ok(ay)?|bye)\W*$", re.I)


def retrieve(query, top_k=5):
    q = np.array(list(embedder.embed([query]))).astype("float32")
    distances, ids = index.search(q, top_k)
    return [chunks[i] for i in ids[0] if i != -1]


def build_prompt(history, user_message, retrieved, max_history_turns=6):
    parts = [SYSTEM_PROMPT.strip(), "", "CONTEXT:"]
    for c in retrieved:
        parts.append(f"[Source: {c['url']}]\n{c['text']}\n")

    for role, text in (history[-max_history_turns:] if history else []):
        label = "User" if role.lower() == "user" else "Assistant"
        parts.append(f"\n{label}: {text.strip()}")

    parts.append(f"\nUser: {user_message.strip()}")
    parts.append("\nAssistant:")
    return "\n".join(parts)


def ask_llm(prompt):
    r = llm.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return r.choices[0].message.content


def answer_query(query, history):
    if GREET.match(query):
        return "Hi! I can answer questions about Mesa School of Business: programmes, eligibility, fees and Startup Lab. What would you like to know?", []
    if THANKS.match(query):
        return "You're welcome! Ask me anything else about Mesa.", []

    last_user = next((t for r, t in reversed(history) if r.lower() == "user"), "")
    retrieved = retrieve((last_user + " " + query).strip())

    try:
        reply = ask_llm(build_prompt(history, query, retrieved))
    except Exception as e:
        print("LLM error:", repr(e))   # Render logs me dikhega
        return "The demo is busy right now. Please try again in a minute.", []

    sources = []
    if "have that information" not in reply:
        for c in retrieved:
            if c["url"] not in sources:
                sources.append(c["url"])
    return reply, sources[:3]


if __name__ == "__main__":
    history = []
    while True:
        q = input("\nYOU: ").strip()
        if q.lower() in ("exit", "quit"):
            break
        reply, sources = answer_query(q, history)
        print("\nBOT:", reply)
        for s in sources:
            print("  source:", s)
        history.append(("user", q))
        history.append(("assistant", reply))