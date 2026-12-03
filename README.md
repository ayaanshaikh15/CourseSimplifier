# EduEase AI

An AI-powered study tool that helps students understand complex academic content. Upload a PDF or paste text, and let IBM Granite simplify it — with an interactive chat assistant that answers questions about the document in real time.

---

## Features

- **PDF Viewer** — Upload any text-based PDF and browse it page by page with zoom controls
- **AI Simplification** — Breaks down academic content into a plain-language explanation, key points, difficult terms, and practical examples
- **Document Chat** — Ask questions about the current page and get contextual answers powered by IBM Granite
- **Paste Text Mode** — Paste any academic text directly and simplify it without a PDF
- **Live Document Stats** — Sidebar shows real-time word count, character count, chat message count, and zoom level for the current page
- **Page Jump** — Jump to any page instantly from the sidebar
- **Copy & Download** — Copy simplified results to clipboard or download as a `.txt` file
- **Responsive UI** — Works on desktop, tablet, and mobile with a collapsible sidebar

---

## Project Structure

```
CourseSimplifier/
├── app.py              # Streamlit UI — all pages, layout, and interaction logic
├── granite.py          # IBM watsonx AI client — simplification and chat functions
├── pdf_processor.py    # PDF text extraction and page chunking (PyPDF)
├── requirements.txt    # Python dependencies
├── .env.example        # Template for environment variables
└── assets/             # Static assets
```

---

## Prerequisites

- Python 3.9 or higher
- An [IBM watsonx.ai](https://www.ibm.com/watsonx) account with:
  - API Key
  - Project ID
  - Service URL (e.g. `https://eu-de.ml.cloud.ibm.com`)

---

## Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd CourseSimplifier
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example file and fill in your IBM watsonx credentials:

```bash
cp .env.example .env
```

Edit `.env`:

```env
WATSONX_API_KEY=your_ibm_api_key_here
WATSONX_PROJECT_ID=your_project_id_here
WATSONX_URL=https://eu-de.ml.cloud.ibm.com
WATSONX_MODEL_ID=ibm/granite-4-h-small
```

> `WATSONX_MODEL_ID` is optional — defaults to `ibm/granite-4-h-small` if not set.

### 5. Run the app

```bash
streamlit run app.py
```

The app will open at `http://localhost:8501`.

---

## Usage

### PDF Mode
1. Select **PDF Document** on the landing page
2. Upload a PDF file (text-based, up to 200 MB)
3. The workspace opens with the PDF viewer on the left and the chat on the right
4. Use the **page navigation** and **zoom controls** in the PDF viewer
5. Type a question in the chat input and press **Send** or hit **Enter**

### Text Mode
1. Select **Paste Text** on the landing page
2. Paste any academic content into the text area
3. Click **Simplify Content**
4. View the structured breakdown: explanation, key points, terms, and examples
5. Copy or download the result

### Sidebar
- **New Session** — clears everything and starts fresh
- **Document Stats** — live stats for the currently loaded document (visible after uploading a PDF)
- **Jump to page** — type a page number to navigate directly

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `WATSONX_API_KEY` | ✅ | IBM Cloud API key |
| `WATSONX_PROJECT_ID` | ✅ | watsonx.ai project ID |
| `WATSONX_URL` | ✅ | watsonx.ai service endpoint URL |
| `WATSONX_MODEL_ID` | ❌ | Granite model ID (default: `ibm/granite-4-h-small`) |

---

## Dependencies

| Package | Purpose |
|---|---|
| `streamlit >= 1.32` | Web UI framework |
| `ibm-watsonx-ai >= 1.0` | IBM Granite model inference |
| `pypdf >= 4.0` | PDF text extraction |
| `python-dotenv >= 1.0` | `.env` file loading |
| `Pillow >= 10.0` | Image handling |

---

## Limitations

- **Scanned PDFs are not supported** — the PDF must contain extractable text. OCR support can be added in `pdf_processor.py`.
- **Text cap** — content sent to the model is capped at 4,000 characters for simplification and 2,000 characters of PDF context per chat turn.
- **No persistent storage** — session data is in-memory only and clears on page refresh or new session.

---

## License

MIT
