# CourseSimplifier – Implementation Plan

## Confirmed Design Decisions

| Decision | Choice |
|---|---|
| Granite model ID | Configurable via `.env` key `WATSONX_MODEL_ID` (default fallback: `ibm/granite-3-8b-instruct`) |
| PDF left panel | Text-only preview in a styled scrollable panel — no extra system dependencies |
| App logo | `assets/logo.png` supplied manually by user; sidebar falls back to text-only if file is missing |


## Top-Level Overview

Build **CourseSimplifier**, a Streamlit-based AI SaaS web application that replicates the visual style of TalkPDF (`ui.jpg`) and helps students simplify academic content using IBM Granite via `ibm-watsonx-ai`.

The application has three layers:
- **UI layer** (`app.py`) — Streamlit components + heavy custom CSS
- **AI layer** (`granite.py`) — IBM Granite model client
- **PDF layer** (`pdf_processor.py`) — PyPDF text extraction

The reference image (`ui.jpg`) drives every visual decision: dark navy sidebar, white dual-panel workspace (PDF viewer left, chat right), clean top bar, chat bubbles, and bottom input bar.

---

## Design Token Reference (extracted from ui.jpg)

| Token | Value |
|---|---|
| Sidebar background | `#0d1b2a` (dark navy) |
| Sidebar text | `#ffffff` / `#94a3b8` |
| Sidebar CTA button | `#2563eb` (blue), white text, rounded |
| Sidebar active item | `#1e293b` (slightly lighter navy) |
| Main background | `#f8fafc` (near white) |
| Panel background | `#ffffff` |
| Top bar border | `#e2e8f0` |
| Primary accent | `#4f46e5` (indigo/violet) for CourseSimplifier |
| User chat bubble | `#2563eb` (blue), white text |
| AI chat bubble | `#f1f5f9` (light gray), dark text |
| Font | Inter / system-ui |
| Border radius (cards) | `12px` |
| Border radius (buttons) | `8px` |
| Shadow | `0 1px 3px rgba(0,0,0,0.08)` |

---

## Sub-Tasks

---

### Sub-Task 1 — Project Scaffold & Environment Setup

**Status:** `[ ] pending`

**Intent:**
Create the project file structure, install dependencies, and set up environment variable loading before any application code is written.

**Expected Outcomes:**
- `CourseSimplifier/` directory contains all required files
- `requirements.txt` lists all dependencies with no extras
- `.env` template file is in place
- `.gitignore` excludes `.env` and `__pycache__`
- `assets/` folder exists for the logo placeholder

**Todo List:**
1. Create `requirements.txt` with: `streamlit`, `ibm-watsonx-ai`, `pypdf`, `python-dotenv`, `Pillow`
2. Create `.env` with placeholder keys: `WATSONX_API_KEY`, `WATSONX_PROJECT_ID`, `WATSONX_URL`
3. Create `.gitignore` excluding `.env`, `__pycache__/`, `*.pyc`, `.streamlit/secrets.toml`
4. Create `assets/` directory with a placeholder `logo.png` (simple SVG-to-PNG or text placeholder)
5. Create empty stub files: `app.py`, `granite.py`, `pdf_processor.py`

**Relevant Context:**
- Root path: `CourseSimplifier/`
- No existing files except `ui.jpg`

---

### Sub-Task 2 — Custom CSS & Global Styling

**Status:** `[ ] pending`

**Intent:**
Write all the custom CSS that transforms the default Streamlit appearance into the dark-sidebar / white-workspace TalkPDF layout shown in `ui.jpg`. This CSS is injected once at app startup via `st.markdown(..., unsafe_allow_html=True)`.

**Expected Outcomes:**
- Streamlit default padding, hamburger menu, footer, and deploy button are hidden
- Sidebar has dark navy background, white text, correct width (~280px)
- Main area has light `#f8fafc` background
- Buttons, cards, inputs, and chat bubbles match the design tokens above
- The app looks polished on a 1280px+ desktop viewport

**Todo List:**
1. Hide Streamlit chrome: `#MainMenu`, `footer`, `.stDeployButton`, default top padding
2. Style sidebar: `section[data-testid="stSidebar"]` → dark navy background, padding, white text
3. Style sidebar "New Session" button → blue background, white text, full width, rounded
4. Style navigation items (Workspace, My Documents, etc.) → ghost hover state, left-padding
5. Style main workspace → light background, remove default block padding
6. Style file uploader area → dashed border, centered icon, hover highlight
7. Style mode toggle buttons (PDF / Paste Text) → pill-style, indigo active state
8. Style learning-level selector buttons → pill row, indigo selected state
9. Style chat bubbles → user (right-aligned, blue), AI (left-aligned, light gray), rounded
10. Style result panel cards → white background, subtle shadow, `12px` radius
11. Style text input / send button at bottom → matches ui.jpg input bar
12. Add Inter font import via Google Fonts `@import` in CSS

