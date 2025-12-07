# Di bagian import paling atas
import streamlit as st
import requests
import json
from datetime import datetime, timedelta
import os
import company_data as data  # ganti agar akses data & fungsi

# ==============================
# GEMINI API CONFIGURATION
# ==============================
API_KEY = "AIzaSyA7aFCV8gfDnrAspLfZUFPB-NmR-hWBdrk"
MODEL_NAME = "models/gemini-2.5-flash"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/{MODEL_NAME}:generateContent?key={API_KEY}"

# Chat history file
HISTORY_FILE = "sawah_logistik_history.txt"

# ==============================
# GEMINI API CALL FUNCTION
# ==============================
def send_to_gemini(prompt):
    try:
        headers = {"Content-Type": "application/json"}
        data = {"contents": [{"parts": [{"text": prompt}]}]}

        response = requests.post(API_URL, headers=headers, data=json.dumps(data), timeout=20)
        result = response.json()

        if "error" in result:
            return f"⚠️ API Error: {result['error'].get('message', 'Unknown error')}"

        candidates = result.get("candidates", [])
        if candidates and "content" in candidates[0]:
            parts = candidates[0]["content"].get("parts", [])
            if parts and "text" in parts[0]:
                return parts[0]["text"].strip()

        return "⚠️ Tidak ada respons yang valid dari AI."

    except requests.exceptions.RequestException as e:
        return f"🌐 Connection Error: {e}"
    except Exception as e:
        return f"❌ Unexpected Error: {str(e)}"

# ==============================
# SESSION MANAGEMENT
# ==============================
def init_session_state():
    """Initialize session state variables"""
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "🌿 Welcome to CV Sawah Logistik! We specialize in indoor and outdoor furniture design. How can I assist you today?"}
        ]
    if "chat_memory" not in st.session_state:
        st.session_state.chat_memory = []
    if "current_session_id" not in st.session_state:
        st.session_state.current_session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    if "active_conversation_raw" not in st.session_state:
        st.session_state.active_conversation_raw = None

# ==============================
# CHAT MEMORY (context awareness)
# ==============================
def get_chat_memory():
    if "chat_memory" not in st.session_state:
        st.session_state.chat_memory = []
    return st.session_state.chat_memory

def update_chat_memory(user_msg, bot_msg):
    chat_memory = get_chat_memory()
    chat_memory.append(f"User: {user_msg}")
    chat_memory.append(f"Assistant: {bot_msg}")
    # Keep only the last 6 entries for context
    if len(chat_memory) > 6:
        chat_memory = chat_memory[-6:]
    st.session_state.chat_memory = chat_memory

