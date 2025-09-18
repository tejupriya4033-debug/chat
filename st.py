import streamlit as st
import wikipedia
import requests
from bs4 import BeautifulSoup
from PIL import Image
from io import BytesIO
from googletrans import Translator  # for language translation

# --- CONFIG ---
st.set_page_config(page_title="🌐 IntelliChat – Multi-Source AI Chatbot", layout="wide")
st.title("🌐 IntelliChat – Wikipedia & Google Search Bot")

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "selected_query" not in st.session_state:
    st.session_state.selected_query = None

translator = Translator()

# --- GOOGLE SEARCH FUNCTION ---
def google_search(query):
    url = f"https://www.google.com/search?q={query}&hl=en"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")

    # Text snippets
    snippets = []
    for g in soup.find_all("div", class_="BNeawe s3v9rd AP7Wnd")[:6]:
        text = g.get_text().strip()
        if text and text not in snippets:
            snippets.append(text)

    # Images
    images = []
    for img_tag in soup.find_all("img")[:5]:
        src = img_tag.get("src")
        if src and src.startswith("http") and src not in images:
            images.append(src)
        if len(images) >= 2:
            break

    return snippets, images

# --- CHATBOT RESPONSE FUNCTION ---
def chatbot_response(query, target_lang="en"):
    # Translate query to English for searching if needed
    translated_query = translator.translate(query, dest="en").text

    # Wikipedia summary
    try:
        wiki_summary = wikipedia.summary(translated_query, sentences=2)
    except:
        wiki_summary = "❌ No Wikipedia data found."

    # Google search info + images
    snippets, images = google_search(translated_query)

    # Translate responses back to target language if needed
    wiki_summary = translator.translate(wiki_summary, dest=target_lang).text
    snippets = [translator.translate(s, dest=target_lang).text for s in snippets]

    return wiki_summary, snippets, images

# --- SIDEBAR HISTORY ---
st.sidebar.title("🕒 Chat History")
st.sidebar.subheader("Click a query to reload:")

for i, msg in enumerate(st.session_state.messages):
    if msg["role"] == "user":
        if st.sidebar.button(msg["content"], key=f"hist_{i}"):
            st.session_state.selected_query = msg["content"]

# --- USER INPUT ---
user_input = st.text_input("🔎 Ask me anything:")

# If a history query is selected
if st.session_state.selected_query:
    user_input = st.session_state.selected_query
    st.session_state.selected_query = None

# --- PROCESS QUERY ---
if user_input:
    # Save user input
    st.session_state.messages.append({"role": "user", "content": user_input})

    # Get chatbot response
    wiki_text, google_snippets, google_images = chatbot_response(user_input)

    # Add Wikipedia response
    st.session_state.messages.append({"role": "bot", "content": f"📘 Wikipedia:\n{wiki_text}", "images": []})

    # Add Google snippets
    if google_snippets:
        st.session_state.messages.append({"role": "bot", "content": "🌐 Google says:\n- " + "\n- ".join(google_snippets), "images": []})

    # Add Google images
    if google_images:
        st.session_state.messages.append({"role": "bot", "content": "🖼️ Images:", "images": google_images})

# --- DISPLAY CHAT ---
st.title("🤖 IntelliChat Conversation")
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if "images" in msg and msg["images"]:
            for img_url in msg["images"]:
                try:
                    img_response = requests.get(img_url)
                    img = Image.open(BytesIO(img_response.content))
                    st.image(img, width=250)
                except:
                    pass
