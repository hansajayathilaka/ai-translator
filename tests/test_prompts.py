from app.gemini.prompts import TRANSLATOR_ROLE, translate_batch_prompt
from app.models import BookContext, GlossaryEntry, GlossaryStatus


def _glossary():
    return [
        GlossaryEntry(
            id=1, project_id=1, source_term="ආලෝකය", target_term="the Light",
            notes="key motif", status=GlossaryStatus.APPROVED.value,
        )
    ]


def test_translator_role_mentions_quality_and_langs():
    role = TRANSLATOR_ROLE.format(src="Sinhala", tgt="English")
    assert "Sinhala" in role and "English" in role
    assert "voice" in role.lower()


def test_translate_prompt_includes_all_context_layers():
    ctx = BookContext(project_id=1, domain="Philosophy", tone="formal", summary="A treatise.")
    prompt = translate_batch_prompt(
        src="Sinhala",
        tgt="English",
        book_ctx=ctx,
        chapter_summary="This chapter introduces the Light.",
        glossary=_glossary(),
        previous_translation="The previous sentence.",
        segments=[(10, "ආලෝකය විශිෂ්ටයි.")],
    )
    assert "BOOK CONTEXT:" in prompt
    assert "Philosophy" in prompt
    assert "CHAPTER CONTEXT:" in prompt
    assert "GLOSSARY" in prompt
    assert "the Light" in prompt
    assert "PREVIOUS PARAGRAPH" in prompt
    assert "[10]" in prompt


def test_translate_prompt_omits_empty_blocks():
    prompt = translate_batch_prompt(
        src="Sinhala",
        tgt="English",
        book_ctx=BookContext(project_id=1),
        chapter_summary="",
        glossary=[],
        previous_translation="",
        segments=[(1, "text")],
    )
    assert "BOOK CONTEXT:" not in prompt
    assert "CHAPTER CONTEXT:" not in prompt
    assert "GLOSSARY" not in prompt
    assert "PREVIOUS PARAGRAPH" not in prompt
