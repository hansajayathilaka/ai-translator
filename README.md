# 🌐 AI Book Translator

A high-quality, **context-aware** book translation app powered by Google
Gemini. It translates large books **chapter-by-chapter / paragraph-by-paragraph**
so you never hit context limits, and it preserves *meaning, tone, register, and
the author's voice* — not just literal words.

Default language pair: **Sinhala ↔ English** (any pair is selectable).

---

## ✨ How it achieves *high-quality* translation

Quality comes from three layers of context fed into **every** translation call,
plus a consistency glossary:

1. **Book context** — On import, the app reads the chapter outline and samples of
   each chapter and asks Gemini to build a profile (subject/domain, genre, tone,
   audience, summary). This profile is attached to every translation.
2. **Chapter context** — Before translating a chapter, it generates a short
   summary of that chapter so local meaning and characters are understood.
3. **Glossary / terminology table** — A persistent, editable map of
   `source term → target term`. After each chapter, Gemini proposes special terms
   (names, jargon, recurring phrases); you approve them, and approved terms are
   injected into all later prompts so the **whole book stays consistent**.

It also keeps **continuity** (the previous paragraph is passed along for flow) and
offers an optional **refine pass** for chapters that need the highest polish.

Everything is stored in a local **SQLite** database, so the workflow is fully
**resumable** — close the app and pick up exactly where you left off.

---

## 📋 Requirements

- Python 3.10+
- A **Gemini API key** — get one free at <https://aistudio.google.com/apikey>

> **Why an API key (not the Gemini CLI)?** As of mid-2026, Gemini Pro models are
> paid-only and the Gemini CLI / Code Assist is being deprecated for individual
> tiers. An API key is the reliable, long-term path and has the most generous
> free-tier limits (Flash models: ~1,500 requests/day, 1M-token context).

---

## 🚀 Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure your API key
cp .env.example .env
#    then edit .env and set GEMINI_API_KEY=...
#    (you can also paste the key in the app sidebar instead)

# 3. Run the app
streamlit run streamlit_app.py
```

The app opens in your browser. A local database is created at
`data/translator.db` and uploaded files live in `data/uploads/` (both gitignored).

---

## 🧭 Workflow (end-to-end)

The app has five pages in the sidebar. Use them in order:

### 1. 📚 Projects
Create a project = one book. Pick the **From** and **To** languages (defaults to
Sinhala → English) and the **Gemini model**. The model dropdown is populated live
from your account; **Flash** is the cost-effective default, **Pro** gives the
highest quality (paid). Open an existing project to resume it.

### 2. 📥 Import & Context
- **Upload** your book — supported formats: **`.docx`**, **`.md`/`.markdown`**,
  **`.txt`**.
- The app **parses chapters and paragraphs**:
  - DOCX: uses Word *Heading* / *Title* styles (falls back to text heuristics).
  - Markdown: uses `#`/`##` headings; paragraphs split on blank lines.
  - If no headings are found, the whole document becomes one chapter.
- Review the parsed chapter tree.
- Click **Generate book context** to build the AI profile, then edit any field
  and **Save**.

### 3. 🌐 Translate
- Pick a chapter (its status icon shows progress).
- **Generate chapter context** (editable) for local accuracy.
- Click **Translate chapter** — paragraphs are translated in batches with full
  context + the approved glossary, and saved as they complete (resumable).
  - *Re-translate everything* overwrites existing translations.
  - *Refine pass* runs a second quality-improvement pass (slower).
- After translating, the app scans the chapter for **glossary candidates**.
- **Review & edit** any paragraph side-by-side; mark paragraphs *reviewed* ⭐.

### 4. 📖 Glossary
Review AI-suggested **candidate** terms, edit their translations, and **Approve**
the ones you want enforced. Add your own terms manually. Approved terms are
automatically applied to all future translations for consistency.

> 💡 **Tip for best results:** approve key glossary terms *early* (after the first
> chapter or two), so the rest of the book translates consistently from the start.

### 5. 📤 Export
Download the translated book as **DOCX** or **Markdown**, with chapter and
paragraph structure preserved. Untranslated paragraphs fall back to their source
text. (DOCX uses a Unicode font with good Sinhala coverage.)

---

## 🗂️ Project structure

```
streamlit_app.py        # entry point (multipage navigation)
app/
  config.py             # paths, defaults, language list, model fallbacks
  db.py / repo.py       # SQLite schema + persistence (resumable state)
  models.py             # dataclasses
  parsing/              # DOCX + text/Markdown -> chapters/segments
  gemini/               # client (retry/JSON), prompts, context, glossary, translator
  export/               # DOCX + Markdown rebuilders
  ui/pages/             # Streamlit pages
tests/                  # pytest suite (parsing, prompts, glossary, JSON)
```

---

## 🧪 Tests

```bash
python -m pytest
```

Covers chapter detection, document parsing, prompt assembly (all context layers),
glossary relevance filtering, and JSON parsing — no API calls required.

---

## 💰 Cost & model notes

- **Flash** models are free-tier friendly and recommended for most books.
- **Pro** models give the highest quality but are paid — use them (and the
  *Refine pass*) for chapters that need maximum polish.
- The glossary keeps prompts small by only injecting terms that actually appear
  in the current batch, which controls token usage on large books.

## 🔤 Sinhala notes

Gemini handles Sinhala well. DOCX exports request the **Nirmala UI** font for
good Sinhala rendering; install a Sinhala Unicode font if your reader shows
boxes.

## ❓ FAQ

**Can I add PDF support?** It was intentionally left out (PDF text extraction is
unreliable). It can be added later via `pypdf`/`pdfplumber` in `app/parsing/`.

**Is my API key stored?** No. A key pasted in the sidebar lives only in the
session; the `.env` key stays on your machine. Neither is written to the database.
