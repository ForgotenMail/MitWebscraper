import json
import time
import os

import ollama
import psycopg2
from psycopg2.extras import execute_values

DB_NAME = "liam"
DB_USER = "liam"
PROGRESS_FILE = "classification_progress.json"
ARTICLES_FILE = "articles.json"
OLLAMA_MODEL = "llama3.2:1b"
BATCH_SIZE = 50

CATEGORIES = [
    "Student Admissions",
    "Student Blog Posts",
    "Student Stories",
    "Memes and Shitposts",
    "Other",
]


def load_articles():
    with open(ARTICLES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def classify_article(author, content_snippet):
    prompt = (
        f"Classify this blog post into exactly one category. "
        f"Respond with ONLY the category label, nothing else.\n\n"
        f"Categories: {', '.join(CATEGORIES)}\n\n"
        f"Blog post: {content_snippet[:600]}\n"
        f"Category:"
    )
    try:
        resp = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0, "num_predict": 12},
        )
        result = resp.message.content.strip()
        for cat in CATEGORIES:
            if cat.lower() in result.lower():
                return cat
        return "Other"
    except Exception as e:
        print(f"  Ollama error: {e}")
        return "Other"


def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r") as f:
            return json.load(f)
    return {}


def save_progress(results):
    with open(PROGRESS_FILE, "w") as f:
        json.dump(results, f, indent=2)


def classify_all(articles):
    progress = load_progress()
    total = len(articles)
    results = progress
    start_idx = len(results)

    if start_idx > 0:
        print(f"Resuming from article {start_idx}/{total}...")

    print(f"Classifying {total - start_idx} articles with {OLLAMA_MODEL}...")
    t0 = time.time()

    for i in range(start_idx, total):
        a = articles[i]
        author = a["name"]
        content = a["content"]
        date_str = a.get("date")

        cat = classify_article(author, content)

        results[str(i)] = {
            "author": author,
            "date": date_str,
            "classification": cat,
        }

        elapsed = time.time() - t0
        done = i - start_idx + 1
        rate = done / elapsed if elapsed > 0 else 0
        remaining = (total - i - 1) / rate if rate > 0 else 0
        print(
            f"  [{i + 1}/{total}] {cat:25s} | {rate:.2f}/s | "
            f"elapsed: {elapsed:.0f}s | remaining: ~{remaining:.0f}s | {author[:40]}"
        )

        if (i + 1) % BATCH_SIZE == 0:
            save_progress(results)

    save_progress(results)
    print(f"Classification complete. Total time: {time.time() - t0:.0f}s")
    return results


def setup_db():
    conn = psycopg2.connect(dbname=DB_NAME, user=DB_USER)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS article_classifications (
            id SERIAL PRIMARY KEY,
            author TEXT NOT NULL,
            date_released DATE,
            classification TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)
    conn.commit()
    return conn


def save_to_db(results, conn):
    cur = conn.cursor()
    rows = [
        (v["author"], v["date"] if v["date"] else None, v["classification"])
        for v in results.values()
    ]
    cur.execute("DELETE FROM article_classifications")
    execute_values(
        cur,
        "INSERT INTO article_classifications (author, date_released, classification) VALUES %s",
        rows,
    )
    conn.commit()
    print(f"Saved {len(rows)} records to PostgreSQL.")


def print_stats(results):
    counts = {}
    for v in results.values():
        cat = v["classification"]
        counts[cat] = counts.get(cat, 0) + 1
    print("\nClassification stats:")
    for cat in CATEGORIES:
        count = counts.get(cat, 0)
        pct = count / len(results) * 100 if results else 0
        print(f"  {cat:25s}: {count:6d} ({pct:.1f}%)")
    print(f"  {'Total':25s}: {len(results):6d}")


def main():
    articles = load_articles()
    print(f"Loaded {len(articles)} articles from {ARTICLES_FILE}")

    results = classify_all(articles)
    print_stats(results)

    conn = setup_db()
    save_to_db(results, conn)
    conn.close()

    print("\nDone.")


if __name__ == "__main__":
    main()
