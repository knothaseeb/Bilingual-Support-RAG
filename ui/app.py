
import os
import re
import uuid
import base64
from datetime import datetime

import httpx
import streamlit as st

from ui.answer_formatting import customer_facing_answer as format_customer_answer


API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

REQUEST_TIMEOUT = 120.0
MAX_FILE_SIZE = 10 * 1024 * 1024


st.set_page_config(
    page_title="PolicyRAG | Support Assistant",
    page_icon="P",
    layout="wide"
)


# --------------------------------------------------
# GLOBAL STYLING
# --------------------------------------------------

st.markdown(
    """
    <style>
        .block-container {
            max-width: 1100px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        [data-testid="stSidebar"] {
            border-right: 1px solid rgba(128, 128, 128, 0.2);
        }

        [data-testid="stSidebar"] .block-container {
            padding-top: 1.5rem;
        }

        [data-testid="stSidebar"] .stButton > button {
            border-radius: 8px;
            min-height: 2.5rem;
        }

        [data-testid="stSidebar"] [data-testid="stRadio"] {
            padding-top: 0.3rem;
            padding-bottom: 0.3rem;
        }

        .brand-name {
            font-size: 1.55rem;
            font-weight: 700;
            letter-spacing: -0.5px;
            margin-bottom: 0;
        }

        .brand-caption {
            color: #808995;
            font-size: 0.82rem;
            margin-top: 2px;
        }

        .app-subtitle {
            color: #808995;
            font-size: 0.95rem;
            margin-top: -10px;
        }

        .sidebar-section {
            font-size: 0.78rem;
            font-weight: 600;
            color: #808995;
            text-transform: uppercase;
            letter-spacing: 0.7px;
        }

        .conversation-caption {
            color: #808995;
            font-size: 0.8rem;
        }

        .backend-indicator {
            color: #808995;
            font-size: 0.82rem;
        }
    </style>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# CUSTOMER-FACING ANSWER FORMATTING
# --------------------------------------------------

def customer_facing_answer(answer, sources=None):
    return format_customer_answer(answer, sources)


# --------------------------------------------------
# COPY ANSWER
# --------------------------------------------------

def render_copy_button(answer, key):
    encoded_answer = base64.b64encode(
        answer.encode("utf-8")
    ).decode("ascii")

    # Use a regular string, not an f-string.
    # This prevents Python from interpreting JavaScript braces.
    component_html = """
    <html>
        <body style="
            margin: 0;
            padding: 2px 0;
            font-family: sans-serif;
            text-align: right;
        ">
            <button id="copy-button" style="
                background: transparent;
                border: 1px solid #9CA3AF;
                border-radius: 7px;
                padding: 5px 12px;
                color: #808995;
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


# --------------------------------------------------
# API COMMUNICATION
# --------------------------------------------------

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


# --------------------------------------------------
# SESSION MANAGEMENT
# --------------------------------------------------

def current_time():
    return datetime.now().strftime("%b %d, %I:%M %p")


def create_conversation():
    conversation = {
        "id": uuid.uuid4().hex,
        "title": "New conversation",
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


def initialize_session():
    if "conversations" not in st.session_state:
        old_messages = st.session_state.get(
            "messages",
            []
        )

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

    defaults = {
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


def get_active_conversation():
    for conversation in st.session_state.conversations:
        if (
            conversation["id"]
            == st.session_state.active_conversation_id
        ):
            return conversation

    create_conversation()

    return st.session_state.conversations[0]


def start_new_chat():
    active = get_active_conversation()

    if active["messages"]:
        create_conversation()


def clear_active_conversation():
    conversation = get_active_conversation()

    conversation["messages"] = []
    conversation["title"] = "New conversation"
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


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

def render_sidebar():
    with st.sidebar:

        st.markdown(
            """
            <div>
                <div class="brand-name">PolicyRAG</div>
                <div class="brand-caption">
                    Company Support Platform
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.divider()

        if st.button(
            "+  New chat",
            use_container_width=True,
            type="primary"
        ):
            start_new_chat()
            st.session_state.pending_question = None
            st.session_state.clear_conversation_confirm = False
            st.rerun()

        st.markdown(
            '<div class="sidebar-section">Workspace</div>',
            unsafe_allow_html=True
        )

        page = st.radio(
            "Navigation",
            ["Chat", "Documents"],
            label_visibility="collapsed"
        )

        if page == "Chat":
            st.divider()

            active = get_active_conversation()

            if active["messages"]:
                if st.button(
                    "Clear current chat",
                    use_container_width=True
                ):
                    st.session_state.clear_conversation_confirm = True
                    st.rerun()

            if st.session_state.clear_conversation_confirm:
                st.warning(
                    "Clear all messages in this conversation?"
                )

                confirm_col, cancel_col = st.columns(2)

                with confirm_col:
                    if st.button(
                        "Clear",
                        key="confirm_clear_chat",
                        type="primary"
                    ):
                        clear_active_conversation()
                        st.rerun()

                with cancel_col:
                    if st.button(
                        "Cancel",
                        key="cancel_clear_chat"
                    ):
                        st.session_state.clear_conversation_confirm = False
                        st.rerun()

            st.divider()

            st.markdown(
                '<div class="sidebar-section">'
                'Recent conversations</div>',
                unsafe_allow_html=True
            )

            st.caption(
                f"{len(st.session_state.conversations)} "
                "conversation(s)"
            )

            for conversation in st.session_state.conversations:
                conversation_id = conversation["id"]
                title = conversation["title"]

                is_active = (
                    conversation_id
                    == st.session_state.active_conversation_id
                )

                col1, col2 = st.columns([5, 1])

                with col1:
                    if st.button(
                        title,
                        key=f"conversation_{conversation_id}",
                        use_container_width=True,
                        type="primary" if is_active else "secondary"
                    ):
                        st.session_state.active_conversation_id = (
                            conversation_id
                        )

                        st.session_state.pending_question = None
                        st.session_state.conversation_to_delete = None
                        st.session_state.clear_conversation_confirm = False

                        st.rerun()

                with col2:
                    if st.button(
                        "X",
                        key=f"remove_conversation_{conversation_id}",
                        help="Delete this conversation"
                    ):
                        st.session_state.conversation_to_delete = (
                            conversation_id
                        )

                        st.rerun()

            pending_delete = (
                st.session_state.conversation_to_delete
            )

            if pending_delete:
                st.warning("Delete this conversation permanently?")

                confirm_col, cancel_col = st.columns(2)

                with confirm_col:
                    if st.button(
                        "Delete",
                        key="confirm_conversation_delete",
                        type="primary"
                    ):
                        delete_conversation(pending_delete)
                        st.rerun()

                with cancel_col:
                    if st.button(
                        "Cancel",
                        key="cancel_conversation_delete"
                    ):
                        st.session_state.conversation_to_delete = None
                        st.rerun()

        st.divider()

        try:
            api_request("GET", "/health")

            st.markdown(
                '<div class="backend-indicator">'
                'Backend connected</div>',
                unsafe_allow_html=True
            )

        except RuntimeError:
            st.markdown(
                '<div class="backend-indicator">'
                'Backend unavailable</div>',
                unsafe_allow_html=True
            )

        st.caption("English | Roman Urdu")

    return page


# --------------------------------------------------
# SUGGESTED QUESTIONS
# --------------------------------------------------

def render_suggested_questions():
    st.markdown("#### Suggested questions")

    suggestions = [
        "What is the refund policy?",
        "What are the support hours?",
        "Can you summarize the policies?"
    ]

    columns = st.columns(3)

    conversation_id = (
        st.session_state.active_conversation_id
    )

    for index, suggestion in enumerate(suggestions):
        with columns[index]:
            if st.button(
                suggestion,
                key=f"suggestion_{conversation_id}_{index}",
                use_container_width=True
            ):
                st.session_state.pending_question = suggestion
                st.rerun()


# --------------------------------------------------
# CHAT MESSAGE DISPLAY
# --------------------------------------------------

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


# --------------------------------------------------
# CHAT INTERFACE
# --------------------------------------------------

def render_chat():
    conversation = get_active_conversation()
    messages = conversation["messages"]

    st.title("Support Assistant")

    st.markdown(
        '<p class="app-subtitle">'
        "Ask questions about company policies "
        "in English or Roman Urdu."
        "</p>",
        unsafe_allow_html=True
    )

    st.divider()

    # Render chat input before suggestions so we can detect
    # manually submitted questions in the current run.
    typed_question = st.chat_input(
        "Ask a question in English or Roman Urdu...",
        key=f"chat_input_{conversation['id']}"
    )

    question = (
        st.session_state.pending_question
        or typed_question
    )

    # Show suggestions only when the conversation is genuinely
    # empty and no question has been submitted or queued.
    if (
        not messages
        and not question
        and not st.session_state.pending_question
    ):
        st.markdown("### How can we help?")

        st.caption(
            "Enter a question below or choose one of the "
            "suggested questions to get started."
        )

        render_suggested_questions()

    elif messages:
        st.caption(
            f"Conversation started {conversation['created_at']}"
        )

    for index, message in enumerate(messages):
        render_message(message, index)

    if question:
        st.session_state.pending_question = None

        user_timestamp = current_time()

        messages.append({
            "role": "user",
            "content": question,
            "timestamp": user_timestamp
        })

        if conversation["title"] == "New conversation":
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


# --------------------------------------------------
# DOCUMENT UPLOAD FEEDBACK
# --------------------------------------------------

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


# --------------------------------------------------
# DOCUMENT MANAGEMENT
# --------------------------------------------------

def render_documents():
    st.title("Company Documents")

    st.markdown(
        '<p class="app-subtitle">'
        "Upload and manage company policies and support documents."
        "</p>",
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

    uploaded_file = st.file_uploader(
        "Choose a PDF document",
        type=["pdf"],
        help="Maximum file size: 10 MB."
    )

    if uploaded_file is not None:
        file_size = uploaded_file.size

        st.caption(
            f"Selected: {uploaded_file.name} | "
            f"{file_size / (1024 * 1024):.2f} MB"
        )

        if file_size > MAX_FILE_SIZE:
            st.error("This PDF exceeds the 10 MB upload limit.")

        elif st.button(
            "Upload and process document",
            type="primary"
        ):
            with st.spinner("Uploading and processing document..."):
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
                            "This document has already been uploaded "
                            "with identical contents."
                        )
                    else:
                        st.error(f"Upload failed: {error_message}")

    st.divider()

    header_col, refresh_col = st.columns([4, 1])

    with header_col:
        st.subheader("Uploaded Documents")

    with refresh_col:
        if st.button("Refresh", use_container_width=True):
            st.rerun()

    try:
        result = api_request("GET", "/documents")
        documents = result.get("documents", [])

        if not documents:
            st.info(
                "No documents have been uploaded yet. "
                "Upload a PDF to get started."
            )
            return

        total_documents = len(documents)

        active_documents = sum(
            1
            for document in documents
            if document.get("status") == "active"
        )

        metric_col1, metric_col2 = st.columns(2)

        with metric_col1:
            st.metric("Registered documents", total_documents)

        with metric_col2:
            st.metric("Active documents", active_documents)

        st.divider()

        for document in documents:
            document_id = document["document_id"]
            filename = document["filename"]
            version = document["version"]
            status = document["status"]

            with st.container(border=True):
                details_col, action_col = st.columns([4, 1])

                with details_col:
                    st.markdown(f"**{filename}**")

                    st.caption(
                        f"Version {version} | "
                        f"Status: {status.replace('_', ' ').title()}"
                    )

                    updated_at = document.get("updated_at")

                    if updated_at:
                        st.caption(f"Last updated: {updated_at}")

                with action_col:
                    if st.button(
                        "Delete",
                        key=f"delete_{document_id}",
                        type="secondary"
                    ):
                        st.session_state.document_to_delete = document_id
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

                                if delete_result.get("status") == "deleted":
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
                                st.error(f"Deletion failed: {exc}")

                    with cancel_col:
                        if st.button(
                            "Cancel",
                            key=f"cancel_{document_id}"
                        ):
                            st.session_state.document_to_delete = None
                            st.rerun()

    except RuntimeError as exc:
        st.error(f"Could not load documents: {exc}")


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

def main():
    initialize_session()

    page = render_sidebar()

    if page == "Chat":
        render_chat()

    elif page == "Documents":
        render_documents()


if __name__ == "__main__":
    main()

