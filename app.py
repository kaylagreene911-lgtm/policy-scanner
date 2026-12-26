import streamlit as st
import requests
from bs4 import BeautifulSoup

st.set_page_config(page_title="Fine-Print Scanner", page_icon="🔍")

st.title("🔍 Fine-Print & Policy Red-Flag Scanner")
st.write("Paste a Terms of Service URL or raw text below to uncover hidden traps.")

input_type = st.radio("How do you want to add the policy?", ["Paste a URL", "Paste Raw Text"])

policy_text = ""

if input_type == "Paste a URL":
    url = st.text_input("Enter the policy link (e.g., https://example.com):")
    if url:
        try:
            response = requests.get(url, timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")
            policy_text = soup.get_text(separator=" ", strip=True)
            st.success(f"Grabbed {len(policy_text):,} characters from the page!")
        except Exception as e:
            st.error(f"Could not read that link: {e}")
else:
    policy_text = st.text_area("Paste the Terms of Service or Privacy Policy here:", height=200)

if st.button("Scan for Red Flags"):
    if not policy_text.strip():
        st.warning("Please paste a link or some text first!")
    else:
        st.subheader("Preview of Extracted Text")
        st.write(policy_text[:500] + "...")
        st.info("Next step: Connect an AI brain here to flag hidden fees, data selling, and forced arbitration!")
