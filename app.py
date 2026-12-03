"""
EduEase AI – AI-Powered Course Content Simplification Platform
"""

import warnings
warnings.filterwarnings("ignore")

import streamlit as st
import datetime
import base64
import os

import granite
import pdf_processor

# ─────────────────────────────────────────────────────────────────────────────
# LOGO — encode once; reused for the AI chat avatar
# ─────────────────────────────────────────────────────────────────────────────
_LOGO_PATH = os.path.join(os.path.dirname(__file__), "assets", "logo.jpg")
with open(_LOGO_PATH, "rb") as _f:
    _LOGO_B64 = base64.b64encode(_f.read()).decode()
LOGO_DATA_URI = f"data:image/jpeg;base64,{_LOGO_B64}"

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="EduEase AI",
    page_icon=":material/school:",
    layout="wide",
    initial_sidebar_state="collapsed",   # start collapsed; JS opens it on desktop
)


# ─────────────────────────────────────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────────────────────────────────────
def initialize_session_state():
    defaults = {
        "mode":                  "pdf",
        "level":                 "Beginner",  # learner proficiency level
        "uploaded_file":         None,
        "pdf_pages":             [],
        "pdf_page":              1,   # current PDF page number (int)
        "chat_history":          [],
        "recent_docs":           [],
        "simplification_result": None,
        "pasted_text":           "",
        "show_workspace":        False,
        "doc_name":              "",
        "total_pages":           1,
        "zoom_level":            100,  # PDF zoom percentage
        "chat_pending":          False,  # True while waiting for AI reply
        "confirm_remove":        False,  # True when remove confirmation is shown
        "_copy_text":            "",     # Text staged for clipboard copy
        # ── Token tracking ──
        "tokens_prompt":         0,
        "tokens_completion":     0,
        "tokens_total":          0,
        "tokens_calls":          0,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

initialize_session_state()

# ─────────────────────────────────────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────
CHAT_SEED = [
    {
        "role": "ai",
        "content": (
            "👋 Welcome to EduEase AI — your personal learning assistant!\n\n"
            "I'm here to help you understand your study material at your own pace. "
            "You can:\n"
            "• Ask me to explain anything on this page\n"
            "• Request simpler or more detailed explanations\n"
            "• Ask follow-up questions on any concept\n"
            "• Request real-world examples or analogies\n\n"
            "What would you like to understand today?"
        ),
        "time": "",
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# SVG ICONS  — inline, no emoji, matches ui.jpg style
# ─────────────────────────────────────────────────────────────────────────────
def svg(path_d, size=16, color="currentColor", vb="0 0 24 24", extra=""):
    """Return a single-path SVG icon as an HTML string."""
    return (
        f'<svg width="{size}" height="{size}" viewBox="{vb}" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round" style="display:inline-block;vertical-align:middle;{extra}">'
        f'<path d="{path_d}"/></svg>'
    )

# Feather-style icon paths (only those actually used)
ICO_FILE      = "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z M14 2v6h6"
ICO_SEARCH    = "M21 21l-6-6m2-5a7 7 0 1 1-14 0 7 7 0 0 1 14 0"
ICO_GRID      = "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z"
ICO_SAVE      = "M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z M17 21v-8H7v8 M7 3v5h8"
ICO_SETTINGS  = "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"
ICO_BELL      = "M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9 M13.73 21a2 2 0 0 1-3.46 0"
ICO_CHAT      = "M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"
ICO_THUMB_UP  = "M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3H14z M7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"
ICO_THUMB_DN  = "M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3H10z M17 2h2.67A2.31 2.31 0 0 1 22 4v7a2.31 2.31 0 0 1-2.33 2H17"
ICO_COPY      = "M20 9h-9a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2v-9a2 2 0 0 0-2-2z M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 0 2 2v1"
ICO_IMAGE     = "M21 19V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2z M8.5 10a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3z M21 15l-5-5L5 21"
ICO_CHEVRON_D = "M6 9l6 6 6-6"
ICO_CHEVRON_L = "M15 18l-6-6 6-6"
ICO_ARROWS_L  = "M19 12H5 M12 19l-7-7 7-7"
ICO_DOTS      = "M12 13a1 1 0 1 0 0-2 1 1 0 0 0 0 2z M19 13a1 1 0 1 0 0-2 1 1 0 0 0 0 2z M5 13a1 1 0 1 0 0-2 1 1 0 0 0 0 2z"
ICO_UPLOAD    = "M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4 M17 8l-5-5-5 5 M12 3v12"


# ─────────────────────────────────────────────────────────────────────────────
# CSS
# ─────────────────────────────────────────────────────────────────────────────
def inject_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif !important;
    }

    /* ── Hide Streamlit chrome ── */
    #MainMenu, footer, header,
    .stDeployButton,
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    [data-testid="stStatusWidget"] { display: none !important; }

    /* ── App shell ── */
    .stApp { background-color: #dde1e9 !important; }
    .main .block-container { padding: 0 !important; max-width: 100% !important; }

    /* Main white card */
    section.main > div:first-child {
        background: #ffffff !important;
        border-radius: 14px !important;
        margin: 16px 16px 16px 0 !important;
        box-shadow: 0 2px 20px rgba(0,0,0,0.10) !important;
        overflow: visible !important;
        min-height: calc(100vh - 32px) !important;
    }
    /* Clip only the visual card border-radius without hiding spinner overlays */
    section.main > div:first-child > div:first-child {
        border-radius: 14px !important;
        overflow: hidden !important;
    }

    /* ── Workspace two-column layout ── */
    /* Wrapper added around st.columns(2) in render_workspace */
    .ws-columns-wrap [data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-wrap: wrap !important;
        gap: 0 !important;
    }
    .ws-columns-wrap [data-testid="stHorizontalBlock"] > div {
        flex: 1 1 420px !important;   /* shrink below 420px → stacks */
        min-width: 0 !important;
    }


    /* ── Sidebar ── */
    section[data-testid="stSidebar"] {
        background-color: #0d1b2a !important;
        min-width: 272px !important; max-width: 272px !important;
        border-right: none !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        background-color: #0d1b2a !important;
        padding: 0 !important; overflow-y: auto !important;
    }

    /* Lock sidebar open on desktop only (> 1024px) */
    @media (min-width: 1025px) {
        section[data-testid="stSidebar"] {
            transform: none !important;
            visibility: visible !important;
            margin-left: 0 !important;
        }
        section[data-testid="stSidebar"][aria-expanded="false"] {
            transform: none !important;
            margin-left: 0 !important;
            visibility: visible !important;
        }
        /* Hide native Streamlit toggle on desktop — we don't need it */
        button[data-testid="collapsedControl"],
        [data-testid="stSidebarCollapseButton"] { display: none !important; }
    }

    /* ── Sidebar slide transition on tablet & mobile ── */
    @media (max-width: 1024px) {
        section[data-testid="stSidebar"] {
            transition: transform 0.25s ease, margin-left 0.25s ease !important;
            position: fixed !important;
            top: 0 !important; left: 0 !important;
            height: 100vh !important;
            z-index: 1000 !important;
            min-width: 272px !important;
            max-width: 272px !important;
            box-shadow: 4px 0 24px rgba(0,0,0,0.25) !important;
        }
        section[data-testid="stSidebar"][aria-expanded="true"] {
            transform: translateX(0) !important;
        }
        section[data-testid="stSidebar"][aria-expanded="false"] {
            transform: translateX(-100%) !important;
            box-shadow: none !important;
        }

        /* Always hide Streamlit's native toggle — we provide our own */
        button[data-testid="collapsedControl"],
        [data-testid="stSidebarCollapseButton"] { display: none !important; }
    }

    /* ── Toggle button & backdrop: base styles (always applied) ── */
    #cs-sidebar-toggle {
        display: none;   /* JS shows it on tablet/mobile; CSS shows it via media query below */
        position: fixed;
        top: 12px; left: 12px;
        z-index: 1100;
        width: 38px; height: 38px;
        background: #0d1b2a;
        border: 1.5px solid #1e3a5f;
        border-radius: 9px;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        transition: background 0.15s ease;
    }
    #cs-sidebar-toggle:hover { background: #1e293b; }
    #cs-sidebar-toggle svg   { display: block; pointer-events: none; }
    #cs-backdrop {
        display: none;
        position: fixed;
        inset: 0;
        background: rgba(0,0,0,0.45);
        z-index: 999;
        cursor: pointer;
    }

    /* Show toggle on tablet & mobile */
    @media (max-width: 1024px) {
        #cs-sidebar-toggle { display: flex; }
    }

    /* ── Button base ── */
    .stButton > button {
        font-family: 'Inter', sans-serif !important;
        font-size: 14px !important; font-weight: 500 !important;
        border: none !important; cursor: pointer !important;
        transition: all 0.15s ease !important;
        outline: none !important; box-shadow: none !important;
    }
    .stButton > button:focus,
    .stButton > button:focus-visible {
        outline: none !important; box-shadow: none !important; border: none !important;
    }

    /* New Session */
    .new-session-btn > button {
        background-color: #2563eb !important; color: #ffffff !important;
        width: 100% !important; padding: 10px 16px !important;
        border-radius: 8px !important; font-weight: 600 !important; font-size: 14px !important;
    }
    .new-session-btn > button:hover { background-color: #1d4ed8 !important; }

    /* Mode toggle */
    .mode-active > button {
        background-color: #2563eb !important; color: #ffffff !important;
        border-radius: 8px !important; padding: 8px 20px !important; font-weight: 600 !important;
    }
    .mode-inactive > button {
        background-color: #f1f5f9 !important; color: #374151 !important;
        border: 1px solid #e2e8f0 !important; border-radius: 8px !important; padding: 8px 20px !important;
    }
    .mode-inactive > button:hover { background-color: #e0e7ff !important; border-color: #2563eb !important; }

    /* Send — target the form submit button directly by testid */
    .chat-input-form [data-testid="stFormSubmitButton"] > button {
        background-color: #2563eb !important; color: #ffffff !important;
        border-radius: 8px !important; padding: 0 18px !important;
        font-weight: 600 !important; height: 38px !important; font-size: 14px !important;
        width: 100% !important; margin: 0 !important; display: block !important;
    }
    .chat-input-form [data-testid="stFormSubmitButton"] > button:hover {
        background-color: #1d4ed8 !important;
    }
    .chat-input-form [data-testid="stFormSubmitButton"] {
        margin: 24px 0 0 0 !important; padding: 0 !important;
    }

    /* Chat input form: remove default form border/padding */
    .chat-input-form [data-testid="stForm"] {
        border: none !important; padding: 0 !important;
    }
    /* Keep input + send on one horizontal line, never stack on mobile */
    .chat-input-form [data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        gap: 8px !important;
    }
    .chat-input-form [data-testid="stColumn"]:first-child {
        flex: 1 1 auto !important;
        min-width: 0 !important;
    }
    .chat-input-form [data-testid="stColumn"]:last-child {
        flex: 0 0 72px !important;
        min-width: 72px !important;
    }
    .chat-input-form .stTextInput label { display: none !important; }

    /* Simplify */
    .simplify-btn > button {
        background-color: #2563eb !important; color: #ffffff !important;
        width: 100% !important; padding: 12px 24px !important;
        border-radius: 10px !important; font-weight: 600 !important; font-size: 15px !important;
    }
    .simplify-btn > button:hover { background-color: #1d4ed8 !important; }

    /* Remove / confirm buttons */
    .remove-btn > button {
        background-color: transparent !important; color: #ef4444 !important;
        border: 1px solid #fecaca !important; border-radius: 8px !important;
        padding: 5px 12px !important; font-size: 13px !important; width: 100% !important;
    }
    .remove-btn > button:hover { background-color: #fef2f2 !important; }

    /* Page nav + zoom buttons */
    .page-nav > button {
        background-color: #f8fafc !important; color: #374151 !important;
        border: 1px solid #e2e8f0 !important; border-radius: 6px !important;
        padding: 0 !important; font-size: 15px !important; font-weight: 700 !important;
        width: 100% !important; height: 32px !important; line-height: 1 !important;
    }
    .page-nav > button:hover { background-color: #dbeafe !important; border-color: #2563eb !important; color: #1d4ed8 !important; }

    /* Toolbar row: always horizontal, never stack */
    .pdf-toolbar-row [data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 0 !important;
    }
    .pdf-toolbar-row [data-testid="stColumn"] {
        flex: 1 1 0% !important;
        min-width: 0 !important;
        width: auto !important;
        padding: 0 2px !important;
    }
    /* Spacer column (#7): let it shrink on mobile */
    .pdf-toolbar-row [data-testid="stColumn"]:nth-child(7) {
        flex: 0 1 0% !important;
    }
    /* Remove column: auto-sized to its content */
    .pdf-toolbar-row [data-testid="stColumn"]:last-child {
        flex: 0 0 auto !important;
        min-width: 80px !important;
    }

    /* Action buttons */
    .action-btn > button, .action-btn > div > button {
        background-color: #f8fafc !important; color: #374151 !important;
        border: 1px solid #e2e8f0 !important; border-radius: 8px !important;
        padding: 7px 16px !important; font-size: 13px !important; font-weight: 500 !important;
    }
    .action-btn > button:hover, .action-btn > div > button:hover {
        background-color: #dbeafe !important; border-color: #2563eb !important; color: #1d4ed8 !important;
    }

    /* ── Inputs ── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        border-radius: 8px !important; border: 1px solid #e2e8f0 !important;
        font-family: 'Inter', sans-serif !important; font-size: 14px !important;
        padding: 10px 14px !important; background-color: #ffffff !important; color: #1f2328 !important;
    }
    .stTextInput > div > div > input::placeholder,
    .stTextArea > div > div > textarea::placeholder {
        color: #9ca3af !important; opacity: 1 !important;
    }
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #2563eb !important; box-shadow: 0 0 0 3px rgba(37,99,235,0.08) !important;
    }
    /* Chat input: override vertical padding so height stays exactly 38px */
    .chat-input-form .stTextInput > div > div > input {
        padding-top: 0 !important; padding-bottom: 0 !important;
        height: 38px !important; line-height: 38px !important;
    }

    /* ── File uploader ── */
    [data-testid="stFileUploader"] {
        background: #f8fbff !important; border: 2px dashed #bfdbfe !important;
        border-radius: 12px !important; padding: 0 !important;
    }
    [data-testid="stFileUploader"]:hover { border-color: #2563eb !important; background-color: #eff6ff !important; }

    /* ── Dropzone: tall, centered, no button ── */
    [data-testid="stFileUploaderDropzone"] {
        background: transparent !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 40px 24px 36px !important;
        min-height: 220px !important;
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 0 !important;
        cursor: pointer !important;
    }

    /* Hide the Upload button — the entire zone is already clickable */
    [data-testid="stFileUploaderDropzone"] button {
        display: none !important;
    }

    /* Hide default instructions text — we inject our own via ::before/::after */
    [data-testid="stFileUploaderDropzoneInstructions"] {
        display: none !important;
    }

    /* Upload icon via CSS background on a pseudo-element */
    [data-testid="stFileUploaderDropzone"]::before {
        content: "";
        display: block;
        width: 44px;
        height: 44px;
        margin-bottom: 14px;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='44' height='44' viewBox='0 0 24 24' fill='none' stroke='%232563eb' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E%3Cpath d='M17 8l-5-5-5 5'/%3E%3Cline x1='12' y1='3' x2='12' y2='15'/%3E%3C/svg%3E");
        background-repeat: no-repeat;
        background-size: contain;
    }

    /* "Upload your study material" heading */
    [data-testid="stFileUploaderDropzone"]::after {
        content: "Upload your study material";
        display: block;
        font-family: 'Inter', sans-serif;
        font-size: 15px;
        font-weight: 600;
        color: #1f2328;
        margin-bottom: 6px;
    }

    /* "Drag and drop" subtext — injected via a hidden span trick using the section label */
    [data-testid="stFileUploader"] > label {
        display: block !important;
        text-align: center !important;
        font-size: 13px !important;
        color: #6b7280 !important;
        margin-top: -28px !important;   /* pull up under the ::after heading */
        margin-bottom: 0 !important;
        pointer-events: none !important;
    }

    /* ── Scrollbars ── */
    ::-webkit-scrollbar { width: 5px; height: 5px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #94a3b8; }

    /* ── Column gap: only zero out workspace columns; keep chat-form gap ── */
    .ws-columns-wrap > [data-testid="stHorizontalBlock"] { gap: 0 !important; }
    .chat-input-form [data-testid="stHorizontalBlock"]   { gap: 8px !important; }

    /* ── Collapse 1px st.iframe JS-only placeholders ── */
    iframe[height="1"] {
        height: 0 !important; border: none !important;
        display: block !important; margin: 0 !important; padding: 0 !important;
    }

    /* ════════════════════════════════════════════
       RESPONSIVE — Tablet  (≤ 1024px)
    ════════════════════════════════════════════ */
    @media (max-width: 1024px) {
        section[data-testid="stSidebar"] {
            min-width: 240px !important;
            max-width: 240px !important;
        }

        /* Main card: no left margin (sidebar is floating overlay) */
        section.main > div:first-child {
            margin: 12px 12px 12px 12px !important;
        }

        h1 { font-size: 22px !important; }

        .mode-active > button, .mode-inactive > button {
            padding: 7px 14px !important;
            font-size: 13px !important;
        }

        .landing-wrap { padding: 15px 24px 32px !important; }

        /* Workspace top bar */
        .workspace-topbar { padding: 10px 18px !important; }

        /* PDF viewer + chat: slightly less height on tablet */
        .pdf-page-content,
        .chat-msgs-wrap {
            height: calc(100vh - 240px) !important;
            min-height: 300px !important;
        }
    }

    /* ════════════════════════════════════════════
       RESPONSIVE — Mobile  (≤ 768px)
    ════════════════════════════════════════════ */
    @media (max-width: 768px) {
        section[data-testid="stSidebar"] {
            min-width: 0 !important;
            max-width: 85vw !important;
        }

        /* Full-width card, small margin all round */
        section.main > div:first-child {
            margin: 6px !important;
            border-radius: 10px !important;
        }

        /* Streamlit's auto left-margin for sidebar must be 0 on mobile */
        .main { margin-left: 0 !important; }
        [data-testid="stAppViewContainer"] { margin-left: 0 !important; }

        /* Landing */
        .landing-wrap { padding: 14px 16px 24px !important; }
        h1 { font-size: 20px !important; }

        /* Mode toggle: full width */
        .mode-active > button, .mode-inactive > button {
            padding: 8px 10px !important;
            font-size: 13px !important;
            width: 100% !important;
        }

        /* File uploader: shorter on mobile */
        [data-testid="stFileUploaderDropzone"] {
            padding: 24px 16px 20px !important;
            min-height: 160px !important;
        }

        /* Workspace: stack columns vertically */
        .ws-columns-wrap [data-testid="stHorizontalBlock"] {
            flex-direction: column !important;
        }
        .ws-columns-wrap [data-testid="stHorizontalBlock"] > div {
            flex: 1 1 100% !important;
            min-width: 0 !important;
            border-right: none !important;
            border-bottom: 1px solid #e2e8f0 !important;
        }

        /* PDF viewer + chat: natural height on mobile (no fixed vh) */
        .pdf-page-content {
            height: auto !important;
            min-height: 240px !important;
            max-height: 50vh !important;
            padding: 16px !important;
        }
        .chat-msgs-wrap {
            height: auto !important;
            min-height: 240px !important;
            max-height: 45vh !important;
            padding: 10px 12px !important;
        }

        /* Workspace top bar */
        .workspace-topbar { padding: 10px 14px !important; }
        .workspace-topbar span { font-size: 13px !important; }

        /* Toolbar: compact buttons */
        .page-nav > button {
            height: 28px !important;
            font-size: 13px !important;
            min-width: 28px !important;
        }
        /* Spacer column invisible on mobile */
        .pdf-toolbar-row [data-testid="stColumn"]:nth-child(7) {
            display: none !important;
        }

        /* Chat Send column: narrower on mobile */
        .chat-input-form [data-testid="stColumn"]:last-child {
            flex: 0 0 64px !important;
            min-width: 64px !important;
            width: 64px !important;
        }
        /* Send button */
        .send-btn > button,
        .send-btn > div > button {
            font-size: 13px !important;
            padding: 0 8px !important;
            height: 36px !important;
        }

        /* Chat input */
        .chat-input-form .stTextInput input {
            height: 36px !important;
            font-size: 13px !important;
        }

        /* Result panel */
        .result-panel { padding: 16px !important; }

        /* Action buttons */
        .action-btn > button, .action-btn > div > button {
            padding: 6px 10px !important;
            font-size: 12px !important;
        }

        /* Simplify button */
        .simplify-btn > button { font-size: 14px !important; }
    }

    /* ════════════════════════════════════════════
       RESPONSIVE — Small mobile  (≤ 480px)
    ════════════════════════════════════════════ */
    @media (max-width: 480px) {
        section[data-testid="stSidebar"] { max-width: 100vw !important; }

        section.main > div:first-child {
            margin: 0 !important;
            border-radius: 0 !important;
            min-height: 100vh !important;
        }

        .landing-wrap { padding: 10px 12px 20px !important; }
        h1 { font-size: 18px !important; }

        /* PDF and chat containers: more compact */
        .pdf-page-content { max-height: 40vh !important; }
        .chat-msgs-wrap   { max-height: 38vh !important; }

        /* Top bar: single line */
        .workspace-topbar {
            padding: 8px 10px !important;
            flex-wrap: wrap !important;
            gap: 6px !important;
        }

        /* Toolbar: hide the spacer column visually, shrink text */
        .page-nav > button {
            height: 26px !important;
            font-size: 12px !important;
        }

        /* File uploader */
        [data-testid="stFileUploaderDropzone"] {
            padding: 16px 12px !important;
            min-height: 120px !important;
        }
        [data-testid="stFileUploaderDropzone"]::before {
            width: 32px !important; height: 32px !important;
            margin-bottom: 8px !important;
        }
        [data-testid="stFileUploaderDropzone"]::after {
            font-size: 13px !important;
        }

        /* Confirm remove banner */
        [style*="background:#fef2f2"] p { font-size: 12px !important; }
    }

    /* ── Spinner text: force black so it's visible on white background ── */
    [data-testid="stSpinner"] p,
    .stSpinner > div > p {
        color: #1f2328 !important;
    }

    </style>
    """, unsafe_allow_html=True)

    # ── Hamburger toggle + backdrop injected via st.iframe ──
    # Runs inside a same-origin iframe; window.parent.document is accessible.
    # All DOM work targets the PARENT document (the real Streamlit page).
    st.iframe("""
    <script>
    (function() {
      var pd = window.parent.document;

      var HAMBURGER = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>';
      var CLOSE_X   = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';

      /* ── Helpers ── */
      function getSidebar() {
        return pd.querySelector('section[data-testid="stSidebar"]');
      }

      function isOpen() {
        var sb = getSidebar();
        return !!(sb && sb.getAttribute('aria-expanded') === 'true');
      }

      /* Toggle by clicking the native Streamlit button (works even when hidden).
         Falls back to direct aria-expanded flip if no native button found. */
      function toggleSidebar() {
        /* Try the collapsed-state button first */
        var b = pd.querySelector('button[data-testid="collapsedControl"]');
        /* Then the expanded-state close button inside the sidebar */
        if (!b) b = pd.querySelector('[data-testid="stSidebarCollapseButton"] button');
        if (b) {
          /* Temporarily make it visible so the click registers */
          var prev = b.style.display;
          b.style.display = 'block';
          b.click();
          b.style.display = prev;
          return;
        }
        /* Last resort: flip aria-expanded directly */
        var sb = getSidebar();
        if (sb) {
          sb.setAttribute('aria-expanded', isOpen() ? 'false' : 'true');
        }
      }

      function isDesktop() {
        return window.parent.innerWidth > 1024;
      }

      function applyState(open) {
        var backdrop = pd.getElementById('cs-backdrop');
        var toggle   = pd.getElementById('cs-sidebar-toggle');
        /* Backdrop only on mobile/tablet — never darken the screen on desktop */
        if (backdrop) backdrop.style.display = (!isDesktop() && open) ? 'block' : 'none';
        if (toggle)   toggle.innerHTML       = open ? CLOSE_X : HAMBURGER;
      }

      /* ── Inject toggle button once ── */
      if (!pd.getElementById('cs-sidebar-toggle')) {
        var btn = pd.createElement('button');
        btn.id = 'cs-sidebar-toggle';
        btn.setAttribute('aria-label', 'Toggle sidebar');
        btn.innerHTML = HAMBURGER;
        btn.addEventListener('click', function(e) {
          e.stopPropagation();
          toggleSidebar();
          setTimeout(function() { applyState(isOpen()); }, 150);
        });
        pd.body.appendChild(btn);
      }

      /* ── Inject backdrop once ── */
      if (!pd.getElementById('cs-backdrop')) {
        var bd = pd.createElement('div');
        bd.id = 'cs-backdrop';
        bd.style.display = 'none';
        bd.addEventListener('click', function() {
          if (isOpen()) toggleSidebar();
          setTimeout(function() { applyState(false); }, 150);
        });
        pd.body.appendChild(bd);
      }

      /* ── MutationObserver: keep button icon and backdrop in sync ── */
      function attachObserver() {
        var sb = getSidebar();
        if (!sb) { setTimeout(attachObserver, 200); return; }
        if (sb._csObserved) { applyState(isOpen()); return; }
        sb._csObserved = true;
        new MutationObserver(function() {
          applyState(isOpen());
        }).observe(sb, { attributes: true, attributeFilter: ['aria-expanded'] });
        applyState(isOpen());
      }
      attachObserver();

      /* ── Desktop: ensure sidebar is open on load and after resize ── */
      function ensureOpenOnDesktop() {
        if (window.parent.innerWidth > 1024 && !isOpen()) {
          toggleSidebar();
        }
      }
      /* Debounce resize to avoid double-toggle */
      var _resizeTimer;
      window.parent.addEventListener('resize', function() {
        clearTimeout(_resizeTimer);
        _resizeTimer = setTimeout(ensureOpenOnDesktop, 200);
      });
      setTimeout(ensureOpenOnDesktop, 450);
    })();
    </script>
    """, height=1)


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        # ── Logo row: circular image + app name side by side ──
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:10px;padding:16px 14px 10px;">'
            f'<img src="{LOGO_DATA_URI}" '
            f'style="width:36px;height:36px;border-radius:50%;object-fit:cover;flex-shrink:0;">'
            f'<span style="font-size:16px;font-weight:700;color:#ffffff;letter-spacing:-0.3px;">EduEase AI</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # New Session button + Level selector side by side
        st.markdown('<div style="padding:0 14px 10px;">', unsafe_allow_html=True)
        btn_col, lvl_col = st.columns([1.1, 1])
        with btn_col:
            st.markdown('<div class="new-session-btn">', unsafe_allow_html=True)
            if st.button("+ New Session", key="new_session"):
                keys_to_clear = list(st.session_state.keys())
                for k in keys_to_clear:
                    del st.session_state[k]
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        with lvl_col:
            st.markdown("""
            <style>
            /* Style the selectbox inside sidebar to match dark theme */
            section[data-testid="stSidebar"] .stSelectbox label {
                font-size: 10px !important;
                font-weight: 600 !important;
                color: #64748b !important;
                text-transform: uppercase !important;
                letter-spacing: 0.7px !important;
                margin-bottom: 2px !important;
            }
            section[data-testid="stSidebar"] .stSelectbox > div > div {
                background-color: #1e293b !important;
                border: 1px solid #334155 !important;
                border-radius: 8px !important;
                color: #ffffff !important;
                font-size: 13px !important;
                font-weight: 500 !important;
                min-height: 36px !important;
            }
            section[data-testid="stSidebar"] .stSelectbox > div > div:hover {
                border-color: #2563eb !important;
            }
            section[data-testid="stSidebar"] .stSelectbox svg {
                fill: #94a3b8 !important;
            }
            </style>
            """, unsafe_allow_html=True)
            selected_level = st.selectbox(
                "Level",
                options=["Beginner", "Intermediate", "Advanced"],
                index=["Beginner", "Intermediate", "Advanced"].index(
                    st.session_state.get("level", "Beginner")
                ),
                key="level_selectbox",
                label_visibility="visible",
            )
            if selected_level != st.session_state.get("level"):
                st.session_state["level"] = selected_level
                st.session_state["simplification_result"] = None
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

        

        # Active document card
        if st.session_state.get("show_workspace") and st.session_state.get("doc_name"):
            doc_name = st.session_state["doc_name"]
            short = doc_name[:22] + "…" if len(doc_name) > 22 else doc_name
            st.markdown(f"""
            <div style="margin:0 14px 10px;background:#1e293b;border-radius:10px;
                        padding:12px 14px;display:flex;align-items:center;gap:10px;">
                {svg(ICO_CHEVRON_L, 14, "#475569")}
                <div style="width:34px;height:34px;border-radius:8px;background:#0f172a;
                            display:flex;align-items:center;justify-content:center;flex-shrink:0;">
                    {svg(ICO_FILE, 18, "#38bdf8")}
                </div>
                <div style="overflow:hidden;">
                    <div style="font-size:13px;font-weight:600;color:#ffffff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{short}</div>
                    <div style="font-size:11px;color:#64748b;">{datetime.date.today().strftime("%d %b %Y")}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown('<hr style="border:none;border-top:1px solid #1a2d3f;margin:4px 14px 12px;">', unsafe_allow_html=True)

        # ── Document stats panel ──
        pages      = st.session_state.get("pdf_pages", [])
        current_pg = st.session_state.get("pdf_page", 1)
        total_pgs  = st.session_state.get("total_pages", 0)
        zoom       = st.session_state.get("zoom_level", 100)

        if pages and st.session_state.get("show_workspace"):
            # Word / char count for the current page
            page_text  = next((p["text"] for p in pages if p["page"] == current_pg), "")
            word_count = len(page_text.split()) if page_text else 0
            char_count = len(page_text) if page_text else 0
            chat_msgs  = len([m for m in st.session_state.get("chat_history", []) if m["role"] != "ai"])

            def stat_row(icon, label, value):
                return (
                    f'<div style="display:flex;align-items:center;justify-content:space-between;'
                    f'padding:9px 14px;border-radius:8px;margin-bottom:4px;background:#1e293b;">'
                    f'<span style="font-size:12px;color:#94a3b8;">{icon}&nbsp;{label}</span>'
                    f'<span style="font-size:13px;font-weight:600;color:#e2e8f0;">{value}</span>'
                    f'</div>'
                )

            stats_html = (
                '<div style="padding:0 8px 12px;">'
                '<div style="font-size:10px;font-weight:600;color:#475569;text-transform:uppercase;'
                'letter-spacing:0.8px;padding:0 6px 8px;">Document Stats</div>'
                + stat_row("📄", "Current Page",  f"{current_pg} / {total_pgs}")
                + stat_row("📝", "Words on Page", f"{word_count:,}")
                + stat_row("🔡", "Characters",    f"{char_count:,}")
                + stat_row("💬", "Your Messages", str(chat_msgs))
                + stat_row("🔍", "Zoom",          f"{zoom}%")
                + '</div>'
            )
            st.markdown(stats_html, unsafe_allow_html=True)

            # Page jump input
            st.markdown('<div style="padding:0 14px 12px;">', unsafe_allow_html=True)
            jump = st.number_input(
                "Jump to page",
                min_value=1,
                max_value=max(total_pgs, 1),
                value=current_pg,
                step=1,
                key="sidebar_page_jump",
                label_visibility="visible",
            )
            if jump != current_pg:
                st.session_state["pdf_page"] = int(jump)
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        else:
            # No document loaded yet
            st.markdown(f"""
            <div style="padding:16px 14px;text-align:center;">
                <div style="width:40px;height:40px;border-radius:10px;background:#1e293b;
                            display:flex;align-items:center;justify-content:center;margin:0 auto 10px;">
                    {svg(ICO_FILE, 20, "#475569")}
                </div>
                <p style="font-size:12px;color:#475569;margin:0;line-height:1.6;">
                    Upload a PDF to see<br>live document stats here.
                </p>
            </div>
            """, unsafe_allow_html=True)

        st.markdown('<hr style="border:none;border-top:1px solid #1a2d3f;margin:4px 14px 8px;">', unsafe_allow_html=True)

        # ── Token usage panel ──
        t_prompt     = st.session_state.get("tokens_prompt",     0)
        t_completion = st.session_state.get("tokens_completion", 0)
        t_total      = st.session_state.get("tokens_total",      0)
        t_calls      = st.session_state.get("tokens_calls",      0)

        st.markdown(f"""
        <div style="padding:0 8px 14px;">
            <div style="font-size:10px;font-weight:600;color:#475569;text-transform:uppercase;
                        letter-spacing:0.8px;padding:0 6px 8px;">Token Usage — This Session</div>
            <div style="display:flex;align-items:center;justify-content:space-between;
                        padding:9px 14px;border-radius:8px;margin-bottom:4px;background:#1e293b;">
                <span style="font-size:12px;color:#94a3b8;">⬆️&nbsp;Prompt</span>
                <span style="font-size:13px;font-weight:600;color:#e2e8f0;">{t_prompt:,}</span>
            </div>
            <div style="display:flex;align-items:center;justify-content:space-between;
                        padding:9px 14px;border-radius:8px;margin-bottom:4px;background:#1e293b;">
                <span style="font-size:12px;color:#94a3b8;">⬇️&nbsp;Completion</span>
                <span style="font-size:13px;font-weight:600;color:#e2e8f0;">{t_completion:,}</span>
            </div>
            <div style="display:flex;align-items:center;justify-content:space-between;
                        padding:9px 14px;border-radius:8px;margin-bottom:4px;background:#0f172a;
                        border:1px solid #2563eb;">
                <span style="font-size:12px;color:#94a3b8;">🔢&nbsp;Total</span>
                <span style="font-size:13px;font-weight:700;color:#38bdf8;">{t_total:,}</span>
            </div>
            <div style="display:flex;align-items:center;justify-content:space-between;
                        padding:9px 14px;border-radius:8px;background:#1e293b;">
                <span style="font-size:12px;color:#94a3b8;">📡&nbsp;API Calls</span>
                <span style="font-size:13px;font-weight:600;color:#e2e8f0;">{t_calls}</span>
            </div>
            <p style="font-size:10px;color:#334155;margin:8px 6px 0;line-height:1.5;">
                Resets on "+ New Session"
            </p>
        </div>
        """, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# RESULT PANEL
# ─────────────────────────────────────────────────────────────────────────────
def render_result_panel(result: dict):
    if result.get("error"):
        st.markdown(f"""
        <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:12px;padding:20px 24px;margin-top:16px;">
            <b style="color:#dc2626;">Error</b>
            <p style="color:#991b1b;margin:8px 0 0;">{result['error']}</p>
        </div>""", unsafe_allow_html=True)
        return

    explanation = result.get("explanation", "")
    key_points  = result.get("key_points",  [])
    terms       = result.get("terms",       {})
    examples    = result.get("examples",    [])

    points_html = "".join(
        f'<li style="margin-bottom:7px;color:#374151;font-size:14px;line-height:1.6;">{p}</li>'
        for p in key_points
    )
    terms_html = "".join(
        f'<div style="display:flex;gap:12px;padding:9px 0;border-bottom:1px solid #f1f5f9;">'
        f'<span style="font-weight:600;color:#2563eb;font-size:14px;min-width:120px;">{t}</span>'
        f'<span style="color:#374151;font-size:14px;">{d}</span></div>'
        for t, d in terms.items()
    )
    examples_html = "".join(
        f'<div style="background:#f0fdf4;border-radius:8px;padding:10px 14px;margin-bottom:8px;font-size:14px;color:#374151;">{ex}</div>'
        for ex in examples
    )
    full_text = (
        "=== Simplified Explanation ===\n" + explanation + "\n\n"
        "=== Key Points ===\n" + "\n".join(f"• {p}" for p in key_points) + "\n\n"
        "=== Terms ===\n" + "\n".join(f"{t}: {d}" for t, d in terms.items()) + "\n\n"
        "=== Examples ===\n" + "\n".join(f"• {e}" for e in examples)
    )

    st.markdown(f"""
    <div style="background:#ffffff;border:1px solid #e5e7eb;border-radius:14px;
                padding:28px 32px;margin-top:16px;box-shadow:0 1px 4px rgba(0,0,0,0.06);">
        <div style="display:flex;align-items:center;gap:10px;margin-bottom:20px;">
            <div style="width:32px;height:32px;border-radius:8px;background:#dbeafe;
                        display:flex;align-items:center;justify-content:center;">
                {svg(ICO_FILE, 16, "#2563eb")}
            </div>
            <span style="font-size:17px;font-weight:700;color:#1f2328;">Simplified Explanation</span>
        </div>
        <div style="background:#f8fafc;border-left:3px solid #2563eb;border-radius:0 8px 8px 0;
                    padding:16px 20px;margin-bottom:20px;line-height:1.75;color:#374151;font-size:14.5px;">
            {explanation}
        </div>
        <div style="margin-bottom:20px;">
            <h4 style="font-size:12px;font-weight:600;color:#1f2328;text-transform:uppercase;letter-spacing:0.6px;margin-bottom:10px;">Key Points</h4>
            <ul style="padding-left:20px;margin:0;">{points_html}</ul>
        </div>
        <div style="margin-bottom:20px;">
            <h4 style="font-size:12px;font-weight:600;color:#1f2328;text-transform:uppercase;letter-spacing:0.6px;margin-bottom:10px;">Difficult Terms</h4>
            <div style="background:#f8fafc;border-radius:8px;padding:4px 16px;">{terms_html}</div>
        </div>
        <div style="margin-bottom:20px;">
            <h4 style="font-size:12px;font-weight:600;color:#1f2328;text-transform:uppercase;letter-spacing:0.6px;margin-bottom:10px;">Practical Examples</h4>
            {examples_html}
        </div>
        <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:10px 16px;font-size:13px;color:#92400e;">
            The original meaning and accuracy of the content has been preserved.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div style="height:12px;"></div>', unsafe_allow_html=True)

    # Copy uses a hidden text_area + JS to read its value — avoids iframe clipboard restrictions
    c1, c2, _sp = st.columns([1, 1, 4])
    with c1:
        st.markdown('<div class="action-btn">', unsafe_allow_html=True)
        if st.button("Copy Result", key="copy_result"):
            # Inject full_text into session state; JS picks it up from a hidden textarea
            st.session_state["_copy_text"] = full_text
            st.toast("Copied to clipboard!")
        st.markdown('</div>', unsafe_allow_html=True)

    # Hidden textarea + JS copy — rendered outside columns so it's always in DOM
    if st.session_state.get("_copy_text"):
        _escaped = st.session_state["_copy_text"].replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$")
        st.session_state["_copy_text"] = ""   # clear after use
        st.iframe(f"""
        <script>
        (function() {{
          var txt = `{_escaped}`;
          if (navigator.clipboard && navigator.clipboard.writeText) {{
            navigator.clipboard.writeText(txt).catch(function() {{
              /* fallback: execCommand */
              var ta = window.parent.document.createElement('textarea');
              ta.value = txt;
              ta.style.position = 'fixed'; ta.style.opacity = '0';
              window.parent.document.body.appendChild(ta);
              ta.focus(); ta.select();
              window.parent.document.execCommand('copy');
              window.parent.document.body.removeChild(ta);
            }});
          }} else {{
            var ta = window.parent.document.createElement('textarea');
            ta.value = txt;
            ta.style.position = 'fixed'; ta.style.opacity = '0';
            window.parent.document.body.appendChild(ta);
            ta.focus(); ta.select();
            window.parent.document.execCommand('copy');
            window.parent.document.body.removeChild(ta);
          }}
        }})();
        </script>
        """, height=1)
    with c2:
        st.markdown('<div class="action-btn">', unsafe_allow_html=True)
        st.download_button(
            "Download",
            data=full_text.encode("utf-8"),
            file_name="simplified_content.txt",
            mime="text/plain",
            key="download_result",
        )
        st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# LANDING PAGE
# ─────────────────────────────────────────────────────────────────────────────
def render_landing():
    st.markdown('<div class="landing-wrap" style="padding:15px 48px 32px;">', unsafe_allow_html=True)

    # Level badge — top right of landing page
    _landing_level = st.session_state.get("level", "Beginner")
    _level_colors  = {"Beginner": ("#dcfce7", "#15803d"), "Intermediate": ("#fef9c3", "#b45309"), "Advanced": ("#dbeafe", "#1d4ed8")}
    _lbg, _lfg     = _level_colors.get(_landing_level, ("#f3f4f6", "#374151"))
    st.markdown(
        f'<div style="display:flex;justify-content:flex-end;margin-bottom:8px;">'
        f'<span style="background:{_lbg};color:{_lfg};font-size:12px;font-weight:600;'
        f'padding:4px 12px;border-radius:20px;letter-spacing:0.3px;">'
        f'Level: {_landing_level}</span></div>',
        unsafe_allow_html=True,
    )

    # Hero
    st.markdown("""
    <div style="margin-bottom:24px;">
        <h1 style="font-size:26px;font-weight:700;color:#1f2328;line-height:1.3;margin:0 0 8px;">
            Understand any course material
        </h1>
        <p style="font-size:14px;color:#57606a;margin:0;line-height:1.6;">
            Upload your study material or paste text. Let AI make learning easier.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Mode toggle
    st.markdown('<div style="margin-bottom:10px;"><span style="font-size:11px;font-weight:600;color:#6b7280;text-transform:uppercase;letter-spacing:0.7px;">Input Mode</span></div>', unsafe_allow_html=True)

    mode = st.session_state.get("mode", "pdf")
    mc1, mc2, _sp = st.columns([1.2, 1.1, 5])
    with mc1:
        st.markdown(f'<div class="{"mode-active" if mode=="pdf" else "mode-inactive"}">', unsafe_allow_html=True)
        if st.button("PDF Document", key="mode_pdf"):
            st.session_state["mode"] = "pdf"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with mc2:
        st.markdown(f'<div class="{"mode-active" if mode=="text" else "mode-inactive"}">', unsafe_allow_html=True)
        if st.button("Paste Text", key="mode_text"):
            st.session_state["mode"] = "text"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div style="height:16px;"></div>', unsafe_allow_html=True)

    # PDF mode
    if mode == "pdf":
        uploaded = st.file_uploader("Drag and drop your PDF here", type=["pdf"], label_visibility="visible", key="pdf_uploader")

        if uploaded is not None:
            with st.spinner("Reading PDF..."):
                try:
                    pages = pdf_processor.extract_text_from_pdf(uploaded)
                except (ValueError, RuntimeError) as e:
                    st.error(str(e))
                    pages = []
            if pages:
                st.session_state.update({
                    "uploaded_file": uploaded,
                    "doc_name":      uploaded.name,
                    "show_workspace": True,
                    "pdf_pages":     pages,
                    "total_pages":   len(pages),
                    "pdf_page":      1,
                    "zoom_level":    100,
                    "chat_history":  list(CHAT_SEED),
                })
                today = datetime.date.today().strftime("%d %b %Y")
                existing = [d["name"] for d in st.session_state["recent_docs"]]
                if uploaded.name not in existing:
                    st.session_state["recent_docs"].insert(0, {"name": uploaded.name, "date": today})
                st.rerun()

    # Text mode
    else:
        pasted = st.text_area(
            "Paste content",
            value=st.session_state.get("pasted_text", ""),
            placeholder="Paste your academic content here...",
            height=220,
            label_visibility="collapsed",
            key="text_area",
        )
        st.session_state["pasted_text"] = pasted
        st.markdown(f'<p style="font-size:12px;color:#9ca3af;text-align:right;margin-top:4px;">{len(pasted):,} characters</p>', unsafe_allow_html=True)

        st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)
        st.markdown('<div class="simplify-btn">', unsafe_allow_html=True)
        if st.button("Simplify Content", key="simplify_btn"):
            text = st.session_state.get("pasted_text", "").strip()
            if text:
                with st.spinner("Granite is simplifying your content..."):
                    result = granite.simplify_content(text, level=st.session_state.get("level", "Beginner"))
                # ── Accumulate token usage ──
                _u = result.pop("_usage", {})
                st.session_state["tokens_prompt"]     += _u.get("prompt_tokens",     0)
                st.session_state["tokens_completion"]  += _u.get("completion_tokens", 0)
                st.session_state["tokens_total"]       += _u.get("total_tokens",      0)
                st.session_state["tokens_calls"]       += 1
                st.session_state["simplification_result"] = result
                st.rerun()
            else:
                st.warning("Please paste some text before simplifying.")
        st.markdown('</div>', unsafe_allow_html=True)

    if mode == "text" and st.session_state.get("simplification_result"):
        render_result_panel(st.session_state["simplification_result"])

    st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# DOCUMENT WORKSPACE
# ─────────────────────────────────────────────────────────────────────────────
def render_workspace():
    doc_name    = st.session_state.get("doc_name",    "Document.pdf")
    total_pages = st.session_state.get("total_pages", 1)
    current_pg  = st.session_state.get("pdf_page", 1)
    pages       = st.session_state.get("pdf_pages",   [])
    zoom        = st.session_state.get("zoom_level", 100)
    short_name  = doc_name[:40] + "…" if len(doc_name) > 40 else doc_name
    short_doc   = doc_name[:28] + "…" if len(doc_name) > 28 else doc_name

    # Top bar
    _ws_level      = st.session_state.get("level", "Beginner")
    _level_colors  = {"Beginner": ("#dcfce7", "#15803d"), "Intermediate": ("#fef9c3", "#b45309"), "Advanced": ("#dbeafe", "#1d4ed8")}
    _lbg, _lfg     = _level_colors.get(_ws_level, ("#f3f4f6", "#374151"))
    st.markdown(f"""
    <div class="workspace-topbar" style="display:flex;align-items:center;justify-content:space-between;
                padding:14px 28px;border-bottom:1px solid #e2e8f0;background:#ffffff;position:sticky;top:0;z-index:50;">
        <div style="display:flex;align-items:center;gap:8px;min-width:0;overflow:hidden;">
            <span style="font-size:15px;font-weight:600;color:#1f2328;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{short_name}</span>
            {svg(ICO_CHEVRON_D, 13, "#9ca3af")}
        </div>
        <div style="display:flex;align-items:center;flex-shrink:0;">
            <span style="background:{_lbg};color:{_lfg};font-size:12px;font-weight:600;
                         padding:4px 12px;border-radius:20px;letter-spacing:0.3px;white-space:nowrap;">
                Level: {_ws_level}
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="ws-columns-wrap">', unsafe_allow_html=True)
    left_col, right_col = st.columns(2, gap="small")

    # ── LEFT: PDF Viewer ──
    with left_col:
        st.markdown(f"""
        <div style="display:flex;align-items:center;justify-content:space-between;
                    padding:11px 20px;background:#f8fafc;border-bottom:1px solid #e2e8f0;border-right:1px solid #e2e8f0;">
            <span style="font-size:13px;font-weight:600;color:#374151;">{short_doc}</span>
            {svg(ICO_ARROWS_L, 13, "#94a3b8")}
        </div>
        """, unsafe_allow_html=True)

        page_text = next((p["text"] for p in pages if p["page"] == current_pg), "")
        formatted = (
            page_text.replace("\n\n", "</p><p style='margin:0 0 12px;'>").replace("\n", "<br>")
            if page_text else "<em style='color:#9ca3af;'>No text found on this page.</em>"
        )

        # zoom affects font-size of PDF text (50%→10px, 100%→14px, 200%→28px)
        pdf_font_size = round(14 * zoom / 100, 1)
        st.markdown(f"""
        <div class="pdf-page-content" style="background:#ffffff;border-right:1px solid #e2e8f0;
                    padding:24px 32px 16px;height:calc(100vh - 220px);min-height:360px;
                    overflow-y:auto;line-height:1.9;font-size:{pdf_font_size}px;color:#1f2328;">
            <p style="margin:0 0 12px;">{formatted}</p>
        </div>
        """, unsafe_allow_html=True)

    # ── RIGHT: Chat ──
    with right_col:
        # Sub-header
        st.markdown(f"""
        <div style="display:flex;align-items:center;justify-content:space-between;
                    padding:11px 20px;background:#f8fafc;border-bottom:1px solid #e2e8f0;">
            <span style="font-size:13px;font-weight:600;color:#374151;">{short_doc}</span>
        </div>
        """, unsafe_allow_html=True)

        # Chat messages
        chat_history = st.session_state.get("chat_history", [])
        is_pending   = st.session_state.get("chat_pending", False)

        # 3-dot bounce keyframes (injected once per render via the HTML block)
        dot_css = """
        <style>
        @keyframes cs-bounce {
          0%, 80%, 100% { transform: translateY(0); opacity: 0.4; }
          40%            { transform: translateY(-6px); opacity: 1; }
        }
        .cs-dot {
          width: 8px; height: 8px; border-radius: 50%;
          background: #94a3b8; display: inline-block;
          animation: cs-bounce 1.2s infinite ease-in-out;
        }
        .cs-dot:nth-child(2) { animation-delay: 0.2s; }
        .cs-dot:nth-child(3) { animation-delay: 0.4s; }
        </style>
        """

        ai_avatar = (
            f'<img src="{LOGO_DATA_URI}" '
            f'style="width:34px;height:34px;border-radius:50%;flex-shrink:0;'
            f'object-fit:cover;background:#ffffff;">'
        )
        user_avatar = (
            f'<div style="width:34px;height:34px;border-radius:50%;flex-shrink:0;'
            f'background:#cbd5e1;display:flex;align-items:center;justify-content:center;">'
            f'{svg("M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z", 16, "#475569")}'
            f'</div>'
        )

        msgs_html = dot_css + '<div class="chat-msgs-wrap" id="cs-chat-msgs" style="padding:16px 20px;height:calc(100vh - 240px);min-height:300px;max-height:70vh;overflow-y:auto;background:#ffffff;">'

        for msg in chat_history:
            content = msg["content"].replace("\n", "<br>")
            ts = msg.get("time", "")
            if msg["role"] == "ai":
                msgs_html += f"""
                <div style="display:flex;gap:10px;margin-bottom:20px;align-items:flex-start;">
                    {ai_avatar}
                    <div style="max-width:82%;">
                        <div style="background:#f1f5f9;border-radius:4px 14px 14px 14px;
                                    padding:13px 16px;font-size:14px;color:#1f2328;line-height:1.65;">
                            {content}
                        </div>
                        <div style="display:flex;align-items:center;gap:10px;margin-top:6px;">
                            <span style="font-size:11px;color:#9ca3af;">{ts}</span>
                            {svg(ICO_THUMB_UP,  14, "#9ca3af", extra="cursor:pointer;")}
                            {svg(ICO_THUMB_DN,  14, "#9ca3af", extra="cursor:pointer;")}
                            {svg(ICO_COPY,      13, "#9ca3af", extra="cursor:pointer;")}
                        </div>
                    </div>
                </div>"""
            else:
                msgs_html += f"""
                <div style="display:flex;gap:10px;margin-bottom:20px;align-items:flex-start;flex-direction:row-reverse;">
                    {user_avatar}
                    <div style="max-width:78%;">
                        <div style="background:#2563eb;border-radius:14px 4px 14px 14px;
                                    padding:13px 16px;font-size:14px;color:#ffffff;line-height:1.65;">
                            {content}
                        </div>
                        <div style="text-align:right;margin-top:5px;">
                            <span style="font-size:11px;color:#9ca3af;">{ts}</span>
                        </div>
                    </div>
                </div>"""

        # 3-dot loading bubble while AI is generating
        if is_pending:
            msgs_html += f"""
            <div style="display:flex;gap:10px;margin-bottom:20px;align-items:flex-start;">
                {ai_avatar}
                <div style="background:#f1f5f9;border-radius:4px 14px 14px 14px;
                            padding:13px 18px;display:flex;align-items:center;gap:5px;">
                    <span class="cs-dot"></span>
                    <span class="cs-dot"></span>
                    <span class="cs-dot"></span>
                </div>
            </div>"""

        msgs_html += '</div>'

        st.markdown(msgs_html, unsafe_allow_html=True)

        # Auto-scroll: embed message count so Streamlit re-renders the iframe
        # on every rerun (changed content = new iframe = script re-executes).
        _scroll_v = len(chat_history)
        st.iframe(f"""
        <script>
        /* v={_scroll_v} */
        (function() {{
          function scrollChat() {{
            var el = window.parent.document.getElementById('cs-chat-msgs');
            if (el) {{
              el.scrollTop = el.scrollHeight;
            }} else {{
              setTimeout(scrollChat, 50);
            }}
          }}
          scrollChat();
        }})();
        </script>
        """, height=1)

        # ── Dots are now in the render buffer — call the model and rerun ──
        if is_pending:
            st.session_state["chat_pending"] = False
            _page_text = pdf_processor.get_page_text(
                st.session_state.get("pdf_pages", []),
                st.session_state.get("pdf_page", 1),
            )
            _now = datetime.datetime.now().strftime("%I:%M %p")
            _reply, _u = granite.chat(
                messages=st.session_state["chat_history"],
                pdf_context=_page_text,
                level=st.session_state.get("level", "Beginner"),
            )
            # ── Accumulate token usage ──
            st.session_state["tokens_prompt"]     += _u.get("prompt_tokens",     0)
            st.session_state["tokens_completion"]  += _u.get("completion_tokens", 0)
            st.session_state["tokens_total"]       += _u.get("total_tokens",      0)
            st.session_state["tokens_calls"]       += 1
            st.session_state["chat_history"].append({"role": "ai", "content": _reply, "time": _now})
            st.rerun()

        # Input bar — form so Enter key submits as well as the Send button
        st.markdown('<div class="chat-input-form" style="border-top:1px solid #e2e8f0;padding:8px 14px;background:#ffffff;">', unsafe_allow_html=True)
        with st.form(key="chat_form", clear_on_submit=True, border=False):
            inp_col, snd_col = st.columns([5, 1], vertical_alignment="center")
            with inp_col:
                user_msg = st.text_input("msg", placeholder="Send a message", label_visibility="hidden", key="chat_input")
            with snd_col:
                submitted = st.form_submit_button("Send", use_container_width=True)
            if submitted and user_msg.strip():
                now = datetime.datetime.now().strftime("%I:%M %p")
                # 1. Append user message immediately
                st.session_state["chat_history"].append({"role": "user", "content": user_msg, "time": now})
                # 2. Mark pending so next render shows 3-dot loader, then calls model
                st.session_state["chat_pending"] = True
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    # close ws-columns-wrap
    st.markdown('</div>', unsafe_allow_html=True)

    # ── Toolbar: top-level (not nested) so buttons work; left half mirrors PDF panel ──
    # Confirm-remove banner (shown above toolbar when pending)
    if st.session_state.get("confirm_remove"):
        st.markdown(
            '<div style="background:#fef2f2;border:1px solid #fecaca;padding:10px 20px;'
            'display:flex;align-items:center;gap:12px;">',
            unsafe_allow_html=True,
        )
        cr_txt, cr_yes, cr_no, cr_sp = st.columns([5, 1, 1, 4])
        with cr_txt:
            st.markdown(
                '<p style="margin:0;font-size:13px;color:#991b1b;font-weight:500;">'
                '⚠️ Remove this document? Chat history and content will be cleared.</p>',
                unsafe_allow_html=True,
            )
        with cr_yes:
            st.markdown('<div class="remove-btn">', unsafe_allow_html=True)
            if st.button("Yes, remove", key="confirm_yes"):
                st.session_state.update({
                    "uploaded_file": None, "show_workspace": False,
                    "pdf_pages": [], "chat_history": [], "doc_name": "",
                    "pdf_page": 1, "zoom_level": 100, "confirm_remove": False,
                })
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        with cr_no:
            st.markdown('<div class="action-btn">', unsafe_allow_html=True)
            if st.button("Cancel", key="confirm_no"):
                st.session_state["confirm_remove"] = False
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Main toolbar row — left half = PDF controls, right half = remove button
    st.markdown(
        '<div class="pdf-toolbar-row" style="border-top:1px solid #e2e8f0;border-bottom:1px solid #e2e8f0;'
        'background:#f8fafc;padding:4px 0;">',
        unsafe_allow_html=True,
    )
    # Columns: zoom−, zoom%, zoom+, prev, page x/y, next  |  spacer  |  remove
    # First 6 cols = ~50% width (mirrors left panel), spacer fills middle, remove at right
    tb1, tb2, tb3, tb4, tb5, tb6, _sp, tb_rm = st.columns([1, 1.6, 1, 1, 2, 1, 4, 2])
    with tb1:
        st.markdown('<div class="page-nav">', unsafe_allow_html=True)
        if st.button("−", key="zoom_out"):
            st.session_state["zoom_level"] = max(50, zoom - 25)
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with tb2:
        st.markdown(
            f'<p style="text-align:center;font-size:12px;color:#374151;'
            f'font-weight:600;padding-top:6px;margin:0;">{zoom}%</p>',
            unsafe_allow_html=True,
        )
    with tb3:
        st.markdown('<div class="page-nav">', unsafe_allow_html=True)
        if st.button("+", key="zoom_in"):
            st.session_state["zoom_level"] = min(200, zoom + 25)
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with tb4:
        st.markdown('<div class="page-nav">', unsafe_allow_html=True)
        if st.button("<", key="prev_pg"):
            if current_pg > 1:
                st.session_state["pdf_page"] -= 1
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with tb5:
        st.markdown(
            f'<p style="text-align:center;font-size:12px;color:#374151;'
            f'font-weight:600;padding-top:6px;margin:0;">{current_pg} / {total_pages}</p>',
            unsafe_allow_html=True,
        )
    with tb6:
        st.markdown('<div class="page-nav">', unsafe_allow_html=True)
        if st.button(">", key="next_pg"):
            if current_pg < total_pages:
                st.session_state["pdf_page"] += 1
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with tb_rm:
        st.markdown('<div class="remove-btn">', unsafe_allow_html=True)
        if st.button("✕ Remove", key="remove_doc"):
            st.session_state["confirm_remove"] = True
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    inject_css()
    render_sidebar()

    if not granite.is_configured():
        st.markdown("""
        <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:10px;
                    padding:12px 20px;margin:12px 16px 0;font-size:13px;color:#92400e;">
            <strong>IBM watsonx credentials not found.</strong>
            Add WATSONX_API_KEY, WATSONX_PROJECT_ID and WATSONX_URL to your .env file, then restart the app.
        </div>
        """, unsafe_allow_html=True)

    if st.session_state.get("show_workspace") and st.session_state.get("uploaded_file"):
        render_workspace()
    else:
        render_landing()


if __name__ == "__main__":
    main()
