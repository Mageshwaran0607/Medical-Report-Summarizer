         
import streamlit as st
import pandas as pd
import pymupdf

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="AI Medical Report Summarizer",
    page_icon="🩺",
    layout="wide"
)

# ---------------- CUSTOM DESIGN ----------------
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #eef7ff, #ffffff);
}

.main-title {
    font-size: 42px;
    font-weight: 800;
    color: #075985;
    text-align: center;
}

.sub-title {
    font-size: 18px;
    color: #475569;
    text-align: center;
    margin-bottom: 25px;
}

div[data-testid="stMetric"] {
    background-color: white;
    border: 1px solid #dbeafe;
    padding: 20px;
    border-radius: 15px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.05);
}

.upload-box {
    background-color: #ffffff;
    border: 2px dashed #38bdf8;
    padding: 20px;
    border-radius: 15px;
}

.footer {
    text-align: center;
    color: #64748b;
    padding: 20px;
}
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------
st.markdown(
    '<div class="main-title">🩺 AI Medical Report Summarizer</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">Understand your medical reports in simple language</div>',
    unsafe_allow_html=True
)

st.markdown("---")

st.info(
    "🔒 Educational prototype only. This application does not provide "
    "medical diagnosis or treatment advice."
)

# ---------------- LANGUAGE ----------------
language = st.selectbox(
    "🌐 Choose Summary Language",
    ["English", "Tamil"]
)

# ---------------- UPLOAD SECTION ----------------
st.markdown("## 📄 Upload Your Medical Report")

uploaded_file = st.file_uploader(
    "Upload your medical report in PDF format",
    type=["pdf"]
)

if uploaded_file is not None:

    document = pymupdf.open(
        stream=uploaded_file.read(),
        filetype="pdf"
    )

    report_text = ""

    for page in document:
        report_text += page.get_text() + "\n"

    st.success("✅ Medical report uploaded successfully!")

    st.markdown("### 📑 Extracted Report Text")

    with st.expander("View extracted PDF text"):
        st.text_area(
            "Report Information",
            report_text,
            height=250
        )

    st.markdown("---")

    # ---------------- SAMPLE CBC DATA ----------------
    st.markdown("## 📊 CBC Sample Analysis Dashboard")

    data = {
        "Parameter": [
            "Hemoglobin",
            "Red Blood Cell Count",
            "Total Leukocyte Count",
            "Platelet Count",
            "Hematocrit",
            "MCV",
            "MCH",
            "MCHC",
            "Neutrophils",
            "Lymphocytes",
            "Monocytes",
            "Eosinophils",
            "Basophils"
        ],

        "Result": [
            14, 4.3, 159, 35.6, 89, 35,
            39.3, 79, 43, 6, 6, 6, 1
        ],

        "Status": [
            "NORMAL", "LOW", "LOW", "NORMAL",
            "LOW", "NORMAL", "HIGH", "HIGH",
            "HIGH", "NORMAL", "NORMAL", "NORMAL",
            "NORMAL"
        ]
    }

    df = pd.DataFrame(data)

    # ---------------- METRICS ----------------
    col1, col2, col3 = st.columns(3)

    normal_count = (df["Status"] == "NORMAL").sum()
    high_count = (df["Status"] == "HIGH").sum()
    low_count = (df["Status"] == "LOW").sum()

    col1.metric("🟢 Normal Parameters", normal_count)
    col2.metric("🔴 High Parameters", high_count)
    col3.metric("🟠 Low Parameters", low_count)

    # ---------------- TABLE ----------------
    st.markdown("### 🧪 Report Parameters")

    def color_status(value):
        if value == "NORMAL":
            return "background-color: #dcfce7; color: #166534"
        elif value == "HIGH":
            return "background-color: #fee2e2; color: #991b1b"
        else:
            return "background-color: #ffedd5; color: #9a3412"

    styled_df = df.style.map(color_status, subset=["Status"])

    st.dataframe(
        styled_df,
        use_container_width=True,
        hide_index=True
    )

    # ---------------- SUMMARY ----------------
    st.markdown("## 📝 Report Summary")

    if language == "English":
        summary = f"""
### CBC Sample Report Summary

- Total parameters displayed: {len(df)}
- Normal parameters: {normal_count}
- High parameters: {high_count}
- Low parameters: {low_count}

This is a sample CBC analysis dashboard.
The values displayed are predefined sample data and are not
automatically calculated from the uploaded medical PDF.

Please consult a qualified healthcare professional for interpretation.
This application is not a medical diagnosis.
"""
    else:
        summary = f"""
### CBC மாதிரி அறிக்கை சுருக்கம்

- மொத்த அளவுருக்கள்: {len(df)}
- சாதாரண அளவுருக்கள்: {normal_count}
- அதிகமான அளவுருக்கள்: {high_count}
- குறைவான அளவுருக்கள்: {low_count}

இது ஒரு மாதிரி CBC பகுப்பாய்வு டாஷ்போர்டு.
காட்டப்படும் மதிப்புகள் முன்கூட்டியே அமைக்கப்பட்ட மாதிரி தரவுகள்.
பதிவேற்றப்பட்ட PDF-இலிருந்து இவை தானாக கணக்கிடப்படுவதில்லை.

விளக்கத்திற்கு தகுதியான மருத்துவரை அணுகவும்.
இது மருத்துவ நோயறிதல் அல்ல.
"""

    st.markdown(summary)

    # ---------------- DOWNLOAD ----------------
    st.download_button(
        label="⬇️ Download Report Summary",
        data=summary,
        file_name="Medical_Report_Summary.txt",
        mime="text/plain"
    )

    st.markdown("---")

    st.success("✨ Your medical report dashboard is ready!")

else:
    st.markdown("""
    <div style="
        background-color: white;
        padding: 30px;
        border-radius: 20px;
        text-align: center;
        border: 1px solid #dbeafe;
    ">
        <h2 style="color:#0369a1;">👨‍⚕️ Welcome to Your Health Dashboard</h2>
        <p style="color:#475569;">
        Upload a PDF medical report to view the extracted text
        and sample analysis dashboard.
        </p>
    </div>
    """, unsafe_allow_html=True)

# ---------------- FOOTER ----------------
st.markdown("""
<div class="footer">
    🩺 TRIVORA 2026 | AI Medical Report Summarizer<br>
    Designed for educational purposes
</div>
""", unsafe_allow_html=True)
