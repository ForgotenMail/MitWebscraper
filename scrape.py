import requests
from bs4 import BeautifulSoup
import json
from dataclasses import dataclass, asdict


@dataclass
class Article:
    name: str
    content: str
    date: str | None = None


with open("data.json", "r", encoding="utf-8") as file:
    data = json.load(file)

print(data)

url_list = data

mitBlogEntry = "https://mitadmissions.org/blogs/entry/"

BlogList = [url for url in url_list if mitBlogEntry in url]

articles: list[Article] = []

for i, url in enumerate(BlogList):
    print(f"[{i + 1}/{len(BlogList)}] Fetching {url}...")
    try:
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        article = soup.find("article")
        if article is None:
            print(f"  No <article> found, skipping.")
            continue

        author = article.find("h1", class_="page-topper__title").find("a").get_text(strip=True)
        raw = article.find("div", class_="article__body").get_text()
        content = " ".join(raw.split())

        time_el = soup.find("time")
        date_str = time_el.get("datetime")[:10] if time_el and time_el.get("datetime") else None

        cut = int(len(content) * 0.2)
        mid_start = len(content) // 2 - cut
        mid_end = len(content) // 2 + cut
        content = content[:mid_start] + content[mid_end:]

        articles.append(Article(name=author, content=content, date=date_str))
        print(f"  OK: {author} ({len(content)} chars trimmed, date={date_str})")

    except Exception as e:
        print(f"  Error: {e}")

with open("articles.json", "w", encoding="utf-8") as f:
    json.dump([asdict(a) for a in articles], f, indent=2, ensure_ascii=False)

print(f"\nSaved {len(articles)} articles to articles.json")
