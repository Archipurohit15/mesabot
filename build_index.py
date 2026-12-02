import json, faiss
# from sentence_transformers import SentenceTransformer
import numpy as np 
from fastembed import TextEmbedding
# embedder = SentenceTransformer("all-MiniLM-L6-v2")
embedder = TextEmbedding("sentence-transformers/all-MiniLM-L6-v2")

# split long text- chunking
def split_long(text, size=800, overlap=100):
    if len(text) <= size:
        return [text]
    out, start = [], 0
    while start < len(text):
        out.append(text[start:start + size].strip())
        start += size - overlap
    return out

pages = json.load(open("pages.json", encoding="utf-8"))
chunks, seen = [], set()

for p in pages:
    for s in p["sections"]:
        if len(s["text"]) < 40:          # bahut chhota text skip
            continue
        for piece in split_long(s["text"]):
            if piece in seen:            # same text dobara aaye to skip
                continue
            seen.add(piece)
            chunks.append({
                "text": f'{p["title"]} | {s["heading"]}: {piece}',
                "url": p["url"],
                "heading": s["heading"],
            })

print("total chunks:", len(chunks))

# embedding creation
# emb = embedder.encode([c["text"] for c in chunks]).astype("float32")
emb = np.array(list(embedder.embed([c["text"] for c in chunks]))).astype("float32")
index = faiss.IndexFlatL2(emb.shape[1])
index.add(emb)

# storing in faiss vector db
faiss.write_index(index, "mesa.index")
json.dump(chunks, open("chunks.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("saved mesa.index and chunks.json")


# check chunking
# import json, random
# from collections import Counter

# chunks = json.load(open("chunks.json", encoding="utf-8"))

# lengths = [len(c["text"]) for c in chunks]
# print("total:", len(chunks))
# print("avg length:", sum(lengths) // len(lengths))
# print("under 150 chars:", sum(1 for l in lengths if l < 150))

# print("\n--- most common headings ---")
# for h, n in Counter(c["heading"] for c in chunks).most_common(8):
#     print(n, "|", h)

# print("\n--- 5 random chunks ---")
# for c in random.sample(chunks, 5):
#     print("\n", c["url"])
#     print(c["text"][:300])