def create_prompt_with_context(new_message):
    chat_memory = get_chat_memory()
    last_context = "\n".join(chat_memory)
    
    # Build company information string
    company_details = f"""
Company Name: {data.company_info['name']}
Established: {data.company_info['established']} ({data.company_info['experience_years']} of experience)
About: {data.company_info['description']}

Services:
"""
    for service in data.company_info['services']:
        company_details += f"- {service['name']}: {service['description']}\n"
    
    company_details += "\nIndoor Furniture Categories:\n"
    for category in data.company_info['indoor_furniture']:
        company_details += f"- {category['category']}\n"
        for product in category['products']:
            company_details += f"  * {product['name']}: Made from {', '.join(product['materials'])}. {product['description']}\n"
    
    company_details += "\nOutdoor Furniture Categories:\n"
    for category in data.company_info['outdoor_furniture']:
        company_details += f"- {category['category']}\n"
        for product in category['products']:
            company_details += f"  * {product['name']}: Made from {', '.join(product['materials'])}. {product['description']}\n"
    
    company_details += "\nMaterials We Work With:\n"
    for material in data.company_info['materials']:
        company_details += f"- {material['name']}: {material['description']}\n"
    
    company_details += f"\nContact Information:\n"
    company_details += f"Address: {data.company_info['contact']['address']}\n"
    company_details += f"Phone: {data.company_info['contact']['phone']}\n"
    company_details += f"Email: {data.company_info['contact']['email']}\n"
    company_details += f"Operating Hours: {data.company_info['contact']['operating_hours']}\n"
    
    # Detect user intent to focus the response
    msg_lower = new_message.lower()
    intent_map = {
        "pricing": ["harga", "biaya", "berapa", "price", "cost"],
        "specifications": ["ukuran", "dimensi", "spesifikasi", "spec", "size"],
        "materials": ["bahan", "material", "wood", "metal", "finish"],
        "warranty": ["garansi", "warranty"],
        "delivery": ["pengiriman", "delivery", "shipping"],
        "lead_time": ["waktu", "produksi", "lead time", "pembuatan"],
        "customization": ["kustom", "custom", "desain", "model", "bentuk", "warna"],
        "availability": ["stok", "tersedia", "availability"],
        "ordering": ["pesan", "order", "pemesanan"],
        "catalog": ["katalog", "catalog", "daftar produk", "list produk"]
    }
    intents = [tag for tag, kws in intent_map.items() if any(k in msg_lower for k in kws)]
    intent_str = ", ".join(intents) if intents else "general_inquiry"
    # simple language detection (Bahasa vs English)
    is_bahasa = any(k in msg_lower for k in [
        "harga","ukuran","dimensi","bahan","garansi","pengiriman","waktu","produksi","kustom","model","bentuk","warna","stok","pesan","pemesanan","tersedia"
    ]) or (" yang " in msg_lower or " dan " in msg_lower)
    # deteksi sapaan agar jawaban pembuka tidak terlalu panjang
    greeting_keywords = ["halo", "hallo", "hai", "hey", "hello", "selamat pagi", "selamat siang", "selamat malam"]
    is_greeting = any(k in msg_lower for k in greeting_keywords) and len(msg_lower.split()) <= 6

    return (
        "You are a professional assistant for CV Sawah Logistik, a furniture company specializing in indoor and outdoor interior design.\n"
        f"Detailed Company Information:\n{company_details}\n"
        "Provide **short and focused** responses about our furniture products and services using only the information that is relevant to the user's current question.\n"
        "Always respond in the same language as the user's message. If the user writes in Indonesian, respond in Indonesian; if in English, respond in English; otherwise mirror the user's language.\n"
        f"User intent detected: {intent_str}. Answer directly to this intent.\n"
        "Rules for your answer:\n"
        f"- If this is just a greeting (is_greeting = {is_greeting}), reply with 1–2 short sentences to welcome the user and ask what they need.\n"
        "- If the user asks about catalog/katalog or wanting to see products, ALWAYS say that we **do have an internal/online catalog** and you can describe products, categories, and example items from it. Never say that we do not have a catalog.\n"
        "- For catalog questions, offer 1) a short explanation that we have a digital catalog, and 2) ask which area (indoor/outdoor/ruang tamu/taman, etc.) or product type they want to see so you can list some examples.\n"
        "- If the user asks about price, focus on giving a realistic price range and the main factors that affect it; do NOT explain unrelated company info.\n"
        "- If the user asks about specifications, answer only size, materials, and key technical details.\n"
        "- Use at most 3 bullet points OR 1 short paragraph; avoid long templates like 'Summary/Relevant details/Next steps'.\n"
        "- Only ask a clarifying question if it is really necessary for accuracy.\n"
        "Here is the previous conversation context, followed by the new user message:\n\n"
        f"{last_context}\nUser: {new_message}\nAssistant:"
    )

# ==============================
# CHAT HISTORY FUNCTIONS
# ==============================
def get_conversations():
    """Get all conversations grouped by session"""
    if not os.path.exists(HISTORY_FILE):
        return []
    
    conversations = []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if content:
                # Split by double newlines to get individual conversations
                raw_conversations = content.split("\n\n")
                for i, conv in enumerate(raw_conversations):
                    if conv.strip():
                        lines = conv.strip().split("\n")
                        if lines:
                            # Extract timestamp from first line
                            first_line = lines[0]
                            if "[" in first_line and "]" in first_line:
                                start_idx = first_line.find("[") + 1
                                end_idx = first_line.find("]")
                                timestamp = first_line[start_idx:end_idx]
                            else:
                                timestamp = "Unknown"
                            
                            # Extract explicit Title line if present, else derive from first user message
                            title = "Untitled Conversation"
                            explicit_title = None
                            first_user_msg = None
                            for line in lines:
                                if "] Title: " in line and explicit_title is None:
                                    explicit_title = line[line.find("] Title: ") + len("] Title: "):]
                                elif "] User: " in line and first_user_msg is None:
                                    first_user_msg = line[line.find("] User: ") + len("] User: "):]

                            if explicit_title:
                                title = explicit_title
                            elif first_user_msg:
                                words = first_user_msg.split()
                                snippet = " ".join(words[:8])
                                title = snippet + ("..." if len(words) > 8 else "")
                            
                            conversations.append({
                                "id": f"conv_{i}",
                                "title": title,
                                "timestamp": timestamp,
                                "raw": conv
                            })
    except Exception as e:
        st.warning(f"Could not parse chat history: {e}")
    
    return conversations

