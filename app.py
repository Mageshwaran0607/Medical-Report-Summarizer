import streamlit as st
import fitz
import pandas as pd
import re
from google import genai

# ================= PAGE SETTINGS =================
st.set_page_config(
    page_title="AI Medical Report Summarizer",
    page_icon="🩺",
    layout="wide"
)

# ================= STYLE =================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg,#f0f8ff 0%,#f8fbff 55%,#edf9f5 100%);
    color:#19324b;
}
.block-container {
    max-width:1450px;
    padding-top:1.35rem;
    padding-bottom:2rem;
}
.main-title {
    text-align:center;
    padding:22px 10px 26px;
}
.main-title h1 {
    color:#075b83;
    font-size:2.5rem;
    font-weight:850;
    margin:0;
}
.main-title p {
    color:#526b80;
    font-size:1.05rem;
    margin-top:8px;
}
.section-heading {
    color:#103d63;
    font-size:1.55rem;
    font-weight:800;
    margin:22px 0 12px;
}
div[data-testid="stMetric"] {
    background:#fff;
    border:1px solid #dceaf5;
    padding:17px 18px;
    border-radius:17px;
    box-shadow:0 5px 18px rgba(20,70,110,.06);
}
div[data-testid="stMetric"] label {
    color:#58768f;
    font-weight:650;
}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color:#0b4b78;
    font-weight:800;
}
div[data-testid="stDataFrame"] {
    border:1px solid #dceaf5;
    border-radius:14px;
    overflow:hidden;
}
div[data-testid="stExpander"] {
    border:1px solid #dceaf5;
    border-radius:14px;
    background:rgba(255,255,255,.75);
}
div[data-testid="stFileUploader"] section {
    background:white;
    border:2px dashed #a9cce3;
    border-radius:16px;
}
div[data-testid="stAlert"] {
    border-radius:14px;
}
.stButton button,.stDownloadButton button {
    border-radius:12px;
    font-weight:700;
}
.summary-banner {
    background:linear-gradient(120deg,#073b66,#087e8b);
    color:white;
    padding:22px 25px;
    border-radius:18px;
    margin:8px 0 15px;
}
.summary-banner h2 {
    color:white!important;
    margin:0;
}
.summary-banner p {
    color:#e0f6ff!important;
    margin:6px 0 0;
}
.info-card {
    background:white;
    border:1px solid #dceaf5;
    border-radius:16px;
    padding:17px 20px;
    margin:10px 0;
    box-shadow:0 5px 18px rgba(20,70,110,.04);
}
.footer {
    text-align:center;
    color:#71869a;
    padding:15px;
}
</style>
""", unsafe_allow_html=True)

# ================= HEADER =================
st.markdown("""
<div class="main-title">
<h1>🩺 AI Medical Report Summarizer</h1>
<p>Understand your medical reports in simple language</p>
</div>
""", unsafe_allow_html=True)

st.divider()

st.info(
    "🔒 Educational prototype only. "
    "This application does not provide medical diagnosis or treatment advice."
)

# ================= LANGUAGE =================
language = st.selectbox(
    "🌐 Choose Summary Language",
    ["English", "Tamil"]
)

# ================= PDF UPLOAD =================
st.markdown(
    '<div class="section-heading">📄 Upload Your Medical Report</div>',
    unsafe_allow_html=True
)

st.caption("Upload your medical report in PDF format")

uploaded_pdf = st.file_uploader(
    "Upload PDF",
    type=["pdf"],
    label_visibility="collapsed"
)

# ================= PDF EXTRACTION =================
def pdf_extract(file):
    with fitz.open(
        stream=file.getvalue(),
        filetype="pdf"
    ) as doc:
        pages = len(doc)
        text = "\n".join(
            page.get_text("text") for page in doc
        ).strip()

    return text, pages


# ================= BASIC REPORT PARSER =================
def basic_parse(text):
    entries = []

    for raw in text.splitlines():
        line = re.sub(r"\s+", " ", raw).strip()

        match = re.search(
            r"(?<![A-Za-z])([-+]?\d+(?:\.\d+)?)",
            line
        )

        if not match:
            continue

        label = line[:match.start()].strip(" :-|")
        rest = line[match.end():].strip(" :-|")

        if len(label) < 2:
            continue

        if sum(ch.isalpha() for ch in label) < 2:
            continue

        if re.search(
            r"\b(date|page|phone|patient|report no|invoice)\b",
            label,
            re.I
        ):
            continue

        entries.append({
            "Parameter": label,
            "Result": match.group(1),
            "Unit / Reference text": rest[:100]
        })

    dedup = []
    seen = set()

    for row in entries:
        key = (
            row["Parameter"].lower(),
            row["Result"]
        )

        if key not in seen:
            seen.add(key)
            dedup.append(row)

    return dedup[:100]


# ================= MAIN APP =================
if uploaded_pdf:

    try:
        extracted_text, page_count = pdf_extract(uploaded_pdf)

        st.success(
            f"✅ Medical report uploaded successfully! | {uploaded_pdf.name}"
        )

        # ================= EXTRACTED TEXT =================
        with st.expander(
            "🔎 View Extracted Report Text",
            expanded=False
        ):
            if extracted_text:
                st.text_area(
                    "Extracted PDF text",
                    extracted_text[:20000],
                    height=260,
                    disabled=True
                )
            else:
                st.warning(
                    "No selectable text found. "
                    "This may be a scanned PDF; OCR is not included."
                )

        # ================= DASHBOARD =================
        st.markdown(
            '<div class="section-heading">📊 CBC Analysis Dashboard</div>',
            unsafe_allow_html=True
        )

        parsed = basic_parse(extracted_text)

        c1, c2, c3 = st.columns(3)

        c1.metric("📑 PDF Pages", page_count)
        c2.metric("🔤 Text Characters", f"{len(extracted_text):,}")
        c3.metric("🧪 Potential Numeric Rows", len(parsed))

        # ================= REPORT PARAMETERS =================
        st.markdown(
            '<div class="section-heading">🧬 Report Parameters</div>',
            unsafe_allow_html=True
        )

        if parsed:
            st.dataframe(
                pd.DataFrame(parsed),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Detected rows are heuristic and may be incorrect. "
                "Check values, units, and reference intervals against the original report."
            )

        else:
            st.warning(
                "No numeric parameter rows were detected. "
                "Check the extracted text above."
            )

        st.warning(
            "This prototype does not automatically classify results as HIGH or LOW "
            "because laboratory ranges vary by test, units, age, and other factors."
        )

        # ================= ATTRACTIVE REPORT SUMMARY =================
        st.markdown(
            '<div class="section-heading">📝 Report Summary</div>',
            unsafe_allow_html=True
        )

        st.markdown("""
        <div class="summary-banner">
          <h2>🧾 Uploaded Report Overview</h2>
          <p>Text extraction and review summary</p>
        </div>
        """, unsafe_allow_html=True)

        s1, s2, s3, s4 = st.columns(4)

        s1.metric("Total detected rows", len(parsed))
        s2.metric("PDF pages", page_count)
        s3.metric("Text characters", f"{len(extracted_text):,}")
        s4.metric("Language", language)

        st.markdown("""
        <div class="info-card">
          <h4 style="color:#0b6390;margin-top:0">
          🔍 Summary Overview
          </h4>
          <p style="color:#557087">
          The report text has been extracted. Review the detected parameter table
          and verify every result, unit, and reference range against the source PDF
          before interpretation.
          </p>
        </div>
        """, unsafe_allow_html=True)

        # ================= AI EXPLANATION =================
        st.markdown(
            '<div class="section-heading">🧠 AI Explanation</div>',
            unsafe_allow_html=True
        )

        st.caption(
            "Gemini can explain the report text in simple language. "
            "It is educational, not a diagnosis."
        )

        if st.button(
            "✨ Explain report with Gemini AI",
            type="primary",
            use_container_width=True
        ):

            api_key = st.secrets.get("GEMINI_API_KEY", "")

            if not api_key:
                st.error(
                    'Gemini API key missing. '
                    'Streamlit Manage app → Settings → Secrets: '
                    'add GEMINI_API_KEY = "your-key". '
                    'Do not add it to GitHub code or share it.'
                )

            elif not extracted_text:
                st.error("No text was extracted from this PDF.")

            else:

                prompt = f"""
Explain this report in simple {language} for educational purposes.

Do not diagnose any disease.
Do not recommend or prescribe medicines, dosages, supplements, or treatment.

Use only the report facts shown.
Do not invent values, units, or reference ranges.

Explain any abnormal flags only if explicitly included in report text.
Note possible general meanings cautiously, not as diagnoses.

Tell the reader to discuss findings with a qualified healthcare professional.

Organize into:
1. Plain-language overview
2. Results to discuss
3. Possible general explanations (not diagnoses)
4. Questions for clinician
5. General next steps
6. Safety note

Report text:
{extracted_text[:22000]}
"""

                try:
                    client = genai.Client(
                        api_key=api_key
                    )

                    with st.spinner(
                        "Gemini is preparing an educational explanation…"
                    ):
                        response = client.models.generate_content(
                            model="gemini-2.5-flash",
                            contents=prompt
                        )

                    answer = response.text or "No explanation returned."

                    st.session_state[
                        "report_ai_explanation"
                    ] = answer

                except Exception as err:
                    st.error(
                        f"Gemini analysis failed: {err}"
                    )

        if st.session_state.get("report_ai_explanation"):

            st.markdown(
                '<div class="info-card">'
                '<h4 style="color:#0b6390">📘 AI Report Explanation</h4>'
                '</div>',
                unsafe_allow_html=True
            )

            st.markdown(
                st.session_state["report_ai_explanation"]
            )

            st.download_button(
                "⬇️ Download AI Explanation",
                st.session_state["report_ai_explanation"],
                file_name="medical_report_explanation.txt",
                mime="text/plain",
                use_container_width=True
            )

        # ================= HIGH / LOW MEDICINE INFORMATION =================
        st.markdown(
            '<div class="section-heading">'
            '💊 High / Low Results — Medicine Information'
            '</div>',
            unsafe_allow_html=True
        )

        st.markdown("""
        <div class="info-card">
          <h4 style="color:#b45309;margin-top:0">
          👨‍⚕️ Doctor Review Required
          </h4>
          <p style="color:#557087">
          A HIGH or LOW flag alone does not identify a disease or determine
          the correct medicine. Treatment depends on the cause, symptoms,
          history, and clinician assessment.
          This app does not recommend specific medicines or doses.
          </p>
          <p style="color:#557087">
          <b>Discuss with your clinician:</b>
          What could explain the flagged value?
          Should it be repeated or checked with other tests?
          Is any treatment or nutrition guidance appropriate?
          </p>
        </div>
        """, unsafe_allow_html=True)

        # ================= DOWNLOAD REPORT SUMMARY =================
        summary = f"""
AI MEDICAL REPORT SUMMARIZER - REPORT OVERVIEW

File: {uploaded_pdf.name}
Pages: {page_count}
Extracted text characters: {len(extracted_text)}
Potential numeric rows detected: {len(parsed)}
Language selected: {language}

Detected rows (verify against original PDF):
{pd.DataFrame(parsed).to_string(index=False) if parsed else "No rows detected"}

Safety note:
Educational prototype only.
Not a diagnosis or prescription.
Discuss report interpretation with a qualified healthcare professional.
"""

        st.download_button(
            "📥 Download Report Summary",
            summary,
            file_name="Medical_Report_Summary.txt",
            mime="text/plain",
            use_container_width=True
        )

    except Exception as e:
        st.error(
            f"Could not process this PDF: {e}"
        )

else:

    st.markdown("""
    <div class="info-card" style="text-align:center;padding:28px">
      <div style="font-size:3rem">👨‍⚕️</div>
      <h2 style="color:#0b6390;margin:8px 0">
      Welcome to Your Health Dashboard
      </h2>
      <p style="color:#557087">
      Upload a PDF medical report to view extracted text
      and the upgraded analysis dashboard.
      </p>
    </div>
    """, unsafe_allow_html=True)

# ================= FOOTER =================
st.divider()

st.markdown("""
<div class="footer">
✨ TRIVORA 2026 | AI Medical Report Summarizer<br>
Designed for educational purposes • Not a substitute for professional medical care
</div>
""", unsafe_allow_html=True)
