import hashlib
import hmac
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


def get_secret(name):
    value = os.getenv(name)
    if value:
        return value.strip()
    try:
        secret = st.secrets.get(name)
        return str(secret).strip() if secret else None
    except Exception:
        return None


api_key = get_secret("GEMINI_API_KEY")
stripe_payment_link = get_secret("STRIPE_PAYMENT_LINK")
unlock_code_expected = get_secret("FULL_SCAN_UNLOCK_CODE")
PREVIEW_MARKER = "## Full Subcontractor Risk Breakdown"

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
st.set_page_config(page_title="Subcontract Red-Flag Scanner", page_icon="🔍", layout="centered")
st.title("🔍 Subcontract & Change-Order Red-Flag Scanner")
st.write(
    "Built for electricians, HVAC, plumbers, roofers, and small trade subcontractors. "
    "Upload a PDF, paste a URL, or paste raw text from a GC subcontract, master subcontract agreement (MSA), "
    "or change order to spot payment, delay, and liability traps in plain English."
)
st.caption("⚠️ Not legal advice — informational review only. Always consult a construction attorney before signing.")

# --- SIDEBAR: STRIPE UNLOCK / ACCESS ---
with st.sidebar:
    st.subheader("Full Subcontract Scan ($15)")
    if stripe_payment_link and stripe_payment_link.startswith(("https://", "http://")):
        st.link_button(
            "Unlock Full Subcontract Scan ($15)",
            stripe_payment_link,
            type="primary",
            use_container_width=True,
        )
    else:
        st.info(
            "Payment link not configured yet. Add `STRIPE_PAYMENT_LINK` "
            "(and optional `FULL_SCAN_UNLOCK_CODE`) in **Streamlit Community Cloud → "
            "App settings → Secrets** to enable the $15 checkout button."
        )

    entered_code = ""
    if unlock_code_expected:
        entered_code = st.text_input(
            "Have an unlock code?",
            type="password",
            placeholder="Enter code from checkout",
        ).strip()

is_unlocked = (
    not unlock_code_expected
    or (bool(entered_code) and hmac.compare_digest(entered_code, unlock_code_expected))
)

input_type = st.radio("How do you want to add the subcontract?", ["Upload a PDF", "Paste a URL", "Paste Raw Text"])
policy_text = ""

if input_type == "Paste a URL":
    url = st.text_input("Enter the link to the subcontract, MSA, or policy:")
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
    uploaded_file = st.file_uploader("Upload a subcontract, MSA, or change-order PDF:", type=["pdf"])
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
                    st.warning(
                        "No readable text found — this PDF may be empty or scanned (image-only). "
                        "Please paste the text manually under 'Paste Raw Text'."
                    )
        except Exception as e:
            st.error(f"Could not read that PDF: {e}. Please try pasting the text manually under 'Paste Raw Text'.")
else:
    policy_text = st.text_area("Paste the GC subcontract, MSA, or change order text here:", height=200)


def render_report(report_text):
    st.markdown("---")
    if is_unlocked or PREVIEW_MARKER not in report_text:
        st.markdown(report_text)
        if not is_unlocked and unlock_code_expected:
            st.info("Full report shown because the preview section marker was not found.")
    else:
        preview_part = report_text.split(PREVIEW_MARKER, 1)[0].strip()
        st.markdown(preview_part)
        st.markdown("---")
        st.warning("🔒 Free preview shows the overall verdict and top 2 red flags. Unlock the full 11-point subcontractor breakdown below.")
        if stripe_payment_link and stripe_payment_link.startswith(("https://", "http://")):
            st.link_button(
                "Unlock Full Subcontract Scan ($15)",
                stripe_payment_link,
                type="primary",
            )
        st.caption("After payment, enter your unlock code in the left sidebar to reveal all 11 clause checks.")


