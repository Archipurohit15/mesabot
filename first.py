import json, time, requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0"}
SITEMAP = "https://mesaschool.co/sitemap.xml"
SKIP_WORDS = ["privacy", "terms", "cookie", "login", "cart", "tag/", "author/"]

# 1. sitemap se URLs nikaalo
r = requests.get(SITEMAP, headers=HEADERS, timeout=15)
soup = BeautifulSoup(r.text, "xml")
urls = [loc.get_text() for loc in soup.find_all("loc")]
urls = [u for u in urls if not u.endswith(".xml")]          # sub-sitemaps hatao
urls = [u for u in urls if not any(w in u.lower() for w in SKIP_WORDS)]
print("scraping", len(urls), "pages\n")

# 2. ek page se text nikaalne ka function
def extract(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "noscript", "svg", "form"]):
        tag.decompose()
    title = soup.title.get_text(strip=True) if soup.title else ""
    root = soup.find("main") or soup.body
    sections, heading, buf = [], "Intro", []
    for el in root.find_all(["h1", "h2", "h3", "p", "li", "td"]):
        text = el.get_text(" ", strip=True)
        if not text:
            continue
        if el.name in ("h1", "h2", "h3"):
            if buf:
                sections.append({"heading": heading, "text": " ".join(buf)})
            heading, buf = text, []
        else:
            buf.append(text)
    if buf:
        sections.append({"heading": heading, "text": " ".join(buf)})
    return title, sections

# 3. har page scrape karo
pages = []
for url in urls:
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        title, sections = extract(r.text)
        total = sum(len(s["text"]) for s in sections)
        print(f"{total:>6} chars | {url}")
        if total < 200:
            print("        ^ almost empty, skipping")
            continue
        pages.append({"url": url, "title": title, "sections": sections})
    except Exception as e:
        print(f"FAILED | {url} | {e}")
    time.sleep(1.5)

# 4. ek baar save
json.dump(pages, open("pages.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"\nsaved {len(pages)} pages to pages.json")