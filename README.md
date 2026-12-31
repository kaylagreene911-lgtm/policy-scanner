# Subcontract & Change-Order Red-Flag Scanner

An AI-powered contract review app built with **Streamlit**, **`pypdf`**, **BeautifulSoup4**, **Google Gemini (`gemini-3.5-flash-lite`)**, and **SHA-256 SQLite caching**—designed for electricians, HVAC, plumbers, roofers, and small trade subcontractors reviewing GC subcontracts, master subcontract agreements (MSAs), and change orders in plain English.

**Live App:** [fine-print-scanner.streamlit.app](https://fine-print-scanner.streamlit.app)

> **Disclaimer:** Not legal advice — informational review only. Always consult a construction attorney before signing any contract or change order.

## Key Features

- **Three Ways to Add a Document:**
  - **Upload a PDF (`pypdf`):** Extracts text directly from subcontract, MSA, or change-order PDFs with built-in handling for password-protected, empty (0-page), and scanned/image-only PDFs (plus clear fallback instructions to paste raw text).
  - **Paste a URL (`requests` + `BeautifulSoup4`):** Fetches and strips readable text from publicly accessible policy or agreement pages.
  - **Paste Raw Text:** Direct text input fallback for scanned contracts, emails, or copied clauses.
- **11-Point Trade Subcontractor Risk Analysis (`gemini-3.5-flash-lite`):** Produces an **Overall Risk Verdict & Bottom Line**, **Top 2 Red Flags (Free Preview)**, a full 11-point breakdown referencing specific clauses when present, and 3–5 practical **Questions to Ask Before Signing**.
- **SHA-256 SQLite Caching (`scans.db`):** Hashes the first 40,000 characters of each document so repeat scans return instantaneously with **0 API tokens used** and display measured elapsed time.
- **Optional Stripe Payment Link & Unlock Gate:** Supports configuring `STRIPE_PAYMENT_LINK` (renders a **$15** `st.link_button` CTA) and an optional `FULL_SCAN_UNLOCK_CODE` (keeps the verdict + top 2 flags as a free preview until unlocked via constant-time `hmac.compare_digest` verification). Uses `st.session_state` so entering a valid code reveals the full cached report immediately without re-scanning.

## What the Scanner Checks

1. **Pay-if-Paid / Pay-When-Paid Clauses** — waiting indefinitely or non-payment risk if the owner doesn't pay the GC
2. **Retainage Terms** — percentage held back, release triggers, and extended wait times
3. **Broad Indemnification / Hold-Harmless** — covering the GC's own negligence or overly broad third-party claims
4. **Liquidated Damages** — daily penalties, caps (or lack of caps), and delay exposure
5. **No-Damages-for-Delay** — time-only extensions with no extra pay for GC-caused delays or idle crews
6. **Flow-Down Clauses** — unseen prime contract obligations pushed onto the sub
7. **Unilateral Change-Order Rules & Short Notice Windows** — work-now-argue-later clauses or tight deadlines (e.g., 24–72 hours)
8. **Unconditional Lien Waivers Before Payment** — waiving lien rights before funds clear
9. **Warranty / Callback Creep** — extended durations, broad repair duties, or delayed start triggers
10. **Termination for Convenience** — no-cause cancellations limiting recovery for materials or mobilization
11. **Dispute Venue & Attorney Fees** — out-of-state courts/arbitration, one-sided fee shifting, or jury/lien waivers

## Tech Stack

- **Frontend / App Framework:** Python, Streamlit
- **PDF & Web Extraction:** `pypdf`, `requests`, `beautifulsoup4`
- **AI Analysis:** Google Gemini API (`google-genai`, model: `gemini-3.5-flash-lite`)
- **Caching:** SQLite (`scans.db`) with SHA-256 document hashing
- **Configuration:** `python-dotenv` and Streamlit Secrets

## Local Setup

```bash
git clone https://github.com/kaylagreene911-lgtm/policy-scanner.git
cd policy-scanner
pip install -r requirements.txt
streamlit run app.py
```

Create a `.env` file in the project root with your Gemini API key (and optional monetization settings):

```env
GEMINI_API_KEY=your_gemini_api_key
# Optional: enable the $15 checkout button and unlock-code preview gate
STRIPE_PAYMENT_LINK=https://buy.stripe.com/your-payment-link
FULL_SCAN_UNLOCK_CODE=your_unlock_code
```

## Streamlit Community Cloud Secrets

To configure the deployed app, open **App settings → Secrets** in Streamlit Community Cloud and add:

```toml
GEMINI_API_KEY = "your_gemini_api_key"
STRIPE_PAYMENT_LINK = "https://buy.stripe.com/your-payment-link"
FULL_SCAN_UNLOCK_CODE = "your_unlock_code"
```

- If `STRIPE_PAYMENT_LINK` is omitted, the sidebar gracefully displays a setup note instead of a broken button.
- If `FULL_SCAN_UNLOCK_CODE` is omitted, the full 11-point report is shown directly so you can test end-to-end without gating.

## Project Structure

- `app.py` — Streamlit UI, PDF/URL/text input handlers, SQLite SHA-256 cache, Gemini prompt/analysis, and optional Stripe unlock flow
- `requirements.txt` — Python dependencies (`streamlit`, `requests`, `beautifulsoup4`, `google-genai`, `python-dotenv`, `pypdf`)
- `scans.db` — Created automatically at runtime for cached scan reports
