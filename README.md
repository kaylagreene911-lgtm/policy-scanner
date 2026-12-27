# Fine-Print & Policy Red-Flag Scanner

**Live Demo:** [fine-print-scanner.streamlit.app](https://fine-print-scanner.streamlit.app/)

An AI-powered consumer protection tool built with Streamlit and the Google Gemini API. Paste a Terms of Service URL or raw contract text to flag hidden traps in plain English across four risk categories.

## Problem It Solves
Most people click "I Agree" without reading pages of dense legal text. This app extracts policy text from a URL (or accepts pasted text directly) and organizes potential red flags into four practical areas, ending with an overall risk verdict (**Low**, **Medium**, or **High Risk**) and a one-sentence bottom line:

1. **Data & AI Training** — selling user data, cross-app tracking, or using uploaded content to train AI
2. **Money & Auto-Renewals** — hidden fees, hard-to-cancel subscriptions, and surprise price hikes
3. **Your Legal Rights** — forced arbitration, class-action waivers, and unilateral changes to terms
4. **Content Ownership** — broad licenses claiming rights over uploaded photos, files, or text

## How Caching Works (SHA-256 + SQLite)
Instead of sending every repeat request to the LLM, `app.py` fingerprints the first **40,000 characters** of the policy text using SHA-256 (`hashlib.sha256`) and checks a local SQLite database (`scans.db`, table `scan_cache`):

- **Cache miss:** Calls `gemini-3.5-flash-lite` via `google-genai`, saves the generated report keyed by `doc_hash`, and displays the measured runtime.
- **Cache hit:** Loads the saved report directly from SQLite with **0 API tokens used** and displays the measured lookup time in seconds.

## Tech Stack
- **Language:** Python 3.x
- **Frontend & Deployment:** Streamlit, Streamlit Community Cloud
- **AI Model:** Google Gemini API (`gemini-3.5-flash-lite`) via `google-genai`
- **Web Scraping:** `requests`, `beautifulsoup4` (`html.parser`)
- **Caching & Storage:** `sqlite3`, `hashlib` (SHA-256)
- **Configuration:** `python-dotenv` (`.env`)

## Project Structure
```text
policy-scanner/
├── .devcontainer/
│   └── devcontainer.json
├── app.py
├── requirements.txt
└── README.md
```

## Run Locally
1. Clone the repository:
   ```bash
   git clone https://github.com/kaylagreene911-lgtm/policy-scanner.git
   cd policy-scanner
   ```
2. Install dependencies from `requirements.txt`:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the project root with your Gemini API key:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```
4. Launch the Streamlit app:
   ```bash
   streamlit run app.py
   ```

## V2 Roadmap
- Support PDF and DOCX file uploads for leases and freelance contracts.
- Migrate the local `scans.db` SQLite cache to a persistent cloud database so cached scans survive container restarts.
- Add whitespace/case normalization before hashing and shareable report URLs.
- Add a benchmark script to measure and document average cold vs. cached scan latency.
