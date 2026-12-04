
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

st.warning(
    "Educational prototype only. This app does not provide "
    "medical diagnosis or treatment advice."
)

language = st.selectbox(
    "Choose Summary Language",
    ["English", "Tamil"]
)

uploaded_file = st.file_uploader(
    "Upload your Medical Report (PDF)",
    type=["pdf"]
)

if uploaded_file is not None:

    try:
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

        if st.button("Generate Summary"):

            if report_text.strip():

                if language == "English":
                    summary = (
                        "Report text extracted successfully.\n\n"
                        "Please review the laboratory values and "
                        "reference ranges in the report.\n\n"
                        "Consult a qualified doctor for medical "
                        "interpretation. This is not a diagnosis."
                    )

                else:
                    summary = (
                        "மருத்துவ அறிக்கையின் உரை "
                        "வெற்றிகரமாக எடுக்கப்பட்டது.\n\n"
                        "அறிக்கையில் உள்ள பரிசோதனை மதிப்புகள் "
                        "மற்றும் reference ranges-ஐ பாருங்கள்.\n\n"
                        "மருத்துவ விளக்கத்திற்கு தகுதியான "
                        "மருத்துவரை அணுகவும். இது நோயறிதல் அல்ல."
                    )

                st.subheader("📋 Report Summary")

                st.write(summary)

                st.download_button(
                    "⬇️ Download Summary",
                    summary,
                    file_name="Medical_Report_Summary.txt"
                )

            else:
                st.error(
                    "No readable text found. "
                    "This PDF may be scanned."
                )

    except Exception as error:
        st.error(f"Error reading PDF: {error}")

st.divider()

st.caption("TRIVORA 2026 | AI Medical Report Summarizer")