if st.button("Scan for Red Flags", type="primary"):
    if not policy_text.strip():
        st.warning("Please upload a readable PDF, paste a link, or paste some text first!")
    else:
        start_time = time.time()
        # Create a unique fingerprint of the first 40,000 characters
        clean_text = policy_text[:40000]
        doc_hash = hashlib.sha256(clean_text.encode("utf-8")).hexdigest()

        # 1. Check cache first
        cached_report = get_cached_report(doc_hash)

        if cached_report:
            elapsed = time.time() - start_time
            st.session_state["last_report"] = cached_report
            st.session_state["last_status"] = (
                "success",
                f"⚡ Instant Cache Hit! Loaded saved report in {elapsed:.3f} seconds (0 API tokens used).",
            )
        else:
            if not api_key:
                st.error("Missing GEMINI_API_KEY! Check your .env file or Streamlit Secrets.")
            else:
                with st.spinner("First time seeing this document — scanning for subcontractor red flags..."):
                    try:
                        client = genai.Client(api_key=api_key)
                        prompt = f"""
You are a practical construction contract analyst helping small trade subcontractors (electricians, HVAC, plumbers, roofers, and specialty subs) spot costly traps before signing GC subcontracts, master subcontract agreements (MSAs), or change orders.

Write in plain, jobsite-grounded English. Quote or reference the exact clause/section if present in the text. If a category is not mentioned or looks standard, state "Not found / no major red flag identified."

Use these EXACT markdown headings in this exact order:

## Overall Risk Verdict & Bottom Line
State **Low Risk**, **Medium Risk**, or **High Risk** with a 1-2 sentence bottom line for a small sub.

## Top 2 Red Flags (Free Preview)
List the 2 highest-risk clauses a subcontractor should catch first, explaining why each hits their cash flow, schedule, or liability.

## Full Subcontractor Risk Breakdown
Check every single item below:
1. **Pay-if-Paid / Pay-When-Paid Clauses** (risk of waiting indefinitely or never getting paid if the owner doesn't pay the GC)
2. **Retainage Terms** (percentage held back, release triggers, and long wait times after substantial completion)
3. **Broad Indemnification / Hold-Harmless** (covering the GC's own negligence or overly broad third-party claims)
4. **Liquidated Damages** (daily penalty amounts, caps or lack of caps, and exposure for delays outside the sub's control)
5. **No-Damages-for-Delay** (time-only extensions with zero extra pay for GC-caused schedule delays or idle crews)
6. **Flow-Down Clauses** (incorporating an unseen prime contract that forces prime obligations onto the sub)
7. **Unilateral Change-Order Rules & Short Notice Windows** (work-now-argue-later clauses, missing written sign-off, or strict notice deadlines like 24–72 hours)
8. **Unconditional Lien Waivers Before Payment** (waiving lien rights before money actually clears)
9. **Warranty / Callback Creep** (extended warranty periods, broad repair duties, or starting only after whole-project completion)
10. **Termination for Convenience** (GC canceling without cause and limiting sub recovery for committed materials, mobilization, or lost work)
11. **Dispute Venue & Attorney Fees** (out-of-state courts/arbitration, one-sided fee shifting, or waiving jury/lien rights)

End with a brief **Questions to Ask Before Signing** bullet list (3–5 practical questions).
Note that this review is informational only and not legal advice.

Document text:
{clean_text}
"""
                        response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=prompt,
                        )
                        save_report(doc_hash, response.text)
                        elapsed = time.time() - start_time
                        st.session_state["last_report"] = response.text
                        st.session_state["last_status"] = (
                            "info",
                            f"🧠 Fresh AI Scan completed in {elapsed:.2f} seconds and saved to cache.",
                        )
                    except Exception as e:
                        st.error(f"AI Scan failed: {e}")

if "last_report" in st.session_state:
    status_type, status_msg = st.session_state.get("last_status", ("info", ""))
    if status_type == "success" and status_msg:
        st.success(status_msg)
    elif status_msg:
        st.info(status_msg)
    render_report(st.session_state["last_report"])