def continue_conversation(conversation_raw):
    """Load a previous conversation into the current session"""
    messages = [
        {"role": "assistant", "content": "🌿 Welcome to CV Sawah Logistik! We specialize in indoor and outdoor furniture design. How can I assist you today?"}
    ]
    chat_memory = []
    
    lines = conversation_raw.strip().split("\n")
    for line in lines:
        if "] User: " in line:
            user_msg = line[line.find("] User: ") + 8:]
            messages.append({"role": "user", "content": user_msg})
            chat_memory.append(f"User: {user_msg}")
        elif "] Assistant: " in line:
            assistant_msg = line[line.find("] Assistant: ") + 12:]
            messages.append({"role": "assistant", "content": assistant_msg})
            chat_memory.append(f"Assistant: {assistant_msg}")
    
    st.session_state.messages = messages
    st.session_state.chat_memory = chat_memory[-6:] if len(chat_memory) > 6 else chat_memory  # Keep last 6 for context
    st.session_state.current_session_id = f"continued_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    st.session_state.active_conversation_raw = conversation_raw

def delete_conversation(conversation_raw):
    """Delete a conversation from the history file"""
    try:
        # Read all content
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Remove the conversation
        updated_content = content.replace(conversation_raw + "\n\n", "").replace(conversation_raw, "")
        
        # Write back to file
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            f.write(updated_content.strip())
            
        return True
    except Exception as e:
        st.error(f"Error deleting conversation: {e}")
        return False

def _append_to_active_conversation(new_lines):
    """Append lines to the currently active conversation block in the history file."""
    try:
        if not os.path.exists(HISTORY_FILE):
            return False
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            content = f.read()
        raw = st.session_state.get("active_conversation_raw")
        if not raw or raw not in content:
            return False
        updated = (raw.strip() + "\n" + "\n".join(new_lines)).strip()
        updated_content = content.replace(raw, updated)
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            f.write(updated_content.strip())
        st.session_state.active_conversation_raw = updated
        return True
    except Exception as e:
        st.warning(f"Failed to append to conversation: {e}")
        return False

def _create_new_conversation_block(title, new_lines):
    """Create a new conversation block and set it as active."""
    ts = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    header = [f"[{ts}] Title: {title}"]
    block_without_sep = "\n".join(header + new_lines)
    block = block_without_sep + "\n\n"
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(block)
    st.session_state.active_conversation_raw = block_without_sep
    return True

def rename_conversation(conversation_raw, new_title):
    """Rename a conversation by adding/updating a Title line"""
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        lines = conversation_raw.strip().split("\n")
        ts_now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        # Update existing Title line or insert near top
        updated_lines = []
        title_updated = False
        for ln in lines:
            if "] Title: " in ln and not title_updated:
                updated_lines.append(f"[{ts_now}] Title: {new_title}")
                title_updated = True
            else:
                updated_lines.append(ln)
        if not title_updated:
            # Insert after first line (keep timestamp line as first)
            if updated_lines:
                updated_lines = [updated_lines[0], f"[{ts_now}] Title: {new_title}"] + updated_lines[1:]
            else:
                updated_lines = [f"[{ts_now}] Title: {new_title}"]

        updated_conv = "\n".join(updated_lines)
        updated_content = content.replace(conversation_raw, updated_conv)

        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            f.write(updated_content.strip())
        return True
    except Exception as e:
        st.error(f"Error renaming conversation: {e}")
        return False