**Relevant Context:**
- All CSS injected via `st.markdown('<style>...</style>', unsafe_allow_html=True)` in `app.py`
- Streamlit sidebar selector: `section[data-testid="stSidebar"]`
- Streamlit main block: `.main .block-container`

---

### Sub-Task 3 — PDF Processing Module

**Status:** `[ ] pending`

**Intent:**
Build `pdf_processor.py` with clean, reusable functions for extracting text from uploaded PDFs. This module must handle edge cases and chunk large documents before they are sent to Granite.

**Expected Outcomes:**
- `extract_text_from_pdf(file)` returns a list of `{"page": n, "text": "..."}` dicts
- `chunk_text(pages, max_chars)` returns manageable text chunks with page references
- Empty pages and scanned PDFs (no extractable text) are handled with clear messages
- Module has no Streamlit dependency — it is pure Python

**Todo List:**
1. Import `pypdf.PdfReader` and handle `ImportError` gracefully
2. Write `extract_text_from_pdf(uploaded_file)` → iterate pages, extract `.extract_text()`, strip whitespace, return list of page dicts
3. Detect scanned PDFs: if all pages return empty text, raise a descriptive `ValueError`
4. Write `chunk_text(pages_list, max_chars=3000)` → concatenate page text with page markers, split into chunks at sentence boundaries where possible
5. Write `get_page_count(uploaded_file)` → return integer page count
6. Write `get_page_text(pages_list, page_number)` → return text for a specific page (1-indexed)
7. Add module-level docstring describing the architecture and noting OCR readiness

**Relevant Context:**
- `pypdf` replaces the deprecated `PyPDF2`
- PyPDF `.extract_text()` returns `None` on some scanned pages — guard with `or ""`

---

### Sub-Task 4 — IBM Granite AI Module

**Status:** `[ ] pending`

**Intent:**
Build `granite.py` as the single point of contact with the IBM watsonx.ai API. It initializes the model, constructs prompts based on learning level, and returns structured responses.

**Expected Outcomes:**
- `GraniteClient` class initializes with credentials from `.env`
- `simplify_content(text, level, context)` returns a structured dict with keys: `explanation`, `key_points`, `terms`, `examples`
- `chat(messages, context)` supports multi-turn conversation with PDF context
- Learning levels map to distinct system prompt instructions
- API errors are caught and returned as user-readable error strings, never raw tracebacks

**Todo List:**
1. Load `.env` with `python-dotenv` at module import time
2. Initialize `ibm_watsonx_ai.foundation_models.ModelInference` with `WATSONX_API_KEY`, `WATSONX_PROJECT_ID`, `WATSONX_URL`
3. Read model ID from `WATSONX_MODEL_ID` env var; default to `ibm/granite-3-8b-instruct` if not set
4. Define `LEVEL_PROMPTS` dict mapping `"beginner"` / `"intermediate"` / `"advanced"` to system prompt strings
5. Write `simplify_content(text, level)` → build prompt requesting JSON-structured output with `explanation`, `key_points` (list), `terms` (dict), `examples` (list); parse and return dict
6. Write `chat(messages_list, pdf_context="")` → format messages as chat history, prepend PDF context as system message, call `.chat()` API, return assistant reply string
7. Add `is_configured()` → returns `True` if all env vars present, used by UI to show config warning
8. Wrap all API calls in `try/except` returning `{"error": "...message..."}` on failure

**Relevant Context:**
- `ibm-watsonx-ai` SDK: `from ibm_watsonx_ai import Credentials` and `ModelInference`
- Chat API: `model.chat(messages=[{"role": "user", "content": "..."}])`
- Region URL: `https://eu-de.ml.cloud.ibm.com`

---

### Sub-Task 5 — Sidebar Component

**Status:** `[ ] pending`

**Intent:**
Build the left sidebar in `app.py` matching the dark navy sidebar from `ui.jpg`, with logo, navigation links, and a "Recent Documents" section populated from session state.

**Expected Outcomes:**
- Sidebar shows "CourseSimplifier" logo + name at the top
- "New Session" button clears all session state and reruns
- Navigation items: Workspace, My Documents, Saved Explanations, Settings (icons + labels)
- "Recent Documents" section lists previously uploaded document names from `st.session_state`
- Active nav item is highlighted
- Sidebar looks exactly like the dark navy panel in `ui.jpg`

