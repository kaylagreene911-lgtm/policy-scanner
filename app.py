import hashlib
import os
import sqlite3
import time
import streamlit as st
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    try:
        api_key = st.secrets.get("GEMINI_API_KEY")
    except Exception:
        api_key = None

# --- DATABASE / CACHE SETUP ---
def init_db():
    conn = sqlite3.connect("scans.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS scan_cache (
            doc_hash TEXT PRIMARY KEY,
            report TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def get_cached_report(doc_hash):
    conn = sqlite3.connect("scans.db")
    row = conn.execute("SELECT report FROM scan_cache WHERE doc_hash = ?", (doc_hash,)).fetchone()
    conn.close()
    return row[0] if row else None

def save_report(doc_hash, report):
    conn = sqlite3.connect("scans.db")
    conn.execute("INSERT OR REPLACE INTO scan_cache (doc_hash, report) VALUES (?, ?)", (doc_hash, report))
    conn.commit()
    conn.close()

init_db()

# --- APP UI ---
st.set_page_config(page_title="Fine-Print Scanner", page_icon="🔍", layout="centered")
st.title("🔍 Fine-Print & Policy Red-Flag Scanner")
st.write("Paste a Terms of Service URL, upload a PDF, or paste raw text to uncover hidden traps in plain English.")

input_type = st.radio("How do you want to add the policy?", ["Paste a URL", "Upload a PDF", "Paste Raw Text"])
policy_text = ""

if input_type == "Paste a URL":
    url = st.text_input("Enter the policy link (e.g., https://spotify.com):")
    if url:
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            response = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")
            policy_text = soup.get_text(separator=" ", strip=True)
            st.success(f"Grabbed {len(policy_text):,} characters from the page!")
        except Exception as e:
            st.error(f"Could not read that link: {e}")
elif input_type == "Upload a PDF":
    uploaded_file = st.file_uploader("Upload a policy or contract PDF:", type=["pdf"])
    if uploaded_file is not None:
        try:
            reader = PdfReader(uploaded_file)
            if reader.is_encrypted:
                st.error("This PDF is password-protected. Please unlock it or paste the text manually under 'Paste Raw Text'.")
            elif not reader.pages:
                st.error("This PDF has no pages. Please upload a valid PDF or paste the text manually under 'Paste Raw Text'.")
            else:
                extracted_pages = [page.extract_text() or "" for page in reader.pages]
                policy_text = "\n".join(extracted_pages).strip()
                if policy_text:
                    st.success(f"Extracted {len(policy_text):,} characters from {len(reader.pages)} page(s)!")
                else:
                    st.warning("No readable text found — this PDF may be empty or scanned (image-only). Please paste the text manually under 'Paste Raw Text'.")
        except Exception as e:
            st.error(f"Could not read that PDF: {e}. Please try pasting the text manually under 'Paste Raw Text'.")
    else:
    policy_text = st.text_area("Paste the Terms of Service, Privacy Policy, or Lease here:", height=200)

if st.button("Scan for Red Flags", type="primary"):
    if not policy_text.strip():
        st.warning("Please paste a link, upload a readable PDF, or paste some text first!")
    else:
        start_time = time.time()
        # Create a unique fingerprint of the first 40,000 characters
        clean_text = policy_text[:40000]
        doc_hash = hashlib.sha256(clean_text.encode("utf-8")).hexdigest()

        # 1. Check cache first
        cached_report = get_cached_report(doc_hash)

        if cached_report:
            elapsed = time.time() - start_time
            st.success(f"⚡ Instant Cache Hit! Loaded saved report in {elapsed:.3f} seconds (0 API tokens used).")
            st.markdown("---")
            st.markdown(cached_report)
        else:
            if not api_key:
                st.error("Missing GEMINI_API_KEY! Check your .env file.")
            else:
                with st.spinner("First time seeing this policy — scanning the fine print..."):
                    try:
                        client = genai.Client(api_key=api_key)
                        prompt = f"""
                        You are a consumer-protection analyst. Read the following legal policy or contract and expose any hidden traps in plain, everyday English.
                        
                        Organize your findings into these exact 4 categories (if a category has no issues, write 'No major red flags found'):
                        1. **Data & AI Training** (Selling user data, cross-app tracking, using user content to train AI)
                        2. **Money & Auto-Renewals** (Hidden fees, hard-to-cancel subscriptions, surprise price hikes)
                        3. **Your Legal Rights** (Forced arbitration, waiving right to class-action lawsuits, changing terms without notice)
                        4. **Content Ownership** (Claiming broad rights/licenses over photos, files, or text the user uploads)
                        
                        End with a short **Overall Risk Verdict** (Low, Medium, or High Risk) and a 1-sentence bottom line.
                        
                        Document text:
                        {clean_text}
                        """
                        response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=prompt,
                        )
                        save_report(doc_hash, response.text)
                        elapsed = time.time() - start_time
                        st.info(f"🧠 Fresh AI Scan completed in {elapsed:.2f} seconds and saved to cache.")
                        st.markdown("---")
                        st.markdown(response.text)
                    except Exception as e:
                        st.error(f"AI Scan failed: {e}")
