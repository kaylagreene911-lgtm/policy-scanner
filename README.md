🔍 Fine-Print & Policy Red-Flag Scanner

Live App: https://fine-print-scanner.streamlit.app/
An AI-powered consumer protection tool that reads lengthy Terms of Service, Privacy Policies, and contracts—and exposes hidden traps in plain, everyday English within seconds.

🎯 Why I Built This

Nobody has time to read 25 pages of dense legal jargon before clicking "I Agree" on an app update or signing a service agreement. I built this tool to automatically scan policies from a pasted URL or raw text and categorize risks into four practical areas:
1. Data & AI Training: Selling personal data, cross-app tracking, or using uploaded content to train AI models.
2. Money & Auto-Renewals: Hidden fees, hard-to-cancel subscriptions, and automatic price increases.
3. Legal Rights: Forced arbitration clauses, class-action waivers, and unilateral terms changes.
4. Content Ownership: Broad licenses claiming rights over user-uploaded files, photos, or text.

🏗️ System Architecture & Key Decisions

To make the application fast, cost-efficient, and production-minded rather than a simple API wrapper, I designed a hash-based caching layer in front of the LLM:
Show Code
Download diagram SVG

Engineering Trade-Offs

• SHA-256 Content Hashing + SQLite Caching: Popular privacy policies (like Spotify or Instagram) are scanned repeatedly by different users. Hashing the normalized text prevents duplicate LLM calls, cutting repeat scan latency by ~99% and preserving API rate limits.
• Streamlit + Python Backend: Chosen to unify web scraping (BeautifulSoup), caching (sqlite3), AI orchestration (google-genai), and UI delivery into a single, maintainable codebase deployed via Streamlit Community Cloud.
• Environment Secret Isolation: API keys are loaded via .env locally and st.secrets in production, ensuring zero credentials are committed to version control.

🛠️ Tech Stack

• Language: Python 3.14
• Frontend & Hosting: Streamlit, Streamlit Community Cloud
• AI Model: Google Gemini API (gemini-2.5-flash)
• Web Scraping: Requests, BeautifulSoup4
• Caching & Storage: SQLite3, hashlib (SHA-256)

🚀 Run It Locally

1. Clone the repositorybash
git clone https://github.com/YOUR-USERNAME/policy-scanner.git
cd policy-scanner
Use code with caution.
2. Install dependenciesbash
pip install -r requirements.txt
Use code with caution.
3. Add your Gemini API key
Create a .env file in the root directory:text
GEMINI_API_KEY=your_api_key_here
Use code with caution.
4. Start the appbash
streamlit run app.py
Use code with caution.

🔮 Future Improvements

• PDF & DOCX Uploads: Allow renters and freelancers to upload apartment leases and work contracts directly.
• Persistent Cloud Database: Migrate SQLite cache to managed PostgreSQL (Supabase/Neon) so cached scans persist across container restarts.
• Shareable Report URLs: Generate unique query links so users can share red-flag summaries with friends.