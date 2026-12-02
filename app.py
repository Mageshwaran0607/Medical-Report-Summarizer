
import streamlit as st
import pandas as pd
import pymupdf

st.set_page_config(
    page_title="Medical Report Summarizer",
    page_icon="🩺",
    layout="wide"
)

st.title("🩺 Medical Report Summarizer")
st.subheader("AI-Powered Medical Report Analysis")

st.info(
    "Educational prototype only. This application does not "
    "provide medical diagnosis or treatment advice."
)

uploaded_file = st.file_uploader(
    "Upload your medical report (PDF)",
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

    st.subheader("Extracted Report Text")

    st.text_area(
        "Report information",
        report_text,
        height=200
    )

    st.divider()

    st.subheader("CBC Sample Analysis")

    data = {
        "Parameter": [
            "Hemoglobin", "Red Blood Cell Count",
            "Total Leukocyte Count", "Platelet Count",
            "Hematocrit", "MCV", "MCH", "MCHC",
            "Neutrophils", "Lymphocytes",
            "Monocytes", "Eosinophils", "Basophils"
        ],
        "Result": [
            14, 4, 3, 159, 35.6, 89, 35,
            39.3, 79, 43, 6, 6, 1
        ],
        "Status": [
            "NORMAL", "LOW", "LOW", "NORMAL",
            "LOW", "NORMAL", "HIGH", "HIGH",
            "HIGH", "NORMAL", "NORMAL", "NORMAL",
            "NORMAL"
        ]
    }

    df = pd.DataFrame(data)

    st.dataframe(df, use_container_width=True)

    st.subheader("Report Summary")

    col1, col2, col3 = st.columns(3)

    col1.metric("Normal", 7)
    col2.metric("High", 3)
    col3.metric("Low", 3)

    language = st.selectbox(
        "Select Summary Language",
        ["English", "Tamil"]
    )

    if language == "English":
        summary = """
        CBC sample report summary.

        The report contains 13 parameters:
        7 marked NORMAL, 3 marked HIGH and 3 marked LOW.

        Please consult a qualified doctor for interpretation.
        This is not a medical diagnosis.
        """
    else:
        summary = """
        CBC மாதிரி அறிக்கை சுருக்கம்.

        மொத்தம் 13 அளவுருக்கள் உள்ளன:
        7 சாதாரணம், 3 அதிகம், 3 குறைவு எனக் குறிக்கப்பட்டுள்ளன.

        விளக்கத்திற்கு தகுதியான மருத்துவரை அணுகவும்.
        இது மருத்துவ நோயறிதல் அல்ல.
        """

    st.write(summary)

    st.download_button(
        "Download Summary",
        summary,
        file_name="Medical_Report_Summary.txt"
    )

st.divider()
st.caption("TRIVORA 2026 | Medical Report Summarizer")
