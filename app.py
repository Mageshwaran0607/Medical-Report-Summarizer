import streamlit as st
import pymupdf
import pandas as pd

st.set_page_config(
    page_title="AI Medical Report Summarizer",
    page_icon="🩺",
    layout="wide"
)

st.title("🩺 AI Medical Report Summarizer")
st.subheader("Understand your medical reports in simple language")

st.info(
    "Educational prototype only. "
    "This application does not provide medical diagnosis or treatment advice."
)

# Sidebar
st.sidebar.title("⚙️ Settings")

language = st.sidebar.selectbox(
    "Choose Summary Language",
    ["English", "Tamil"]
)

st.sidebar.markdown("---")
st.sidebar.write("📌 Features")
st.sidebar.write("📄 PDF Report Upload")
st.sidebar.write("📊 Report Text Extraction")
st.sidebar.write("📝 Simple Summary")
st.sidebar.write("⬇️ Download Summary")

# Upload PDF
uploaded_file = st.file_uploader(
    "Upload your Medical Report (PDF)",
    type=["pdf"]
)

if uploaded_file is not None:

    document = pymupdf.open(
        stream=uploaded_file.read(),
        filetype="pdf"
    )

    report_text = ""

    for page in document:
        report_text += page.get_text()

    st.success("Medical report uploaded successfully!")

    st.subheader("📄 Extracted Report Text")

    st.text_area(
        "Report Information",
        report_text,
        height=250
    )

    st.subheader("📝 Report Summary")

    if language == "English":
        summary = f"""
        Medical Report Summary

        Your uploaded report contains the following extracted information:

        {report_text[:3000]}

        Please consult a qualified healthcare professional
        for interpretation of your medical report.
        """
    else:
        summary = f"""
        மருத்துவ அறிக்கை சுருக்கம்

        உங்கள் அறிக்கையிலிருந்து பெறப்பட்ட தகவல்கள்:

        {report_text[:3000]}

        விளக்கத்திற்கு தகுதியான மருத்துவரை அணுகவும்.
        """

    st.write(summary)

    st.download_button(
        label="⬇️ Download Summary",
        data=summary,
        file_name="Medical_Report_Summary.txt",
        mime="text/plain"
    )

st.markdown("---")
st.caption("TRIVORA 2026 | AI Medical Report Summarizer")
