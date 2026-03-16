from playwright.sync_api import sync_playwright
import markdown
import tempfile
from datetime import datetime


def markdown_to_pdf(markdown_text, url=""):
    if not markdown_text:
        return None

    html_body = markdown.markdown(markdown_text)

    # ⭐ Professional template
    html_template = f"""
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto;
                line-height: 1.6;
                margin: 60px;
                color: #222;
            }}
            h1 {{
                font-size: 28px;
                border-bottom: 2px solid #eee;
                padding-bottom: 10px;
            }}
            h2 {{
                font-size: 22px;
                margin-top: 30px;
            }}
            p {{
                margin: 10px 0;
            }}
            .meta {{
                font-size: 12px;
                color: #888;
                margin-bottom: 30px;
            }}
        </style>
    </head>
    <body>

        <div class="meta">
            Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")} <br>
            Source: {url}
        </div>

        {html_body}

    </body>
    </html>
    """

    temp_pdf = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    temp_html = tempfile.NamedTemporaryFile(delete=False, suffix=".html")

    with open(temp_html.name, "w", encoding="utf-8") as f:
        f.write(html_template)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(f"file://{temp_html.name}")
        page.pdf(path=temp_pdf.name, format="A4")
        browser.close()

    return temp_pdf.name