def clean_history(max_items=50, max_age_days=30):
    """Remove duplicate conversations and apply limits by age and count"""
    try:
        if not os.path.exists(HISTORY_FILE):
            return
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
        if not content:
            return

        now = datetime.now()
        raw_conversations = [c for c in content.split("\n\n") if c.strip()]
        unique = []
        seen = set()
        for conv in raw_conversations:
            if conv not in seen:
                seen.add(conv)
                unique.append(conv)

        def parse_ts(c):
            first = c.strip().split("\n")[0]
            if "[" in first and "]" in first:
                t = first[first.find("[")+1:first.find("]")]
                try:
                    return datetime.strptime(t, "%d/%m/%Y %H:%M:%S")
                except Exception:
                    return datetime.min
            return datetime.min

        # filter by age
        cutoff = now - timedelta(days=max_age_days)
        filtered = [c for c in unique if parse_ts(c) >= cutoff]

        # sort by timestamp descending and cap
        filtered.sort(key=parse_ts, reverse=True)
        final = filtered[:max_items]

        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            f.write("\n\n".join(final).strip())
    except Exception as e:
        st.warning(f"Could not clean history: {e}")

def start_new_chat():
    """Start a new chat session"""
    st.session_state.messages = [
        {"role": "assistant", "content": "🌿 Welcome to CV Sawah Logistik! We specialize in indoor and outdoor furniture design. How can I assist you today?"}
    ]
    st.session_state.chat_memory = []
    st.session_state.current_session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    st.session_state.active_conversation_raw = None

