import streamlit as st
import requests
import os
import json
import pandas as pd

if "BACKEND_URL" not in st.session_state:
    # Use environment variable or default to localhost
    # Ensure no trailing spaces and proper default
    backend_url = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
    st.session_state.BACKEND_URL = backend_url.strip()

BACKEND_URL = st.session_state.BACKEND_URL

# --- AUTH ---
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "token" not in st.session_state:
    st.session_state.token = None
if "user_info" not in st.session_state:
    st.session_state.user_info = None

def login(username, password):
    try:
        resp = requests.post(f"{BACKEND_URL}/api/login", data={"username": username, "password": password})
        if resp.status_code == 200:
            data = resp.json()
            st.session_state.token = data["access_token"]
            st.session_state.user_info = {"username": data["username"], "is_admin": data.get("is_admin", False)}
            st.session_state.authenticated = True
            st.rerun()
        else:
            try:
                msg = resp.json().get("detail", "Error")
            except:
                msg = resp.text
            st.error(f"Login failed: {msg}")
    except Exception as e:
        st.error(f"Connection error: {e}")

def register_user(username, password):
    try:
        resp = requests.post(f"{BACKEND_URL}/api/register", json={"username": username, "password": password})
        if resp.status_code == 200:
            st.success("Registration successful! Please login.")
        else:
            st.error(f"Registration failed: {resp.text}")
    except Exception as e:
        st.error(f"Connection error: {e}")

# --- API ---
def create_conversation(title="New Chat"):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    try:
        resp = requests.post(f"{BACKEND_URL}/api/conversations?title={title}", headers=headers)
        if resp.status_code == 200:
            return resp.json()
    except:
        pass
    return None

def get_conversations():
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    try:
        resp = requests.get(f"{BACKEND_URL}/api/conversations", headers=headers)
        if resp.status_code == 200:
            return resp.json()
    except:
        pass
    return []

def load_history(conv_id):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    try:
        resp = requests.get(f"{BACKEND_URL}/api/conversations/{conv_id}/history", headers=headers)
        if resp.status_code == 200:
            return resp.json()
    except:
        pass
    return []

def get_conversation_docs(conv_id):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    try:
        resp = requests.get(f"{BACKEND_URL}/api/conversations/{conv_id}/documents", headers=headers)
        if resp.status_code == 200:
            return resp.json()
    except:
        pass
    return []

# --- APP ---
def main():
    st.set_page_config(page_title="RAG Knowledge Base", page_icon="", layout="wide", initial_sidebar_state="expanded")
    
    # --- GLOBAL CSS OPTIMIZATIONS ---
    st.markdown("""
    <style>
    /* Modern minimalist font and colors */
    .stApp {
        background-color: #f8f9fa;
        color: #212529;
    }
    
    /* Login Container Centering via columns (simulated) */
    .login-container {
        max-width: 400px;
        margin: 100px auto;
        padding: 30px;
        background: white;
        border-radius: 12px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
    }
    
    /* Upload Section Bottom Sidebar */
    div[data-testid="stSidebar"] > div:first-child {
        display: flex;
        flex-direction: column;
        height: 100vh;
    }
    .spacer {
        flex-grow: 1;
    }
    .upload-area {
        background: #e9ecef;
        padding: 10px;
        border-radius: 8px;
        margin-bottom: 20px;
    }
    /* Buttons */
    .stButton > button {
        border-radius: 6px;
        font-weight: 500;
    }
    </style>
    """, unsafe_allow_html=True)

    if not st.session_state.authenticated:
        show_login()
    else:
        if st.session_state.user_info.get("is_admin"):
            show_admin()
        else:
            show_chat()

def show_login():
    # Centered Layout using Columns
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        st.markdown("<div style='text-align: center; margin-top: 50px;'><h1> RAG Knowledge Base</h1><p>Login to access your documents</p></div>", unsafe_allow_html=True)
        
        tab1, tab2 = st.tabs([" Login", " Register"])
        
        with tab1:
            with st.form("login_form", clear_on_submit=False):
                u = st.text_input("Username", placeholder="Enter your username")
                p = st.text_input("Password", type="password", placeholder="Enter your password")
                if st.form_submit_button("Sign In", use_container_width=True):
                    login(u, p)
        
        with tab2:
            with st.form("register_form", clear_on_submit=False):
                u = st.text_input("Choose Username")
                p = st.text_input("Choose Password", type="password")
                if st.form_submit_button("Create Account", use_container_width=True):
                    register_user(u, p)

