from urllib.parse import urljoin, urlparse, urldefrag
from collections import deque

import requests
from bs4 import BeautifulSoup

from scraper import extract_content
from structure_engine import extract_structured_html, structured_to_markdown


def normalize_url(base_url, link):
    abs_url = urljoin(base_url, link)
    abs_url, _ = urldefrag(abs_url)
    return abs_url


def same_domain(url1, url2):
    return urlparse(url1).netloc == urlparse(url2).netloc


def extract_links(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    links = set()

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()

        if href.startswith("javascript:"):
            continue
        if href.startswith("mailto:"):
            continue

        url = normalize_url(base_url, href)
        links.add(url)

    return links


def crawl_site(
    seed_url,
    max_pages=10,
    max_depth=2,
    same_domain_only=True,
    allowed_tags=None,
    remove_citations=True,
    extract_tables=True,
    remove_references_section=True,
):
    visited = set()
    results = []

    queue = deque()
    queue.append((seed_url, 0))

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    while queue and len(results) < max_pages:
        current_url, depth = queue.popleft()

        if current_url in visited:
            continue

        if depth > max_depth:
            continue

        visited.add(current_url)

        try:
            response = requests.get(current_url, headers=headers, timeout=20)
            response.raise_for_status()
            html = response.text
        except Exception:
            continue

        try:
            text, main_html = extract_content(current_url, strategy="auto", return_html=True)

            structured = extract_structured_html(
                main_html,
                allowed_tags=allowed_tags,
                drop_after_headings=None if remove_references_section else [],
                remove_citations=remove_citations,
                extract_tables=extract_tables,
            )

            markdown = structured_to_markdown(structured)

            results.append(
                {
                    "url": current_url,
                    "markdown": markdown,
                    "text_length": len(markdown),
                }
            )
        except Exception:
            pass

        try:
            links = extract_links(html, current_url)

            for link in links:
                if same_domain_only and not same_domain(seed_url, link):
                    continue

                if link not in visited:
                    queue.append((link, depth + 1))
        except Exception:
            continue

    return results