# ==============================
# STREAMLIT APP
# ==============================
def main():
    # Page configuration
    st.set_page_config(
        page_title="🪑 Furniture Design Assistant",
        page_icon="🪑",
        layout="wide"
    )
    
    # Custom CSS for furniture theme
    st.markdown("""
        <style>
        .stApp {
            background: radial-gradient(circle at top left, #4e342e, #1b1716);
            color: #f5f5f5;
            font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }
        .main-header {
            background: linear-gradient(135deg, #c6975b, #8b5e34);
            padding: 1rem;
            border-radius: 10px;
            margin-bottom: 1rem;
            color: #fff3e0;
            text-align: center;
            box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35);
        }
        .user-message {
            background: #4e342e;
            padding: 10px;
            border-radius: 10px;
            margin: 10px 0;
            text-align: right;
            color: #ffe0b2;
            box-shadow: 0 3px 8px rgba(0, 0, 0, 0.35);
        }
        .ai-message {
            background: #2d2725;
            padding: 10px;
            border-radius: 10px;
            margin: 10px 0;
            color: #b2dfdb;
            box-shadow: 0 3px 8px rgba(0, 0, 0, 0.35);
        }
        .footer {
            text-align: center;
            color: #A1887F;
            font-size: 0.8rem;
            margin-top: 2rem;
        }
        [data-testid=stSidebar] {
            background: #2b211f;
            border-right: 1px solid rgba(255, 255, 255, 0.05);
        }
        /* Card feel for each history item */
        .history-card {
            background: rgba(255, 255, 255, 0.03);
            border-radius: 10px;
            padding: 0.4rem 0.6rem 0.6rem 0.6rem;
            margin-bottom: 0.6rem;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }
        .stButton>button {
            width: 100% !important;
            margin-bottom: 6px;
            border-radius: 999px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            background: linear-gradient(135deg, #5d4037, #3e2723);
            color: #f5f5f5;
            font-size: 0.8rem;
            padding: 0.35rem 0.3rem;
            white-space: nowrap;          /* cegah teks turun jadi vertikal */
            text-overflow: ellipsis;
            overflow: hidden;
        }
        .stExpander {
            margin-bottom: 10px;
            border-radius: 10px !important;
            overflow: hidden;
        }
        .stExpander > summary {
            background: rgba(255, 255, 255, 0.02);
            font-size: 0.85rem;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown('<div class="main-header">', unsafe_allow_html=True)
    st.title("🪑 Furniture Design Assistant")
    st.markdown("Specializing in indoor and outdoor furniture design")
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Initialize session state
    init_session_state()
    
    # Sidebar for history and new chat
    with st.sidebar:
        st.title("🪑 Furniture Design Assistant")
        st.markdown("---")
        
        # New Chat button
        if st.button("➕ New Chat", use_container_width=True):
            start_new_chat()
            st.rerun()
        
        st.markdown("---")
        st.subheader("History")

        # Refresh button
        if st.button("🔄 Refresh", key="refresh_history"):
            st.rerun()

        # Clean history button
        if st.button("🧹 Clean History", key="clean_history"):
            clean_history()
            st.success("History cleaned")
            st.rerun()

        # Display chat history
        clean_history()
        conversations = get_conversations()
        
        if not conversations:
            st.info("No chat history available yet.")
        else:
            # Display conversations in reverse order (newest first)
            for conv in reversed(conversations):
                # Bungkus tiap item history dalam "card" agar rapi
                with st.container():
                    st.markdown('<div class="history-card">', unsafe_allow_html=True)
                    with st.expander(f"💬 {conv['title'][:32]}{'...' if len(conv['title']) > 32 else ''}"):
                        st.markdown(f"**Date:** {conv['timestamp']}")
                        st.markdown(f"**Title:** {conv['title']}")
                        
                        # Show first few lines of the conversation
                        lines = conv['raw'].strip().split("\n")
                        user_messages = [line for line in lines if "] User: " in line]
                        if user_messages:
                            first_user_msg = user_messages[0][user_messages[0].find("] User: ") + 8:]
                            st.markdown(f"**First message:** {first_user_msg[:60]}{'...' if len(first_user_msg) > 60 else ''}")
                        
                        # Action buttons - pakai label pendek supaya tidak turun ke bawah
                        new_title = st.text_input(
                            "Rename title",
                            value=conv['title'],
                            key=f"title_{conv['id']}",
                        )

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            if st.button("Open", key=f"continue_{conv['id']}", use_container_width=True):
                                continue_conversation(conv['raw'])
                                st.rerun()
                        with col2:
                            if st.button("Del", key=f"delete_{conv['id']}", use_container_width=True):
                                if delete_conversation(conv['raw']):
                                    st.success("Conversation deleted!")
                                    st.rerun()
                                else:
                                    st.error("Failed to delete conversation.")
                        with col3:
                            if st.button("Rename", key=f"rename_{conv['id']}", use_container_width=True):
                                if rename_conversation(conv['raw'], new_title.strip() or conv['title']):
                                    st.success("Conversation renamed!")
                                    st.rerun()
                                else:
                                    st.error("Failed to rename conversation.")
                    st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("💾 Chat history auto-saved")
        st.markdown("Powered by AI Engine")
        st.markdown("© 2025 CV Sawah Logistik")
    
    # Main chat area
    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # User input
    if prompt := st.chat_input("Type your message here..."):
        # Di dalam main(), bagian input chat
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
    
        # 1) Deteksi produk & tampilkan kartu spesifikasi + harga
        matched = data.find_products_by_query(prompt)
        if matched:
            shown = matched[:3]  # batasi maksimal 3 kartu
            details_blocks = []
            for p in shown:
                details_blocks.append(data.format_product_details(p))
            details_text = "🧾 Spesifikasi & Harga Produk:\n\n" + "\n\n".join(details_blocks)

            with st.chat_message("assistant"):
                st.markdown(details_text)
            st.session_state.messages.append({"role": "assistant", "content": details_text})

        # 2) Tetap panggil API untuk jawaban naratif/lanjutan
        full_prompt = create_prompt_with_context(prompt)
        with st.chat_message("assistant"):
            with st.spinner("🪑 Assistant is typing..."):
                response = send_to_gemini(full_prompt)
            st.markdown(response)
            st.session_state.messages.append({"role": "assistant", "content": response})
            update_chat_memory(prompt, response)

            # Simpan ke blok percakapan aktif (Continue) atau buat blok baru
            ts = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            new_lines = [f"[{ts}] User: {prompt}"]
            if matched:
                new_lines.append(f"[{ts}] Assistant: {details_text}")
            new_lines.append(f"[{ts}] Assistant: {response}")

            # Jika sedang melanjutkan percakapan, append ke blok yang sama
            if st.session_state.get("active_conversation_raw"):
                ok = _append_to_active_conversation(new_lines)
                if not ok:
                    # fallback: buat blok baru
                    w = prompt.split()
                    title_snippet = " ".join(w[:8]) + ("..." if len(w) > 8 else "")
                    _create_new_conversation_block(title_snippet, new_lines)
            else:
                # percakapan baru
                w = prompt.split()
                title_snippet = " ".join(w[:8]) + ("..." if len(w) > 8 else "")
                _create_new_conversation_block(title_snippet, new_lines)

if __name__ == "__main__":
    main()