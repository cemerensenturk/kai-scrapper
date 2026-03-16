import streamlit as st
from scraper import extract_content
from structure_engine import extract_structured_html, structured_to_markdown
from pdf_generator import markdown_to_pdf
from crawler import crawl_site

st.set_page_config(page_title="Content Extraction Tool", layout="wide")

st.title("Content Extraction Tool")
st.caption("Extract and structure web content into clean documents")
st.divider()

mode = st.radio("Extraction Mode", ["Single Page", "Multi Page"], horizontal=True)

url = st.text_input("Enter URL", placeholder="https://example.com/article")

# Daha temiz ve güvenli default set
DEFAULT_TAGS = [
    "h1", "h2", "h3", "h4",
    "p",
    "li",
    "table",
    "blockquote",
    "pre", "code"
]

# Advanced listede geniş seçenek var ama hepsi default seçili değil
ALL_TAGS = [
    "article", "section", "main",
    "header", "footer", "nav", "aside",
    "div", "span",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "p",
    "ul", "ol", "li",
    "dl", "dt", "dd",
    "table", "thead", "tbody", "tr", "th", "td",
    "blockquote",
    "pre", "code",
    "a",
    "figure", "figcaption",
    "img"
]

show_adv = st.checkbox("Show advanced options", value=False)

allowed_tags = DEFAULT_TAGS
remove_references_section = True
remove_citations = True
extract_tables = True

if show_adv:
    with st.expander("Advanced Options", expanded=True):
        allowed_tags = st.multiselect(
            "Scrape only selected tags",
            options=ALL_TAGS,
            default=DEFAULT_TAGS
        )

        remove_references_section = st.checkbox(
            "Drop 'References / Kaynaklar' section",
            value=True
        )

        remove_citations = st.checkbox(
            "Remove citation markers like [1], [2]",
            value=True
        )

        extract_tables = st.checkbox(
            "Extract tables as markdown table",
            value=True
        )

if mode == "Multi Page":
    with st.expander("Crawler Settings", expanded=True):
        max_pages = st.number_input("Max pages", min_value=1, max_value=200, value=5)
        max_depth = st.number_input("Max depth", min_value=1, max_value=5, value=1)
        same_domain_only = st.checkbox("Same domain only", value=True)

if "markdown_content" not in st.session_state:
    st.session_state.markdown_content = None

if "pdf_file" not in st.session_state:
    st.session_state.pdf_file = None

if st.button("Extract Content", type="primary"):
    if not url.strip():
        st.warning("Enter URL")
    else:
        if mode == "Single Page":
            try:
                with st.spinner("Extracting..."):
                    raw_text, main_html = extract_content(url, strategy="auto", return_html=True)

                    structured = extract_structured_html(
                        main_html,
                        allowed_tags=allowed_tags,
                        drop_after_headings=None if remove_references_section else [],
                        remove_citations=remove_citations,
                        extract_tables=extract_tables,
                    )

                    md = structured_to_markdown(structured)
                    st.session_state.markdown_content = md
                    st.session_state.pdf_file = None

                st.success("Done.")
            except Exception as e:
                st.error(f"Extract failed: {e}")
                st.exception(e)

        else:
            try:
                with st.spinner("Crawling site..."):
                    pages = crawl_site(
                        url,
                        max_pages=max_pages,
                        max_depth=max_depth,
                        same_domain_only=same_domain_only,
                        allowed_tags=allowed_tags,
                        remove_citations=remove_citations,
                        extract_tables=extract_tables,
                        remove_references_section=remove_references_section,
                    )

                    if not pages:
                        st.warning("No pages extracted.")
                    else:
                        combined_md = ""
                        for p in pages:
                            combined_md += f"\n\n# {p['url']}\n\n"
                            combined_md += p["markdown"]

                        st.session_state.markdown_content = combined_md.strip()
                        st.session_state.pdf_file = None
                        st.info(f"Crawled {len(pages)} pages")

                st.success("Done.")
            except Exception as e:
                st.error(f"Crawler failed: {e}")
                st.exception(e)

if st.session_state.markdown_content:
    st.divider()

    col1, col2 = st.columns([4, 1])
    with col1:
        st.subheader("Preview")
    with col2:
        if st.button("Generate PDF"):
            st.session_state.pdf_file = markdown_to_pdf(
                st.session_state.markdown_content,
                url
            )

    st.text_area("", st.session_state.markdown_content, height=420)

if st.session_state.pdf_file:
    with open(st.session_state.pdf_file, "rb") as f:
        st.download_button(
            label="Download PDF",
            data=f,
            file_name="content.pdf",
            mime="application/pdf"
        )

st.divider()
st.caption("Version 1.3 — cleaner defaults + stronger filtering")