def show_chat():
    user = st.session_state.user_info
    
    # Init State
    if "current_conv_id" not in st.session_state:
        st.session_state.current_conv_id = None
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Sidebar
    with st.sidebar:
        st.title(" Workspace")
        if st.button(" New Chat", use_container_width=True, type="primary"):
            c = create_conversation()
            if c:
                st.session_state.current_conv_id = c["id"]
                st.session_state.messages = []
                st.rerun()

        st.divider()
        st.markdown("**History**")

        # History List
        convs = get_conversations()
        for c in convs:
            title = c["title"] if c["title"] != "New Chat" else f"Unknown ({c['created_at'][5:10]})"
            is_active = st.session_state.current_conv_id == c["id"]
            icon = "" if is_active else ""
            
            if st.button(f"{icon} {title}", key=f"c_{c['id']}", use_container_width=True):
                st.session_state.current_conv_id = c["id"]
                st.session_state.messages = []
                msgs = load_history(c["id"])
                for m in msgs:
                    st.session_state.messages.append(m)
                st.rerun()
        
        # Spacer
        st.markdown("<div class='spacer'></div>", unsafe_allow_html=True)
        
        # Document Section (Bottom)
        if st.session_state.current_conv_id:
            with st.container():
                st.markdown("###  Context Files")
                st.markdown("<div class='upload-area'>", unsafe_allow_html=True)
                docs = get_conversation_docs(st.session_state.current_conv_id)
                if docs:
                    for d in docs:
                        st.caption(f" {d['filename']}")
                else:
                    st.caption("No files uploaded.")
                
                uploaded_file = st.file_uploader("Upload", type=["pdf", "txt"], label_visibility="collapsed")
                if uploaded_file and st.button("Attach to Chat", use_container_width=True):
                    with st.spinner("Processing..."):
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                        data = {"conversation_id": st.session_state.current_conv_id}
                        headers = {"Authorization": f"Bearer {st.session_state.token}"}
                        try:
                            r = requests.post(f"{BACKEND_URL}/api/upload", files=files, data=data, headers=headers)
                            if r.status_code == 200:
                                st.success("Attached!")
                                st.rerun()
                            else:
                                st.error(r.text)
                        except Exception as e:
                            st.error(str(e))
                st.markdown("</div>", unsafe_allow_html=True)

    # Header
    c_head, c_user = st.columns([6, 1])
    c_head.title(" Knowledge Chat")
    with c_user:
        st.markdown(f"**{user['username']}**")
        if st.button("Logout", key="logout_top"):
            st.session_state.clear()
            st.rerun()

    if not st.session_state.current_conv_id:
        st.info(" Select a conversation or start a new one to begin.")
        return

    # Chat Messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
    # Input
    if prompt := st.chat_input("Ask a question..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            mp = st.empty()
            full = ""
            try:
                headers = {"Authorization": f"Bearer {st.session_state.token}"}
                payload = {"question": prompt, "conversation_id": st.session_state.current_conv_id}
                
                # Streaming with error handling
                with requests.post(f"{BACKEND_URL}/api/query-stream", json=payload, headers=headers, stream=True) as response:
                    if response.status_code == 200:
                        for line in response.iter_lines():
                            if line:
                                txt = line.decode("utf-8")
                                if txt.startswith("data: "):
                                    data_str = txt[6:]
                                    if data_str == "[DONE]": break
                                    try:
                                        d = json.loads(data_str)
                                        if d["type"] == "token":
                                            full += d["content"]
                                            mp.markdown(full + "")
                                        elif d["type"] == "sources":
                                            srcs = d["content"]
                                            if srcs:
                                                with st.expander(f" References"):
                                                    for s in srcs: st.markdown(f"- {s}")
                                    except: pass
                        mp.markdown(full)
                        st.session_state.messages.append({"role": "assistant", "content": full})
                    else:
                        st.error(f"Backend Error: {response.text}")
            except Exception as e:
                st.error(f"Network Error: {str(e)}")

def show_admin():
    # Admin Layout
    st.markdown("##  Admin Dashboard")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        st.info(f"Welcome back, Administrator **{st.session_state.user_info['username']}**")
    with col2:
        if st.button("Logout", use_container_width=True):
            st.session_state.clear()
            st.rerun()

    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    
    tab_users, tab_logs = st.tabs([" User Management", " System Logs"])
    
    with tab_users:
        if st.button(" Refresh User List"):
            try:
                r = requests.get(f"{BACKEND_URL}/api/admin/users", headers=headers)
                if r.status_code == 200:
                    users = r.json()
                    df = pd.DataFrame(users)
                    # Pretty table
                    st.dataframe(
                        df,
                        column_config={
                            "id": "ID",
                            "username": "Username",
                            "is_admin": st.column_config.CheckboxColumn("Admin Access"),
                            "password_hash": "Password Hash (Encrypted)"
                        },
                        hide_index=True,
                        use_container_width=True
                    )
                else:
                    st.error("Failed to load users")
            except Exception as e:
                st.error(str(e))

    with tab_logs:
        if st.button(" Fetch Latest Logs"):
            try:
                r = requests.get(f"{BACKEND_URL}/api/admin/logs", headers=headers)
                if r.status_code == 200:
                    logs = r.json()
                    df_logs = pd.DataFrame(logs)
                    if not df_logs.empty:
                        # Reorder columns
                        cols = ["timestamp", "role", "conversation_id", "content"]
                        df_logs = df_logs[cols]
                        
                        st.dataframe(
                            df_logs,
                            column_config={
                                "timestamp": st.column_config.DatetimeColumn("Time", format="D MMM, HH:mm"),
                                "role": "Sender",
                                "conversation_id": "Chat ID",
                                "content": "Message Content"
                            },
                            hide_index=True,
                            use_container_width=True
                        )
                    else:
                        st.info("No logs found.")
                else:
                    st.error("Failed to load logs")
            except Exception as e:
                 st.error(str(e))

if __name__ == "__main__":
    main()