**Todo List:**
1. Use `st.sidebar` context for all sidebar content
2. Display logo image from `assets/logo.png` with app name in a flex row (use HTML via `st.markdown`)
3. Add "New Session" button — on click, clear `st.session_state` and call `st.rerun()`
4. Render nav items as styled markdown links or `st.button` with custom CSS class overrides
5. Store active nav page in `st.session_state["current_page"]`
6. Read `st.session_state.get("recent_docs", [])` and render each as a small document card with filename and date
7. Add a collapse/expand toggle icon (cosmetic, matching `<<` in ui.jpg)

**Relevant Context:**
- Sidebar nav items in ui.jpg: document file icon, search, one active document card, then "Search History" with grouped items
- For CourseSimplifier, map "Search History" → "Recent Documents"

---

### Sub-Task 6 — Landing / Upload Screen (Pre-Document State)

**Status:** `[ ] pending`

**Intent:**
Build the main workspace landing page shown before any document is loaded — the welcome heading, mode toggle, upload area, and text paste area.

**Expected Outcomes:**
- Heading: "Understand any course material"
- Subtitle: "Upload your study material or paste text. Let AI make learning easier."
- Two mode toggle pills: "PDF Document" and "Paste Text", with active state highlighted in indigo
- In PDF mode: drag-and-drop styled upload area with PDF icon, instructional text, and Streamlit file uploader
- In Paste Text mode: large text area with placeholder, character count display below
- Learning level selector (Beginner / Intermediate / Advanced) visible in both modes
- "Simplify Content" button in Paste Text mode

**Todo List:**
1. Store `st.session_state["mode"]` = `"pdf"` or `"text"`, default `"pdf"`
2. Render mode toggle using two `st.button` calls styled as pills via CSS class injection
3. In PDF mode: render a styled `<div>` upload card, then embed `st.file_uploader(type=["pdf"])`; on upload, store in `st.session_state["uploaded_file"]`
4. In Paste Text mode: render `st.text_area`, update `st.session_state["pasted_text"]`, show `len(text)` characters below
5. Render learning level selector as three buttons; store selection in `st.session_state["level"]`
6. In Paste Text mode render "Simplify Content" `st.button` → triggers `granite.py` call and stores result in `st.session_state["simplification_result"]`
7. Display simplification result panel (Sub-Task 8) below when result is present

**Relevant Context:**
- `st.file_uploader` returns a `UploadedFile` object or `None`
- Mode state must persist across reruns via `st.session_state`

---

### Sub-Task 7 — Document Workspace (Two-Column PDF + Chat)

**Status:** `[ ] pending`

**Intent:**
Build the two-column workspace that appears after a PDF is uploaded, matching the dual-panel layout in `ui.jpg` — PDF viewer on the left, Granite chat assistant on the right.

**Expected Outcomes:**
- Top bar shows document name + chevron (dropdown cosmetic), bell and avatar icons
- Left panel: PDF page rendered as an image or text preview, zoom display, page navigation (`< 1/N >`)
- Right panel: "Granite Learning Assistant" heading, "Powered by IBM Granite" badge, scrollable chat history, message input bar at bottom matching ui.jpg
- Learning level selector is accessible within the workspace
- Sending a message calls `granite.chat()` with the current PDF page text as context
- Chat history is stored in `st.session_state["chat_history"]`

**Todo List:**
1. Detect `st.session_state.get("uploaded_file")` is not None to switch to workspace view
2. Build top bar with document name using `st.markdown` HTML
3. Use `st.columns([1, 1])` for the two panels
4. Left panel (PDF viewer):
   a. Call `pdf_processor.extract_text_from_pdf()` and cache result in session state
   b. Render current page text in a styled scrollable `<div>` (text-based preview)
   c. Show page navigation: `st.button("<")` / `st.button(">")`, update `st.session_state["current_page"]`
   d. Show zoom label (cosmetic `100%`)
5. Right panel (chat):
   a. Render "Granite Learning Assistant" header with indigo accent and "Powered by IBM Granite" pill badge
   b. Render chat history from `st.session_state["chat_history"]` as styled bubbles (AI left, user right)
   c. At bottom: `st.text_input` + "Send" button; on send, append user message, call `granite.chat()`, append AI response
   d. Show thumbs up/down and copy icons under each AI message (copy via `st.components.v1.html` JS)
   e. Show "Regenerate" button that re-calls the last prompt
