import re
from bs4 import BeautifulSoup, Tag


DEFAULT_DROP_AFTER_HEADINGS = [
    "kaynaklar",
    "kaynakça",
    "references",
    "sources",
    "external links",
    "further reading",
    "see also",
    "notlar",
    "notes",
    "dipnotlar",
]

DEFAULT_STOP_KEYWORDS = [
    "related",
    "related posts",
    "more posts",
    "you may also like",
    "recommended",
    "read more",
    "similar",
    "newsletter",
    "subscribe",
    "about the author",
    "follow",
    "contact",
]

DEFAULT_ALLOWED_TAGS = [
    "h1", "h2", "h3", "h4",
    "p",
    "li",
    "table",
    "blockquote",
    "pre", "code"
]

CONTAINER_ONLY_TAGS = {
    "article", "section", "main",
    "header", "footer", "nav", "aside",
    "div", "span",
    "ul", "ol", "dl",
    "figure",
    "thead", "tbody", "tr", "th", "td"
}

SKIP_CLASS_ID_KEYWORDS = [
    "related",
    "recommend",
    "newsletter",
    "subscribe",
    "infobox",
    "navbox",
    "toc",
    "metadata",
    "hatnote",
    "sidebar",
    "thumb",
    "gallery",
    "mw-editsection",
]

DROP_LINE_PREFIXES = [
    "ana madde:",
    "ana maddeler:",
    "ayrıca bakınız:",
    "daha fazla bilgi:",
    "vikipedi, özgür ansiklopedi",
]

# Baştaki infobox kalıntıları ve sondaki gürültüler için
DROP_EXACT_LINES = {
    "kürtçe",
    "arapça",
    "zazaca",
    "lazca",
    "diğer",
    "liste",
    "notlar",
    "notes",
    "dipnotlar",
}

# Çok kısa ve anlamsız satırlar
DROP_SINGLE_TOKEN_PATTERNS = [
    r"^%?\d+(\.\d+)?$",
    r"^%+\d+.*$",
]

# Yüzde / oran / tek satır istatistik kırıntıları
DROP_NOISE_PATTERNS = [
    r"^%\s*\d+.*$",
    r"^\d+\s*%.*$",
    r"^\d+\.\d+\s*%.*$",
    r"^\d+\s*[\/\-]\s*\d+.*$",
    r"^\+?\d+$",
]


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


def tidy_text(text: str, remove_citations: bool = True) -> str:
    t = text or ""
    t = t.replace("\xa0", " ")
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)

    if remove_citations:
        t = re.sub(r"\[\s*\d+\s*\]", "", t)

    t = re.sub(r"[ \t]{2,}", " ", t).strip()
    return t


def _matches_drop_heading(text: str, drop_after_headings) -> bool:
    t = _norm(text).lower()
    for k in drop_after_headings:
        if t == k or t.startswith(k + " "):
            return True
    return False


def _matches_stop_text(text: str, stop_keywords) -> bool:
    t = _norm(text).lower()
    for k in stop_keywords:
        if t == k or t.startswith(k + " "):
            return True
    return False


def _has_skip_class_or_id(tag: Tag) -> bool:
    classes = " ".join(tag.get("class", []))
    _id = tag.get("id", "") or ""
    attrs = f"{classes} {_id}".lower()

    for keyword in SKIP_CLASS_ID_KEYWORDS:
        if keyword in attrs:
            return True
    return False


def _is_small_stop_candidate(tag: Tag, text: str) -> bool:
    if not text:
        return False

    name = tag.name.lower()

    if name in ["h1", "h2", "h3", "h4", "h5", "h6"]:
        return True

    if name in ["div", "span", "p", "strong", "b"]:
        word_count = len(text.split())
        return word_count <= 6 and len(text) <= 80

    return False


def _should_drop_line(text: str) -> bool:
    t = _norm(text).lower()
    if not t:
        return True

    for prefix in DROP_LINE_PREFIXES:
        if t.startswith(prefix):
            return True

    if t in DROP_EXACT_LINES:
        return True

    # Tek kelimelik infobox kırıntıları
    if len(t.split()) == 1:
        for pattern in DROP_SINGLE_TOKEN_PATTERNS:
            if re.match(pattern, t):
                return True

    # Gürültü patternleri
    for pattern in DROP_NOISE_PATTERNS:
        if re.match(pattern, t):
            return True

    # %79 Türk / %14 Kürt gibi satırlar
    if re.match(r"^%\s*\d+.*", t):
        return True

    # Çok kısa, anlamsız tek satırlar
    if len(t.split()) <= 2 and len(t) <= 12:
        if any(ch.isdigit() for ch in t):
            return True

    return False


