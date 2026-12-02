# import neccessary libraries
import json, os, faiss
import google.generativeai as genai
from dotenv import load_dotenv
# from sentence_transformers import SentenceTransformer
import numpy as np
from fastembed import TextEmbedding
load_dotenv()
genai.configure(api_key=os.getenv("api_key"))

# embedder = SentenceTransformer("all-MiniLM-L6-v2")
embedder=TextEmbedding("sentence-transformers/all-MiniLM-L6-v2")
index = faiss.read_index("mesa.index")
chunks = json.load(open("chunks.json", encoding="utf-8"))
model = genai.GenerativeModel("gemini-2.5-flash")
# model = genai.GenerativeModel("gemini-4-hydrogen")


# system prompt to definr bot behaviour
SYSTEM_PROMPT = """
You are an assistant for Mesa School of Business. You answer questions from prospective students and parents.

Rules:
1. Answer ONLY from the CONTEXT below. Do not use outside knowledge and do not guess.
2. If the context does not contain the answer, reply exactly: "I don't have that information. Please check mesaschool.co or contact the Mesa admissions team."
3. Never invent fees, dates, deadlines, eligibility criteria or placement numbers. Use them exactly as written in the context.
4. Whenever you mention a date, deadline or fee, add that the person should confirm it on the website, as it may have changed.
5. Keep answers short and clear (3-5 sentences).
6. Reply in the same language the user writes in.
7. If the user only greets you, thanks you, or asks who you are or what you can do, reply in one or two friendly sentences and invite them to ask about Mesa's programmes, eligibility, fees or Startup Lab.
8. If somenone asks you about mesa you tell them about mesa school.
"""

# convert user query into vectors
# def retrieve(query, top_k=5):
#     q = embedder.encode([query]).astype("float32")
#     distances, ids = index.search(q, top_k)
#     return [chunks[i] for i in ids[0] if i != -1]

def retrieve(query, top_k=5):
    q = np.array(list(embedder.embed([query]))).astype("float32")
    distances, ids = index.search(q, top_k)
    return [chunks[i] for i in ids[0] if i != -1]

# build the prompt - gemini ke liye pura message banta hai contexti insab ke saath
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


# main judta sab yaha hai - 
def answer_query(query, history):
    last_user = next((t for r, t in reversed(history) if r.lower() == "user"), "")
    retrieved = retrieve((last_user + " " + query).strip())
    reply = model.generate_content(build_prompt(history, query, retrieved)).text

    sources = []
    if "don't have that information" not in reply:
        for c in retrieved:
            if c["url"] not in sources:
                sources.append(c["url"])
    return reply, sources[:3]


# loop taaki chat jaise chalta rahe terminal mai -  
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