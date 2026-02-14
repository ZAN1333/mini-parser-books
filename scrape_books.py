import argparse
import csv
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"
CATALOG_URL = urljoin(BASE_URL, "catalogue/")
START_PAGE = urljoin(CATALOG_URL, "page-1.html")


def rating_to_int(classes) -> int:
    mapping = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
    for c in classes:
        if c in mapping:
            return mapping[c]
    return 0


def log_line(log_file: Path, level: str, msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("a", encoding="utf-8") as f:
        f.write(f"{ts}\t{level}\t{msg}\n")


def fetch(session: requests.Session, url: str, timeout: int, log_file: Path) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; MiniScraper/1.1)"}
    r = session.get(url, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.text


def parse_page(page_url: str, html: str):
    soup = BeautifulSoup(html, "lxml")
    cards = soup.select("article.product_pod")
    rows = []

    for c in cards:
        a = c.select_one("h3 a")
        title = a.get("title", "").strip() if a else ""
        rel = a.get("href", "") if a else ""
        url = urljoin(CATALOG_URL, rel)

        price = c.select_one(".price_color").get_text(strip=True) if c.select_one(".price_color") else ""
        availability = c.select_one(".availability").get_text(" ", strip=True) if c.select_one(".availability") else ""

        rating_div = c.select_one(".star-rating")
        rating = rating_to_int(rating_div.get("class", [])) if rating_div else 0

        rows.append({
            "title": title,
            "price": price,
            "availability": availability,
            "rating": rating,
            "url": url,
            "source_page": page_url,
        })

    next_a = soup.select_one("li.next a")
    next_url = urljoin(page_url, next_a["href"]) if next_a and next_a.get("href") else None
    return rows, next_url


def scrape(max_pages: int, sleep_sec: float, timeout: int, retries: int, log_file: Path) -> pd.DataFrame:
    session = requests.Session()
    all_rows = []
    url = START_PAGE
    pages = 0

    while url and pages < max_pages:
        attempt = 0
        while True:
            try:
                html = fetch(session, url, timeout=timeout, log_file=log_file)
                rows, next_url = parse_page(url, html)
                all_rows.extend(rows)
                pages += 1
                print(f"[OK] page {pages} -> +{len(rows)} rows")
                log_line(log_file, "INFO", f"page_ok\t{url}\trows={len(rows)}")
                url = next_url
                time.sleep(sleep_sec)
                break
            except Exception as e:
                attempt += 1
                log_line(log_file, "ERROR", f"page_fail\t{url}\tattempt={attempt}\terr={repr(e)}")
                if attempt > retries:
                    print(f"[FAIL] {url}: {e}")
                    url = None
                    break
                time.sleep(1.0)

    df = pd.DataFrame(all_rows)

    if df.empty:
        return df

    df = df.drop_duplicates(subset=["url"]).reset_index(drop=True)

    df["price_value"] = pd.to_numeric(df["price"].str.replace("£", "", regex=False), errors="coerce")
    return df


def save_outputs(df: pd.DataFrame, out_dir: Path, base_name: str):
    out_dir.mkdir(parents=True, exist_ok=True)

    xlsx_path = out_dir / f"{base_name}.xlsx"
    csv_path = out_dir / f"{base_name}.csv"

    df.to_excel(xlsx_path, index=False)

    df.to_csv(csv_path, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_MINIMAL)

    return xlsx_path, csv_path


def parse_args():
    p = argparse.ArgumentParser(description="Mini web scraper demo (books.toscrape.com)")
    p.add_argument("--pages", type=int, default=5, help="How many pages to scrape")
    p.add_argument("--sleep", type=float, default=1.0, help="Sleep between pages (seconds)")
    p.add_argument("--timeout", type=int, default=20, help="HTTP timeout (seconds)")
    p.add_argument("--retries", type=int, default=2, help="Retries per page")
    p.add_argument("--out", type=str, default="out", help="Output directory")
    p.add_argument("--name", type=str, default="books", help="Base output filename (without extension)")
    return p.parse_args()


def main():
    args = parse_args()
    out_dir = Path(args.out)
    log_file = out_dir / "logs" / "run.log"

    log_line(log_file, "INFO", f"start\tpages={args.pages}\tsleep={args.sleep}\ttimeout={args.timeout}\tretries={args.retries}")
    df = scrape(args.pages, args.sleep, args.timeout, args.retries, log_file)

    if df.empty:
        print("No data collected.")
        log_line(log_file, "WARN", "empty_result")
        return

    xlsx_path, csv_path = save_outputs(df, out_dir, args.name)
    print(f"Saved: {xlsx_path} | {csv_path} ({len(df)} rows)")
    log_line(log_file, "INFO", f"done\trows={len(df)}\txlsx={xlsx_path}\tcsv={csv_path}")


if __name__ == "__main__":
    main()
