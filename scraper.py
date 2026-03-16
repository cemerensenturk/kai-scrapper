import re
import requests
from bs4 import BeautifulSoup
from readability import Document


def extract_content(url: str, strategy: str = "auto", return_html: bool = False):
    """
    Hybrid extraction:
      - readability
      - semantic container selection
      - full DOM fallback

    return_html=True => (text, html_fragment) döner.
    html_fragment: seçilen içeriğin HTML parçası (structure_engine bununla çalışır)
    """

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    r = requests.get(url, headers=headers, timeout=25)
    r.raise_for_status()
    html = r.text

    # -------- helpers --------
    def clean_noise(soup: BeautifulSoup):
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        # sık gürültü blokları (tüm sayfada değil, seçilen container içinde de işe yarar)
        for tag in soup.find_all(["header", "footer", "nav", "aside", "form"]):
            tag.decompose()
        # cookie/subscribe/modal gibi bilindik class/id isimleri (heuristic)
        noise_selectors = [
            "[class*='cookie']",
            "[id*='cookie']",
            "[class*='consent']",
            "[id*='consent']",
            "[class*='subscribe']",
            "[id*='subscribe']",
            "[class*='newsletter']",
            "[id*='newsletter']",
            "[class*='modal']",
            "[id*='modal']",
            "[class*='popup']",
            "[id*='popup']",
            "[aria-label*='cookie']",
            "[aria-label*='consent']",
        ]
        try:
            for sel in noise_selectors:
                for n in soup.select(sel):
                    n.decompose()
        except Exception:
            pass

    def soup_to_text(soup: BeautifulSoup) -> str:
        text = soup.get_text("\n", strip=True)
        # çok satır boşluklarını azalt
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        return text

    def wrap_title_if_missing(fragment_html: str, page_html: str) -> str:
        """Readability bazen başlıkları atlar. Page'den h1/title çekip fragment'a ekler."""
        frag_soup = BeautifulSoup(fragment_html, "html.parser")
        has_heading = frag_soup.find(["h1", "h2", "h3"]) is not None

        if has_heading:
            return fragment_html

        page_soup = BeautifulSoup(page_html, "html.parser")
        clean_noise(page_soup)

        title_text = ""
        h1 = page_soup.find("h1")
        if h1:
            title_text = h1.get_text(" ", strip=True)
        if not title_text:
            if page_soup.title and page_soup.title.get_text(strip=True):
                title_text = page_soup.title.get_text(strip=True)

        if title_text:
            # fragment'ın başına h1 ekle
            return f"<div><h1>{title_text}</h1>{fragment_html}</div>"

        return fragment_html

    # -------- strategy 1: readability --------
    def via_readability(page_html: str):
        doc = Document(page_html)
        main_html = doc.summary(html_partial=True)
        main_html = wrap_title_if_missing(main_html, page_html)

        soup = BeautifulSoup(main_html, "html.parser")
        clean_noise(soup)
        text = soup_to_text(soup)
        return text, str(soup)

    # -------- strategy 2: semantic containers --------
    def via_semantic(page_html: str):
        soup = BeautifulSoup(page_html, "html.parser")
        clean_noise(soup)

        # aday container selector’ları (genel web + blog + docs + bazı news body’leri)
        selectors = [
            "article",
            "main",
            "[role='main']",
            "#content",
            ".content",
            ".main-content",
            ".page-content",
            ".post-content",
            ".entry-content",
            ".article-content",
            ".article-body",
            ".story-body",
            ".c-article-body",
            ".post",
            ".entry",
            ".article",
            ".container article",
        ]

        candidates = []
        for sel in selectors:
            try:
                candidates.extend(soup.select(sel))
            except Exception:
                pass

        # Aday yoksa: body içinden devam
        if not candidates:
            body = soup.body or soup
            text = soup_to_text(body)
            return text, str(body)

        # En iyi adayı seç: en uzun “anlamlı metin” (çok kısa olanları ele)
        best = None
        best_score = -1

        for c in candidates:
            c_soup = BeautifulSoup(str(c), "html.parser")
            clean_noise(c_soup)
            text = soup_to_text(c_soup)

            # skor: metin uzunluğu, çok link ağırlıklıysa düşür
            link_text_len = 0
            try:
                for a in c_soup.find_all("a"):
                    link_text_len += len(a.get_text(" ", strip=True))
            except Exception:
                pass

            score = len(text) - int(0.5 * link_text_len)

            if score > best_score:
                best_score = score
                best = c_soup

        if best is None:
            body = soup.body or soup
            text = soup_to_text(body)
            return text, str(body)

        text = soup_to_text(best)
        return text, str(best)

    # -------- strategy 3: full DOM fallback --------
    def via_fallback(page_html: str):
        soup = BeautifulSoup(page_html, "html.parser")
        clean_noise(soup)

        # body bazlı text
        body = soup.body or soup
        text = soup_to_text(body)
        return text, str(body)

    # -------- select best --------
    def pick_best(page_html: str):
        results = []
        try:
            t, h = via_readability(page_html)
            results.append(("readability", t, h))
        except Exception:
            pass

        try:
            t, h = via_semantic(page_html)
            results.append(("semantic", t, h))
        except Exception:
            pass

        try:
            t, h = via_fallback(page_html)
            results.append(("fallback", t, h))
        except Exception:
            pass

        # en uzun text'i seç (basit ve etkili)
        results = [x for x in results if x[1] and len(x[1].strip()) > 0]
        if not results:
            return "", ""

        results.sort(key=lambda x: len(x[1]), reverse=True)
        return results[0][1], results[0][2]

    # -------- routing --------
    if strategy == "readability":
        text, main_html = via_readability(html)
        return (text, main_html) if return_html else text

    if strategy == "semantic":
        text, main_html = via_semantic(html)
        return (text, main_html) if return_html else text

    if strategy == "fallback":
        text, main_html = via_fallback(html)
        return (text, main_html) if return_html else text

    # auto: best-of
    text, main_html = pick_best(html)
    return (text, main_html) if return_html else text