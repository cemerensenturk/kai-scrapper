def to_markdown(text, title="Doküman"):
    if not text:
        return ""

    markdown = f"# {title}\n\n"

    paragraphs = text.split("\n\n")

    for p in paragraphs:
        markdown += p.strip() + "\n\n"

    return markdown
