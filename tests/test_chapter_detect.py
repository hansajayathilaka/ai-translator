from app.parsing.chapter_detect import Block, blocks_to_chapters, looks_like_heading


def test_looks_like_heading_chapter_keyword():
    assert looks_like_heading("Chapter 1")
    assert looks_like_heading("CHAPTER ONE: The Beginning")
    assert looks_like_heading("Part II")


def test_looks_like_heading_short_title():
    assert looks_like_heading("The Awakening")
    assert not looks_like_heading("This is a normal sentence that ends with a period.")
    assert not looks_like_heading("")


def test_blocks_to_chapters_splits_on_headings():
    blocks = [
        Block("Chapter 1", True),
        Block("First paragraph.", False),
        Block("Second paragraph.", False),
        Block("Chapter 2", True),
        Block("Third paragraph.", False),
    ]
    chapters = blocks_to_chapters(blocks)
    assert len(chapters) == 2
    assert chapters[0].heading == "Chapter 1"
    assert len(chapters[0].segments) == 2
    assert chapters[1].heading == "Chapter 2"
    assert len(chapters[1].segments) == 1
    assert [c.idx for c in chapters] == [0, 1]


def test_body_before_first_heading_becomes_chapter():
    blocks = [
        Block("Preface text.", False),
        Block("Chapter 1", True),
        Block("Body.", False),
    ]
    chapters = blocks_to_chapters(blocks)
    assert len(chapters) == 2
    assert chapters[0].heading == "Untitled"
    assert chapters[0].segments[0].source_text == "Preface text."


def test_no_headings_yields_single_chapter():
    blocks = [Block("Just some text.", False)]
    chapters = blocks_to_chapters(blocks)
    assert len(chapters) == 1
    assert chapters[0].heading == "Untitled"
