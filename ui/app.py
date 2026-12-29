
import os
import uuid
import base64
from datetime import datetime

import httpx
import streamlit as st

from ui.answer_formatting import (
    customer_facing_answer as format_customer_answer
)


# ==================================================
# CONFIGURATION
# ==================================================

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

REQUEST_TIMEOUT = 120.0
MAX_FILE_SIZE = 10 * 1024 * 1024

st.set_page_config(
    page_title="PolicyRAG | Support Assistant",
    page_icon="P",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# THEME AND INTERFACE
# ==================================================

st.markdown(
    """
    <style>
    :root {
        --espresso: #2B2118;
        --espresso-soft: #3A2D22;
        --espresso-muted: #78695B;

        --oat: #F7F3E8;
        --oat-soft: #EFE8DA;
        --cream: #FCF9F2;

        --white: #FFFFFF;
        --border: rgba(43, 33, 24, 0.14);

        --success: #527A55;
        --danger: #A94442;
    }

    /* =========================================
       GLOBAL APPLICATION
    ========================================= */

    html, body, .stApp,
    [data-testid="stAppViewContainer"] {
        background: var(--oat) !important;
        color: var(--espresso) !important;
    }

    .stApp {
        font-family: Inter, "Segoe UI", sans-serif;
    }

    [data-testid="stHeader"] {
        background: var(--oat) !important;
    }

    /* Hide menu and deployment controls.
       Keep the toolbar and sidebar controls available. */

    [data-testid="stMainMenu"],
    [data-testid="stDeployButton"],
    .stDeployButton {
        display: none !important;
        visibility: hidden !important;
        pointer-events: none !important;
    }

    /* =========================================
       SIDEBAR
    ========================================= */

    section[data-testid="stSidebar"] {
        background: var(--espresso) !important;
        border-right: none !important;
    }

    section[data-testid="stSidebar"] > div {
        background: var(--espresso) !important;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        background: var(--espresso) !important;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        padding-top: 0rem !important;
    }

    section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        gap: 0.65rem;
    }

    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: var(--oat) !important;
    }

    .sidebar-brand {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 0px 4px 22px 4px;
        margin-top: -20px;
    }

    .sidebar-brand-icon {
        width: 39px;
        height: 39px;
        flex-shrink: 0;
        border-radius: 50%;
        background: var(--oat);
        color: var(--espresso);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 19px;
        font-weight: 800;
    }

    .sidebar-brand-name {
        color: var(--oat);
        font-size: 19px;
        font-weight: 750;
        letter-spacing: -0.5px;
    }

    .sidebar-brand-caption {
        color: #C7B9A8;
        font-size: 11px;
        margin-top: 2px;
    }

    .sidebar-status {
        display: flex;
        align-items: center;
        gap: 8px;
        color: #E8DCCB;
        font-size: 13px;
        font-weight: 500;
        margin: -6px 4px 22px 4px;
    }

    .sidebar-status .online-dot,
    .sidebar-status .offline-dot {
        height: 7px;
        width: 7px;
        border-radius: 50%;
        flex-shrink: 0;
    }

    .sidebar-status .online-dot {
        background: #22C55E;
    }

    .sidebar-status .offline-dot {
        background: #E05A55;
    }

    .sidebar-section-label {
        color: #B7A898 !important;
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 1.1px;
        text-transform: uppercase;
        padding: 14px 8px 5px 8px;
    }

    /* Sidebar buttons */

    section[data-testid="stSidebar"] div.st-key-sidebar_new_chat button p {
    transform: translateX(-8px);
    }

    section[data-testid="stSidebar"] div[data-testid="stButton"] > button {
        width: 100%;
        min-height: 42px;
        justify-content: flex-start;
        text-align: left;
        padding: 8px 13px !important;
        border-radius: 8px !important;
        border: 1px solid transparent !important;
        background: transparent !important;
        color: var(--oat) !important;
        font-size: 13px !important;
        font-weight: 500 !important;
        box-shadow: none !important;
    }

    section[data-testid="stSidebar"] div[data-testid="stButton"] > button:hover {
        background: rgba(255,255,255,0.08) !important;
        border-color: transparent !important;
        color: #FFFFFF !important;
    }

    section[data-testid="stSidebar"] div[data-testid="stButton"] > button p {
        color: var(--oat) !important;
    }

    /* Sidebar navigation */

    section[data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 5px;
    }

    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        padding: 10px 13px !important;
        border-radius: 8px !important;
        background: transparent !important;
        border: 1px solid transparent !important;
        color: var(--oat) !important;
        min-height: 40px;
    }

    section[data-testid="stSidebar"] div[role="radiogroup"] label p {
        color: var(--oat) !important;
        font-size: 14px !important;
    }

    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
        background: rgba(232,220,203,0.13) !important;
        border-color: rgba(232,220,203,0.12) !important;
    }

    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
        color: #FFFFFF !important;
        font-weight: 650 !important;
    }

    section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child {
        display: none;
    }

    .sidebar-divider {
        height: 1px;
        background: rgba(255,255,255,0.13);
        margin: 17px 0;
    }

    .sidebar-history-title {
        color: #C7B9A8 !important;
        font-size: 11px;
        font-weight: 650;
        padding: 5px 8px;
        margin-top: 12px;
    }

    .sidebar-empty {
        color: #B7A898 !important;
        font-size: 12px;
        padding: 5px 8px;
    }

    /* =========================================
       SIDEBAR DELETE CONFIRMATION
    ========================================= */

    section[data-testid="stSidebar"] [data-testid="stAlert"] p {
        color: #2B2118 !important;
        font-weight: 600 !important;
    }

    section[data-testid="stSidebar"] [data-testid="stAlert"] svg {
        color: #2B2118 !important;
        fill: #2B2118 !important;
    }

    /* =========================================
       MAIN CONTENT
    ========================================= */

    .block-container {
        max-width: 1180px;
        padding-top: 1.5rem !important;
        padding-bottom: 0.5rem !important;
    }

    h1, h2, h3, h4, p, label {
        color: var(--espresso);
    }

    h1 {
        font-size: 25px !important;
        font-weight: 750 !important;
        letter-spacing: -0.8px;
    }

    h2, h3 {
        letter-spacing: -0.4px;
    }

    .main-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        min-height: 64px;
        border-bottom: 1px solid var(--border);
        margin-bottom: 25px;
        padding-bottom: 15px;
    }

    .main-header-left {
        display: flex;
        align-items: center;
        gap: 12px;
    }

    .main-avatar {
        height: 40px;
        width: 40px;
        border-radius: 50%;
        background: var(--espresso);
        color: var(--oat);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 17px;
        font-weight: 700;
        flex-shrink: 0;
    }

    .main-header-title {
        color: var(--espresso);
        font-size: 16px;
        font-weight: 750;
        line-height: 1.3;
    }

    .main-header-status {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 11px;
        color: var(--espresso-muted);
        margin-top: 3px;
    }

    .online-dot {
        display: inline-block;
        height: 7px;
        width: 7px;
        border-radius: 50%;
        background: #22C55E;
    }

    .offline-dot {
        display: inline-block;
        height: 7px;
        width: 7px;
        border-radius: 50%;
        background: var(--danger);
    }

    .app-subtitle {
        color: var(--espresso-muted) !important;
        font-size: 13px;
        margin-top: -10px;
        margin-bottom: 20px;
    }

    .muted-text {
        color: var(--espresso-muted) !important;
    }

    /* =========================================
       MAIN BUTTONS
    ========================================= */

    div[data-testid="stButton"] > button {
        border-radius: 10px !important;
        min-height: 40px !important;
        font-weight: 600 !important;
        border: 1px solid var(--border) !important;
        background: var(--cream) !important;
        color: var(--espresso) !important;
        transition: all 0.15s ease;
        box-shadow: none !important;
    }

    div[data-testid="stButton"] > button:hover {
        border-color: var(--espresso) !important;
        background: var(--oat-soft) !important;
        color: var(--espresso) !important;
    }

    div[data-testid="stBaseButton-primary"] {
        background: var(--espresso) !important;
        color: var(--oat) !important;
        border: 1px solid var(--espresso) !important;
    }

    div[data-testid="stBaseButton-primary"]:hover {
        background: var(--espresso-soft) !important;
        color: var(--oat) !important;
    }

    div[data-testid="stBaseButton-primary"] p {
        color: var(--oat) !important;
    }

    /* =========================================
       CHAT MESSAGES
    ========================================= */

    [data-testid="stChatMessage"] {
        border-radius: 14px !important;
        padding: 13px 17px !important;
        margin-bottom: 13px !important;
        max-width: 82%;
        border: 1px solid rgba(43,33,24,0.13) !important;
        background: var(--cream) !important;
    }

    [data-testid="stChatMessage"] p {
        color: var(--espresso) !important;
        font-size: 14px;
        line-height: 1.65;
    }

    [data-testid="stChatMessage"] [data-testid="stCaptionContainer"] p {
        color: var(--espresso-muted) !important;
        font-size: 10px !important;
    }

    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        background: var(--espresso) !important;
        border-color: var(--espresso) !important;
        margin-left: auto !important;
    }

    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) p {
        color: var(--oat) !important;
    }

    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) [data-testid="stCaptionContainer"] p {
        color: #C7B9A8 !important;
    }

    /* =========================================
       CHAT INPUT
    ========================================= */

    [data-testid="stChatInput"] {
        background: var(--cream) !important;
        border: 1px solid rgba(43,33,24,0.28) !important;
        border-radius: 24px !important;
        box-shadow: 0 4px 16px rgba(43,33,24,0.06) !important;
        padding: 5px 10px !important;
    }

    [data-testid="stChatInput"]:focus-within {
        border-color: var(--espresso) !important;
        box-shadow: 0 0 0 3px rgba(43,33,24,0.08) !important;
    }

    [data-testid="stChatInput"] textarea {
        color: var(--espresso) !important;
        background: transparent !important;
        border: none !important;
        font-size: 14px !important;
        box-shadow: none !important;
    }

    [data-testid="stChatInput"] button {
        background: var(--espresso) !important;
        color: var(--oat) !important;
        border-radius: 50% !important;
    }

    [data-testid="stChatInput"] button svg {
        fill: var(--oat) !important;
        color: var(--oat) !important;
    }

    input::placeholder,
    textarea::placeholder {
        color: var(--espresso-muted) !important;
        opacity: 0.85;
    }

    /* =========================================
       SUGGESTION CHIPS
    ========================================= */

    .suggestion-heading {
        color: var(--espresso-muted) !important;
        font-size: 12px;
        font-weight: 600;
        margin: 8px 0 10px;
    }

    .suggestion-dots {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 39px;
        height: 34px;
        border-radius: 30px;
        background: var(--oat-soft);
        border: 1px solid var(--border);
        color: var(--espresso);
        font-weight: 800;
        letter-spacing: 2px;
        font-size: 12px;
    }

    .suggestion-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
    }

    /* =========================================
       DOCUMENTS AND CARDS
    ========================================= */

    [data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--cream) !important;
        border-color: var(--border) !important;
        border-radius: 13px !important;
    }

    div[data-testid="stMetric"] {
        background: var(--cream) !important;
        border: 1px solid var(--border) !important;
        padding: 15px 17px !important;
        border-radius: 12px !important;
    }

    div[data-testid="stMetric"] label {
        color: var(--espresso-muted) !important;
    }

    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: var(--espresso) !important;
        font-weight: 750 !important;
    }

    [data-testid="stFileUploader"] {
        background: var(--oat) !important;
        border: 1px dashed #C9BBA8 !important;
        border-radius: 11px !important;
        padding: 10px !important;
    }

    [data-testid="stFileUploader"] section {
        background: transparent !important;
    }

    [data-testid="stExpander"] {
        background: var(--cream) !important;
        border: 1px solid var(--border) !important;
        border-radius: 11px !important;
    }

    [data-testid="stAlert"] {
        border-radius: 10px !important;
    }

    hr {
        border-color: var(--border) !important;
    }

    /* =========================================
       RESPONSIVE
    ========================================= */

    @media (max-width: 768px) {
        .block-container {
            padding: 1rem 1rem 4rem !important;
        }

        [data-testid="stChatMessage"] {
            max-width: 95%;
        }

        .main-header-title {
            font-size: 14px;
        }
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ==================================================
# API COMMUNICATION
# ==================================================

def api_request(method, endpoint, **kwargs):
    url = f"{API_BASE_URL}{endpoint}"

    try:
        response = httpx.request(
            method,
            url,
            timeout=REQUEST_TIMEOUT,
            **kwargs
        )

        response.raise_for_status()

        if response.content:
            return response.json()

        return {}

    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get(
                "detail",
                exc.response.text
            )
        except ValueError:
            detail = exc.response.text

        raise RuntimeError(
            f"API error ({exc.response.status_code}): {detail}"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Cannot connect to the backend. "
            "Make sure FastAPI is running."
        ) from exc


# ==================================================
# SESSION MANAGEMENT
# ==================================================

def current_time():
    return datetime.now().strftime("%b %d, %I:%M %p")


def create_conversation():
    conversation = {
        "id": uuid.uuid4().hex,
        "title": "Untitled chat",
        "created_at": current_time(),
        "messages": []
    }

    st.session_state.conversations.insert(
        0,
        conversation
    )

    st.session_state.active_conversation_id = (
        conversation["id"]
    )


def start_new_chat():
    create_conversation()

    st.session_state.navigation = "Chat"
    st.session_state.pending_question = None
    st.session_state.conversation_to_delete = None
    st.session_state.clear_conversation_confirm = False


def initialize_session():
    defaults = {
        "navigation": "Chat",
        "upload_result": None,
        "pending_question": None,
        "document_to_delete": None,
        "conversation_to_delete": None,
        "document_action_message": None,
        "clear_conversation_confirm": False
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    if "conversations" not in st.session_state:
        old_messages = st.session_state.get("messages", [])

        st.session_state.conversations = []
        create_conversation()

        if old_messages:
            conversation = st.session_state.conversations[0]
            conversation["messages"] = old_messages

            first_question = next(
                (
                    message["content"]
                    for message in old_messages
                    if message["role"] == "user"
                ),
                None
            )

            if first_question:
                conversation["title"] = first_question[:40]

    if "active_conversation_id" not in st.session_state:
        create_conversation()


def get_active_conversation():
    for conversation in st.session_state.conversations:
        if (
            conversation["id"]
            == st.session_state.active_conversation_id
        ):
            return conversation

    create_conversation()
    return st.session_state.conversations[0]


def select_conversation(conversation_id):
    st.session_state.active_conversation_id = conversation_id
    st.session_state.navigation = "Chat"
    st.session_state.pending_question = None
    st.session_state.conversation_to_delete = None
    st.session_state.clear_conversation_confirm = False


def clear_active_conversation():
    conversation = get_active_conversation()

    conversation["messages"] = []
    conversation["title"] = "Untitled chat"
    conversation["created_at"] = current_time()

    st.session_state.clear_conversation_confirm = False
    st.session_state.pending_question = None


def delete_conversation(conversation_id):
    st.session_state.conversations = [
        conversation
        for conversation in st.session_state.conversations
        if conversation["id"] != conversation_id
    ]

    if (
        st.session_state.active_conversation_id
        == conversation_id
    ):
        if st.session_state.conversations:
            st.session_state.active_conversation_id = (
                st.session_state.conversations[0]["id"]
            )
        else:
            create_conversation()

    st.session_state.conversation_to_delete = None
    st.session_state.pending_question = None


# ==================================================
# SIDEBAR
# ==================================================

def render_sidebar():
    with st.sidebar:

        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-brand-icon">P</div>
                <div>
                    <div class="sidebar-brand-name">PolicyRAG</div>
                    <div class="sidebar-brand-caption">
                        Company Support Assistant
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        try:
            api_request("GET", "/health")
            status_html = (
                '<span class="online-dot"></span> Backend: Active'
            )
        except RuntimeError:
            status_html = (
                '<span class="offline-dot"></span> Backend: Inactive'
            )

        st.markdown(
            f'<div class="sidebar-status">{status_html}</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="sidebar-section-label">Workspace</div>',
            unsafe_allow_html=True
        )

        page = st.radio(
            "Navigation",
            ["Chat", "Documents"],
            key="navigation",
            label_visibility="collapsed"
        )

        st.markdown(
            '<div class="sidebar-divider"></div>',
            unsafe_allow_html=True
        )

        # New Chat button above conversation history
        st.button(
            "+ New Chat",
            key="sidebar_new_chat",
            use_container_width=True,
            on_click=start_new_chat
        )

        # Extra spacing before conversation history
        st.markdown(
            '<div style="height: 12px;"></div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="sidebar-history-title">'
            'CONVERSATION HISTORY'
            '</div>',
            unsafe_allow_html=True
        )

        conversations = st.session_state.conversations

        if not conversations:
            st.markdown(
                '<div class="sidebar-empty">No conversations yet.</div>',
                unsafe_allow_html=True
            )

        for conversation in conversations:
            conversation_id = conversation["id"]

            is_active = (
                conversation_id
                == st.session_state.active_conversation_id
            )

            title = conversation["title"]

            conversation_col, delete_col = st.columns(
                [5, 0.8],
                vertical_alignment="center"
            )

            with conversation_col:
                st.button(
                    ("●  " if is_active else "   ") + title,
                    key=f"sidebar_conversation_{conversation_id}",
                    use_container_width=True,
                    on_click=select_conversation,
                    args=(conversation_id,)
                )

            with delete_col:
                if st.button(
                    "",
                    icon=":material/delete:",
                    key=f"sidebar_delete_conversation_{conversation_id}",
                    help="Delete conversation",
                    use_container_width=True
                ):
                    st.session_state.conversation_to_delete = (
                        conversation_id
                    )
                    st.session_state.clear_conversation_confirm = False
                    st.rerun()

            if (
                st.session_state.conversation_to_delete
                == conversation_id
            ):
                st.warning("Delete this conversation?")

                confirm_col, cancel_col = st.columns(2)

                with confirm_col:
                    if st.button(
                        "Delete",
                        key=f"confirm_delete_{conversation_id}",
                        type="primary",
                        use_container_width=True
                    ):
                        delete_conversation(conversation_id)
                        st.rerun()

                with cancel_col:
                    if st.button(
                        "Cancel",
                        key=f"cancel_delete_{conversation_id}",
                        use_container_width=True
                    ):
                        st.session_state.conversation_to_delete = None
                        st.rerun()

        st.markdown(
            '<div class="sidebar-divider"></div>',
            unsafe_allow_html=True
        )

        active = get_active_conversation()

        if active["messages"]:
            if st.button(
                "Clear current conversation",
                key="sidebar_clear_chat",
                use_container_width=True
            ):
                st.session_state.clear_conversation_confirm = True
                st.session_state.conversation_to_delete = None
                st.rerun()

        if st.session_state.clear_conversation_confirm:
            st.warning("Clear this conversation?")

            confirm_col, cancel_col = st.columns(2)

            with confirm_col:
                if st.button(
                    "Clear",
                    key="sidebar_confirm_clear",
                    type="primary"
                ):
                    clear_active_conversation()
                    st.rerun()

            with cancel_col:
                if st.button(
                    "Cancel",
                    key="sidebar_cancel_clear"
                ):
                    st.session_state.clear_conversation_confirm = False
                    st.rerun()

    return page


# ==================================================
# ANSWER FORMATTING
# ==================================================

def customer_facing_answer(answer, sources=None):
    return format_customer_answer(answer, sources)


# ==================================================
# COPY ANSWER
# ==================================================

def render_copy_button(answer, key):
    encoded_answer = base64.b64encode(
        answer.encode("utf-8")
    ).decode("ascii")

    component_html = """
    <html>
        <body style="
            margin: 0;
            padding: 2px 0;
            font-family: sans-serif;
            text-align: right;
        ">
            <button id="copy-button" style="
                background: #F7F3E8;
                border: 1px solid #E5DCCE;
                border-radius: 7px;
                padding: 5px 12px;
                color: #2B2118;
                cursor: pointer;
                font-size: 12px;
            ">
                Copy answer
            </button>

            <script>
                const encoded = "__ANSWER_BASE64__";

                const bytes = Uint8Array.from(
                    atob(encoded),
                    character => character.charCodeAt(0)
                );

                const answer = new TextDecoder().decode(bytes);

                const button = document.getElementById(
                    "copy-button"
                );

                button.addEventListener("click", async () => {
                    try {
                        await navigator.clipboard.writeText(answer);
                        button.textContent = "Copied";
                    } catch (error) {
                        button.textContent = "Copy unavailable";
                    }
                });
            </script>
        </body>
    </html>
    """

    component_html = component_html.replace(
        "__ANSWER_BASE64__",
        encoded_answer
    )

    st.iframe(
        component_html,
        width="stretch",
        height=38
    )


# ==================================================
# SUGGESTED QUESTIONS
# ==================================================

def render_suggested_questions():
    st.markdown(
        '<div class="suggestion-heading">'
        'Suggested questions'
        '</div>',
        unsafe_allow_html=True
    )

    suggestions = [
        "What is the refund policy?",
        "What are the support hours?",
        "Can you summarize the policies?"
    ]

    columns = st.columns([0.45, 1.6, 1.6, 1.8])

    with columns[0]:
        st.markdown(
            '<div class="suggestion-dots">•••</div>',
            unsafe_allow_html=True
        )

    conversation_id = (
        st.session_state.active_conversation_id
    )

    for index, suggestion in enumerate(suggestions):
        with columns[index + 1]:
            if st.button(
                suggestion,
                key=f"suggestion_{conversation_id}_{index}",
                use_container_width=True
            ):
                st.session_state.pending_question = suggestion
                st.rerun()


# ==================================================
# CHAT MESSAGE DISPLAY
# ==================================================

def render_message(message, index):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if message.get("timestamp"):
            st.caption(message["timestamp"])

        if message["role"] == "assistant":
            render_copy_button(
                message["content"],
                key=f"copy_{index}"
            )


# ==================================================
# CHAT INTERFACE
# ==================================================

def render_chat():
    conversation = get_active_conversation()
    messages = conversation["messages"]

    st.title("How can we help?")

    st.markdown(
        '<p class="app-subtitle">'
        'Ask questions about company policies in English or Roman Urdu.'
        '</p>',
        unsafe_allow_html=True
    )

    if not messages and not st.session_state.pending_question:
        st.markdown(
            """
            <div style="
                padding: 38px 15px 22px;
                text-align: center;
            ">
                <div style="
                    width: 58px;
                    height: 58px;
                    border-radius: 50%;
                    margin: 0 auto 15px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    background: #2B2118;
                    color: #F7F3E8;
                    font-size: 25px;
                    font-weight: 700;
                ">P</div>
                <div style="
                    font-size: 19px;
                    font-weight: 700;
                    color: #2B2118;
                ">Welcome to PolicyRAG</div>
                <div style="
                    font-size: 13px;
                    color: #78695B;
                    margin-top: 7px;
                ">
                    Your company policy and support assistant.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        render_suggested_questions()

    for index, message in enumerate(messages):
        render_message(message, index)

    typed_question = st.chat_input(
        "Type your message...",
        key=f"chat_input_{conversation['id']}"
    )

    question = (
        st.session_state.pending_question
        or typed_question
    )

    if question:
        st.session_state.pending_question = None

        user_timestamp = current_time()

        messages.append({
            "role": "user",
            "content": question,
            "timestamp": user_timestamp
        })

        if conversation["title"] == "Untitled chat":
            conversation["title"] = (
                question[:37] + "..."
                if len(question) > 40
                else question
            )

        with st.chat_message("user"):
            st.markdown(question)
            st.caption(user_timestamp)

        with st.chat_message("assistant"):
            with st.spinner("Preparing your answer..."):
                try:
                    result = api_request(
                        "POST",
                        "/chat",
                        json={
                            "question": question,
                            "top_k": 10
                        }
                    )

                    raw_answer = result.get(
                        "answer",
                        "No answer was returned."
                    )

                    display_answer = customer_facing_answer(
                        raw_answer,
                        result.get("sources", [])
                    )

                    assistant_timestamp = current_time()

                    st.markdown(display_answer)
                    st.caption(assistant_timestamp)

                    messages.append({
                        "role": "assistant",
                        "content": display_answer,
                        "timestamp": assistant_timestamp
                    })

                    render_copy_button(
                        display_answer,
                        key=f"copy_new_{uuid.uuid4().hex}"
                    )

                except RuntimeError as exc:
                    error_message = str(exc)

                    st.error(error_message)

                    messages.append({
                        "role": "assistant",
                        "content": f"Request failed: {error_message}",
                        "timestamp": current_time()
                    })


# ==================================================
# DOCUMENT UPLOAD FEEDBACK
# ==================================================

def render_upload_result():
    result = st.session_state.upload_result

    if result is None:
        return

    status = result.get("status")
    filename = result.get("filename", "Document")

    if status == "unchanged":
        st.info(
            f"{filename} is already up to date. "
            "No new version or duplicate chunks were created."
        )

    elif status == "success":
        st.success(
            f"{filename} was uploaded and processed successfully."
        )

    elif status == "success_cleanup_pending":
        st.warning(
            f"{filename} was processed successfully, "
            "but some old data still needs cleanup."
        )

    else:
        st.warning(
            f"Document processing returned status: {status}"
        )

    if result.get("version") is not None:
        st.caption(
            f"Document version: {result['version']}"
        )

    if result.get("chunks_created") is not None:
        st.caption(
            f"Text chunks created: {result['chunks_created']}"
        )

    st.session_state.upload_result = None


# ==================================================
# DOCUMENT MANAGEMENT
# ==================================================

def render_documents():
    st.title("Company Documents")

    st.markdown(
        '<p class="app-subtitle">'
        'Upload and manage company policies and support documents.'
        '</p>',
        unsafe_allow_html=True
    )

    st.divider()

    render_upload_result()

    action_message = st.session_state.document_action_message

    if action_message:
        message_type, message_text = action_message

        if message_type == "success":
            st.success(message_text)
        else:
            st.warning(message_text)

        st.session_state.document_action_message = None

    st.subheader("Upload a document")

    with st.container(border=True):
        st.markdown("**Select a PDF file**")

        st.caption(
            "Upload company policies, FAQs or support documents. "
            "Maximum file size: 10 MB."
        )

        uploaded_file = st.file_uploader(
            "Choose a PDF",
            type=["pdf"],
            help="Only PDF files are accepted.",
            label_visibility="collapsed"
        )

        if uploaded_file is not None:
            file_size = uploaded_file.size

            st.caption(
                f"Selected: {uploaded_file.name} · "
                f"{file_size / (1024 * 1024):.2f} MB"
            )

            if file_size > MAX_FILE_SIZE:
                st.error(
                    "This PDF exceeds the 10 MB upload limit."
                )

            elif st.button(
                "Upload and process document",
                type="primary",
                use_container_width=True
            ):
                with st.spinner(
                    "Uploading and processing document..."
                ):
                    try:
                        file_bytes = uploaded_file.getvalue()

                        result = api_request(
                            "POST",
                            "/documents/upload",
                            files={
                                "file": (
                                    uploaded_file.name,
                                    file_bytes,
                                    "application/pdf"
                                )
                            }
                        )

                        result["filename"] = uploaded_file.name

                        st.session_state.upload_result = result

                        st.rerun()

                    except RuntimeError as exc:
                        error_message = str(exc)

                        if (
                            "API error (409)" in error_message
                            and "duplicate" in error_message.lower()
                        ):
                            st.warning(
                                "This document has already been "
                                "uploaded with identical contents."
                            )
                        else:
                            st.error(
                                f"Upload failed: {error_message}"
                            )

    st.divider()

    header_col, refresh_col = st.columns([4, 1])

    with header_col:
        st.subheader("Uploaded Documents")

    with refresh_col:
        if st.button(
            "Refresh",
            use_container_width=True
        ):
            st.rerun()

    try:
        result = api_request("GET", "/documents")
        documents = result.get("documents", [])

        total_documents = len(documents)

        active_documents = sum(
            1
            for document in documents
            if document.get("status") == "active"
        )

        metric_col1, metric_col2 = st.columns(2)

        with metric_col1:
            st.metric(
                "Registered documents",
                total_documents
            )

        with metric_col2:
            st.metric(
                "Active documents",
                active_documents
            )

        if not documents:
            st.info(
                "No documents have been uploaded yet. "
                "Upload a PDF to get started."
            )
            return

        for document in documents:
            document_id = document["document_id"]
            filename = document["filename"]
            version = document["version"]
            status = document["status"]

            with st.container(border=True):
                details_col, action_col = st.columns([5, 1])

                with details_col:
                    st.markdown(f"**{filename}**")

                    st.caption(
                        f"Version {version} · "
                        f"Status: {status.replace('_', ' ').title()}"
                    )

                    updated_at = document.get("updated_at")

                    if updated_at:
                        st.caption(
                            f"Last updated: {updated_at}"
                        )

                with action_col:
                    if st.button(
                        "Delete",
                        key=f"delete_{document_id}",
                        use_container_width=True
                    ):
                        st.session_state.document_to_delete = (
                            document_id
                        )
                        st.rerun()

                if (
                    st.session_state.document_to_delete
                    == document_id
                ):
                    st.warning(
                        f"Are you sure you want to delete {filename}?"
                    )

                    confirm_col, cancel_col = st.columns(2)

                    with confirm_col:
                        if st.button(
                            "Confirm delete",
                            key=f"confirm_{document_id}",
                            type="primary"
                        ):
                            try:
                                delete_result = api_request(
                                    "DELETE",
                                    f"/documents/{document_id}"
                                )

                                st.session_state.document_to_delete = None

                                if (
                                    delete_result.get("status")
                                    == "deleted"
                                ):
                                    st.session_state.document_action_message = (
                                        "success",
                                        f"{filename} was deleted successfully."
                                    )
                                else:
                                    st.session_state.document_action_message = (
                                        "warning",
                                        "Deletion is still pending. "
                                        "The document may require cleanup."
                                    )

                                st.rerun()

                            except RuntimeError as exc:
                                st.error(
                                    f"Deletion failed: {exc}"
                                )

                    with cancel_col:
                        if st.button(
                            "Cancel",
                            key=f"cancel_{document_id}"
                        ):
                            st.session_state.document_to_delete = None
                            st.rerun()

    except RuntimeError as exc:
        st.error(
            f"Could not load documents: {exc}"
        )


# ==================================================
# APPLICATION ENTRY POINT
# ==================================================

def main():
    initialize_session()

    page = render_sidebar()

    if page == "Chat":
        render_chat()

    elif page == "Documents":
        render_documents()


if __name__ == "__main__":
    main()
