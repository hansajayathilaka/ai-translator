from app.gemini.client import GeminiError, _parse_json
from app.gemini.translator import _batched, _relevant_glossary
from app.models import GlossaryEntry, GlossaryStatus


def _entry(source, target):
    return GlossaryEntry(
        id=None, project_id=1, source_term=source, target_term=target,
        status=GlossaryStatus.APPROVED.value,
    )


def test_relevant_glossary_filters_by_presence():
    glossary = [_entry("Light", "ආලෝකය"), _entry("Shadow", "සෙවණැල්ල")]
    relevant = _relevant_glossary(glossary, "The Light shines here.")
    assert len(relevant) == 1
    assert relevant[0].source_term == "Light"


def test_relevant_glossary_skips_empty_target():
    glossary = [_entry("Light", "")]
    assert _relevant_glossary(glossary, "The Light.") == []


def test_batched():
    assert list(_batched([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]


def test_parse_json_plain():
    assert _parse_json('{"1": "hello"}') == {"1": "hello"}


def test_parse_json_with_code_fence():
    assert _parse_json('```json\n{"1": "hi"}\n```') == {"1": "hi"}


def test_parse_json_invalid_raises():
    try:
        _parse_json("not json")
        assert False
    except GeminiError:
        pass