def extract_structured_html(
    html: str,
    allowed_tags=None,
    drop_after_headings=None,
    remove_citations: bool = True,
    extract_tables: bool = True,
    stop_keywords=None,
):
    allowed_tags = allowed_tags or DEFAULT_ALLOWED_TAGS
    allowed_tags = [t.lower() for t in allowed_tags]

    drop_after_headings = drop_after_headings if drop_after_headings is not None else DEFAULT_DROP_AFTER_HEADINGS
    drop_after_headings = [d.lower() for d in drop_after_headings]

    stop_keywords = stop_keywords or DEFAULT_STOP_KEYWORDS
    stop_keywords = [k.lower() for k in stop_keywords]

    soup = BeautifulSoup(html or "", "html.parser")
    root = soup.body or soup

    blocks = []
    seen_title = False
    stop = False

    def parse_table(table: Tag):
        rows = []
        for tr in table.find_all("tr"):
            cells = tr.find_all(["th", "td"])
            row = [_norm(c.get_text(" ", strip=True)) for c in cells]
            if any(cell for cell in row):
                rows.append(row)
        return rows

    def add_paragraph_like(txt: str):
        txt = tidy_text(txt, remove_citations)
        if not txt:
            return
        if _should_drop_line(txt):
            return
        blocks.append({"type": "paragraph", "text": txt})

    for el in root.find_all(True, recursive=True):
        if stop:
            break
        if not isinstance(el, Tag):
            continue

        if _has_skip_class_or_id(el):
            continue

        tag = el.name.lower()
        text_content = _norm(el.get_text(" ", strip=True))

        if _is_small_stop_candidate(el, text_content):
            if _matches_stop_text(text_content, stop_keywords):
                stop = True
                break

        if tag not in allowed_tags:
            continue

        if tag in CONTAINER_ONLY_TAGS:
            continue

        if tag in ["h1", "h2", "h3", "h4", "h5", "h6"]:
            txt = tidy_text(text_content, remove_citations)
            if not txt:
                continue
            if _should_drop_line(txt):
                continue

            if drop_after_headings and _matches_drop_heading(txt, drop_after_headings):
                stop = True
                break

            if not seen_title and tag == "h1":
                blocks.append({"type": "title", "text": txt})
                seen_title = True
            else:
                blocks.append({"type": "heading", "text": txt, "level": tag})
            continue

        if tag == "table" and extract_tables:
            rows = parse_table(el)
            if rows:
                blocks.append({"type": "table", "rows": rows})
            continue

        if tag == "li":
            parent = el.find_parent(["ul", "ol"])
            if parent:
                if parent.has_attr("data-structured-done"):
                    continue
                parent["data-structured-done"] = "1"

                items = []
                for li in parent.find_all("li", recursive=False):
                    t = tidy_text(li.get_text(" ", strip=True), remove_citations)
                    if t and not _should_drop_line(t):
                        items.append(t)

                if items:
                    blocks.append({"type": "list", "items": items})
            else:
                t = tidy_text(text_content, remove_citations)
                if t and not _should_drop_line(t):
                    blocks.append({"type": "list", "items": [t]})
            continue

        if tag == "blockquote":
            txt = tidy_text(text_content, remove_citations)
            if txt and not _should_drop_line(txt):
                blocks.append({"type": "blockquote", "text": txt})
            continue

        if tag == "pre":
            txt = el.get_text("\n", strip=True)
            txt = tidy_text(txt, remove_citations=False)
            if txt:
                blocks.append({"type": "pre", "text": txt})
            continue

        if tag == "code":
            txt = tidy_text(text_content, remove_citations=False)
            if txt:
                blocks.append({"type": "code", "text": txt})
            continue

        if tag == "p":
            add_paragraph_like(text_content)
            continue

    if not seen_title:
        for b in blocks:
            if b.get("type") == "heading":
                b["type"] = "title"
                break

    return blocks


def _table_to_markdown(rows):
    if not rows:
        return ""

    col_count = max(len(r) for r in rows)

    def pad(r):
        return r + [""] * (col_count - len(r))

    rows = [pad(r) for r in rows]
    header = rows[0]
    body = rows[1:] if len(rows) > 1 else []

    def esc(x):
        return (x or "").replace("|", "\\|")

    md = []
    md.append("| " + " | ".join(esc(c) for c in header) + " |")
    md.append("| " + " | ".join(["---"] * col_count) + " |")
    for r in body:
        md.append("| " + " | ".join(esc(c) for c in r) + " |")

    return "\n".join(md)


def structured_to_markdown(structured, mode="readable"):
    md = []
    last_heading = None
    seen_texts = set()

    for block in structured or []:
        btype = block.get("type", "paragraph")

        if btype in ["title", "heading"]:
            text = _norm(block.get("text", ""))
            if not text:
                continue
            if text == last_heading:
                continue
            last_heading = text

            if btype == "title":
                md.append(f"# {text}")
            else:
                md.append(f"## {text}")
            md.append("")
            continue

        if btype == "list":
            items = block.get("items", []) or []
            items = [i.strip() for i in items if i and i.strip()]
            if not items:
                continue

            md.append("")
            for it in items:
                if it in seen_texts:
                    continue
                seen_texts.add(it)
                md.append(f"- {it}")
            md.append("")
            continue

        if btype == "table":
            table_md = _table_to_markdown(block.get("rows", []))
            if table_md:
                md.append("")
                md.append(table_md)
                md.append("")
            continue

        if btype == "blockquote":
            text = _norm(block.get("text", ""))
            if text:
                md.append(f"> {text}")
                md.append("")
            continue

        if btype == "pre":
            text = block.get("text", "")
            if text:
                md.append("```")
                md.append(text)
                md.append("```")
                md.append("")
            continue

        if btype == "code":
            text = _norm(block.get("text", ""))
            if text:
                md.append(f"`{text}`")
                md.append("")
            continue

        text = _norm(block.get("text", ""))
        if not text:
            continue
        if text in seen_texts:
            continue
        seen_texts.add(text)

        md.append(text)
        md.append("")

    return "\n".join(md).strip()