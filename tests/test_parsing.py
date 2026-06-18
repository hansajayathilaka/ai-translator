from app.parsing import parse_document
from app.parsing.text_parser import parse_text


def test_parse_markdown_headings():
    content = (
        "# My Book\n\n"
        "## Chapter One\n\n"
        "First paragraph here.\n\n"
        "Second paragraph here.\n\n"
        "## Chapter Two\n\n"
        "Another paragraph.\n"
    )
    chapters = parse_text(content, is_markdown=True)
    headings = [c.heading for c in chapters]
    assert "Chapter One" in headings
    assert "Chapter Two" in headings
    chapter_one = next(c for c in chapters if c.heading == "Chapter One")
    assert len(chapter_one.segments) == 2


def test_parse_plain_text_paragraph_split():
    content = "Para one line.\n\nPara two line.\n\nPara three line."
    chapters = parse_text(content, is_markdown=False)
    # No clear heading -> single chapter with three paragraphs.
    assert len(chapters) == 1
    assert len(chapters[0].segments) == 3


def test_parse_document_dispatch(tmp_path):
    md = tmp_path / "book.md"
    md.write_text("# Title\n\n## Ch1\n\nHello.\n", encoding="utf-8")
    chapters = parse_document(md)
    assert any(c.heading == "Ch1" for c in chapters)


def test_parse_document_rejects_unknown(tmp_path):
    bad = tmp_path / "book.pdf"
    bad.write_text("x", encoding="utf-8")
    try:
        parse_document(bad)
        assert False, "expected ValueError"
    except ValueError:
        pass