6. Add "Remove Document" button that clears `uploaded_file` from session state

**Relevant Context:**
- PDF text rendering: since PyPDF gives text, render it in a styled `<pre>` or formatted `<div>`
- For page-aware context: pass current page text to `granite.chat()` as system context

---

### Sub-Task 8 — Simplification Result Panel

**Status:** `[ ] pending`

**Intent:**
Build the result display panel that shows Granite's structured simplification output — used in both Paste Text mode and optionally triggered from the PDF chat.

**Expected Outcomes:**
- Panel displays: Simplified Explanation, Key Points (bulleted list), Difficult Terms (term → definition), Practical Examples, and a note on original meaning preservation
- Design uses white card with indigo section headings, clean typography
- "Copy Result" button copies full text to clipboard
- "Download Result" button downloads a `.txt` file

**Todo List:**
1. Accept `result_dict` with keys `explanation`, `key_points`, `terms`, `examples`
2. Render each section in a styled card using `st.markdown` with HTML
3. "Copy Result" → inject a JS `navigator.clipboard.writeText(...)` snippet via `st.components.v1.html`
4. "Download Result" → use `st.download_button` with the formatted text as bytes
5. Handle `result_dict.get("error")` and display a styled error card instead

**Relevant Context:**
- `st.download_button` accepts `data=bytes`, `file_name=`, `mime="text/plain"`
- Clipboard JS must be in an iframe-aware snippet

---

### Sub-Task 9 — Session State & Wiring

**Status:** `[ ] pending`

**Intent:**
Ensure all session state keys are initialized at app startup, all components read/write state correctly, and page transitions (landing → workspace → results) work without errors.

**Expected Outcomes:**
- App starts cleanly with no `KeyError` on session state access
- Uploading a PDF transitions to the workspace view
- Removing a document returns to the landing view
- "New Session" clears all state and returns to landing
- Learning level persists across page navigations within the session
- Chat history is preserved when switching between pages

**Todo List:**
1. At top of `app.py`, define `initialize_session_state()` that sets defaults for all keys: `mode`, `level`, `uploaded_file`, `pdf_pages`, `current_page`, `chat_history`, `recent_docs`, `simplification_result`, `pasted_text`, `current_page_nav`
2. Call `initialize_session_state()` on every run before rendering
3. Guard all session state reads with `.get(key, default)` or pre-initialization
4. Ensure "New Session" button does a complete state reset then `st.rerun()`
5. After successful PDF extraction, append `{"name": filename, "date": today}` to `recent_docs`

**Relevant Context:**
- Streamlit re-runs the entire script on every interaction; state must be in `st.session_state`

---

## Component Architecture Diagram

```
app.py
├── initialize_session_state()
├── inject_css()                    ← Sub-Task 2
├── render_sidebar()                ← Sub-Task 5
│   ├── logo + app name
│   ├── New Session button
│   ├── nav items
│   └── recent docs list
└── main()
    ├── [if no PDF uploaded]
    │   ├── landing_header()        ← Sub-Task 6
    │   ├── mode_toggle()
    │   ├── pdf_upload_area()
    │   ├── paste_text_area()
    │   ├── level_selector()
    │   └── simplification_result() ← Sub-Task 8
    └── [if PDF uploaded]
        ├── top_bar()               ← Sub-Task 7
        ├── left_panel()
        │   └── pdf_viewer()
        └── right_panel()
            └── chat_interface()

granite.py                          ← Sub-Task 4
├── GraniteClient.__init__()
├── simplify_content()
├── chat()
└── is_configured()

pdf_processor.py                    ← Sub-Task 3
├── extract_text_from_pdf()
├── chunk_text()
├── get_page_count()
└── get_page_text()
```

---

## File Map

| File | Purpose |
|---|---|
| `app.py` | Main Streamlit entry point, UI orchestration |
| `granite.py` | IBM Granite API client |
| `pdf_processor.py` | PDF text extraction and chunking |
| `requirements.txt` | Python dependencies |
| `.env` | Credentials (not committed) |
| `.gitignore` | Excludes secrets and cache |
| `assets/logo.png` | App logo |

---

## Sub-Task Execution Order

1. Sub-Task 1 — Project Scaffold
2. Sub-Task 2 — CSS & Styling
3. Sub-Task 3 — PDF Processor
4. Sub-Task 4 — Granite Module
5. Sub-Task 5 — Sidebar
6. Sub-Task 6 — Landing Screen
7. Sub-Task 7 — Document Workspace
8. Sub-Task 8 — Result Panel
9. Sub-Task 9 — Session State & Wiring
