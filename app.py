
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
    color: #19324b;
}
.block-container {
    max-width: 1450px;
    padding-top: 1.35rem;
    padding-bottom: 2rem;
}
.main-title {
    text-align: center;
    padding: 22px 10px 26px;
}
.main-title h1 {
    color: #075b83;
    font-size: 2.5rem;
    font-weight: 850;
}
.main-title p {
    color: #526b80;
    font-size: 1.05rem;
}
.section-heading {
    color: #103d63;
    font-size: 1.55rem;
    font-weight: 800;
    margin: 22px 0 12px;
}
div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #dceaf5;
    padding: 17px 18px;
    border-radius: 17px;
    box-shadow: 0 5px 18px rgba(20,70,110,.06);
}
.summary-banner {
    background: linear-gradient(120deg,#073b66,#087e8b);
    color: white;
    padding: 22px 25px;
    border-radius: 18px;
    margin: 8px 0 15px;
}
.summary-banner h2 {
    color: white !important;
}
.info-card {
    background: white;
    border: 1px solid #dceaf5;
    border-radius: 16px;
    padding: 17px 20px;
    margin: 10px 0;
}
div[data-testid="stFileUploader"] section {
    background: white;
    border: 2px dashed #a9cce3;
    border-radius: 16px;
}
.stButton button, .stDownloadButton button {
    border-radius: 12px;
    font-weight: 700;
}
.footer {
    text-align: center;
    color: #71869a;
    padding: 15px;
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
    "🔒 Educational prototype only. This application does not provide "
    "medical diagnosis or treatment advice."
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

# ================= PDF TEXT EXTRACTION =================
def pdf_extract(file):
    with fitz.open(stream=file.getvalue(), filetype="pdf") as doc:
        pages = len(doc)
        text = "\n".join(
            page.get_text("text") for page in doc
        ).strip()

    return text, pages


# ================= RANGE EXTRACTION =================
def extract_reference_range(text):
    """
    Extract common numeric reference intervals.
    If no reliable interval is detected, return UNKNOWN.
    """

    text = text.replace("−", "-").replace("–", "-").replace("—", "-")

    # Example: 4.0 - 10.0, 12-16, 0.5-1.5
    range_pattern = re.search(
        r"(?<!\d)([-+]?\d+(?:\.\d+)?)\s*-\s*"
        r"([-+]?\d+(?:\.\d+)?)(?!\d)",
        text
    )

    if range_pattern:
        low = float(range_pattern.group(1))
        high = float(range_pattern.group(2))

        if low <= high:
            return low, high, f"{low:g} - {high:g}"

    # Example: < 5.0 or <= 5.0
    less_pattern = re.search(
        r"(?:<|<=|≤)\s*([-+]?\d+(?:\.\d+)?)",
        text
    )

    if less_pattern:
        high = float(less_pattern.group(1))
        return None, high, f"Below {high:g}"

    # Example: > 10 or >= 10
    greater_pattern = re.search(
        r"(?:>|>=|≥)\s*([-+]?\d+(?:\.\d+)?)",
        text
    )

    if greater_pattern:
        low = float(greater_pattern.group(1))
        return low, None, f"Above {low:g}"

    return None, None, "UNKNOWN"


# ================= BASIC REPORT PARSER =================
def basic_parse(text):
    entries = []

    for raw in text.splitlines():
        line = re.sub(r"\s+", " ", raw).strip()

        if not line:
            continue

        match = re.search(
            r"(?<![A-Za-z])([-+]?\d+(?:\.\d+)?)",
            line
        )

        if not match:
            continue

        label = line[:match.start()].strip(" :-|")
        rest = line[match.end():].strip(" :-|")

        if len(label) < 2 or sum(ch.isalpha() for ch in label) < 2:
            continue

        if re.search(
            r"\b(date|page|phone|patient|report no|invoice|registration id)\b",
            label,
            re.I
        ):
            continue

        result_value = match.group(1)

        low, high, reference_range = extract_reference_range(rest)

        entries.append({
            "Parameter": label,
            "Result": result_value,
            "Unit / Reference text": rest[:100],
            "Reference Range": reference_range,
            "Low Limit": low,
            "High Limit": high
        })

    # Remove duplicate rows
    deduplicated = []
    seen = set()

    for row in entries:
        key = (
            row["Parameter"].lower(),
            row["Result"]
        )

        if key not in seen:
            seen.add(key)
            deduplicated.append(row)

    return deduplicated[:100]


# ================= CLASSIFICATION =================
def classify_result(result, low, high):
    try:
        value = float(result)
    except (ValueError, TypeError):
        return "UNKNOWN"

    if low is None and high is None:
        return "UNKNOWN"

    if low is not None and value < low:
        return "LOW"

    if high is not None and value > high:
        return "HIGH"

    return "NORMAL"


def status_color(status):
    colors = {
        "HIGH": "#fee2e2",
        "LOW": "#dbeafe",
        "NORMAL": "#dcfce7",
        "UNKNOWN": "#f3f4f6"
    }

    return colors.get(status, "#f3f4f6")


def style_status_table(df):
    def color_row(row):
        status = row["Status"]

        if status == "HIGH":
            color = "background-color: #fee2e2; color: #991b1b;"
        elif status == "LOW":
            color = "background-color: #dbeafe; color: #1e40af;"
        elif status == "NORMAL":
            color = "background-color: #dcfce7; color: #166534;"
        else:
            color = "background-color: #f3f4f6; color: #374151;"

        return [color if column == "Status" else "" for column in row.index]

    return df.style.apply(color_row, axis=1)


# ================= MAIN APP =================
if uploaded_pdf:

    try:
        extracted_text, page_count = pdf_extract(uploaded_pdf)

        st.success(
            f"✅ Medical report uploaded successfully! | {uploaded_pdf.name}"
        )

        with st.expander("🔎 View Extracted Report Text"):
            if extracted_text:
                st.text_area(
                    "Extracted PDF text",
                    extracted_text[:20000],
                    height=260,
                    disabled=True
                )
            else:
                st.warning(
                    "No selectable text found. This may be a scanned PDF. "
                    "OCR is not included in this version."
                )

        # ================= DASHBOARD =================
        st.markdown(
            '<div class="section-heading">📊 Medical Analysis Dashboard</div>',
            unsafe_allow_html=True
        )

        parsed = basic_parse(extracted_text)

        c1, c2, c3 = st.columns(3)

        c1.metric("📑 PDF Pages", page_count)
        c2.metric("🔤 Text Characters", f"{len(extracted_text):,}")
        c3.metric("🧪 Detected Rows", len(parsed))

        # ================= EDITABLE REFERENCE RANGES =================
        st.markdown(
            '<div class="section-heading">🧬 Report Parameters</div>',
            unsafe_allow_html=True
        )

        st.caption(
            "Review the extracted values and reference ranges. "
            "You can correct the reference range if it was extracted incorrectly."
        )

        if parsed:

            initial_df = pd.DataFrame(parsed)

            editable_columns = [
                "Parameter",
                "Result",
                "Unit / Reference text",
                "Reference Range"
            ]

            editable_df = st.data_editor(
                initial_df[editable_columns],
                use_container_width=True,
                hide_index=True,
                num_rows="fixed",
                column_config={
                    "Parameter": st.column_config.TextColumn(
                        "Test Parameter",
                        disabled=True
                    ),
                    "Result": st.column_config.TextColumn(
                        "Result",
                        disabled=True
                    ),
                    "Unit / Reference text": st.column_config.TextColumn(
                        "Unit / Original Text",
                        disabled=True
                    ),
                    "Reference Range": st.column_config.TextColumn(
                        "Reference Range (Editable)"
                    )
                },
                key="editable_report_table"
            )

            # Recalculate based on user-reviewed ranges
            final_rows = []

            for _, row in editable_df.iterrows():

                low, high, display_range = extract_reference_range(
                    str(row["Reference Range"])
                )

                status = classify_result(
                    row["Result"],
                    low,
                    high
                )

                final_rows.append({
                    "Parameter": row["Parameter"],
                    "Result": row["Result"],
                    "Unit / Reference text": row["Unit / Reference text"],
                    "Reference Range": display_range,
                    "Status": status
                })

            final_df = pd.DataFrame(final_rows)

            # ================= STATUS SUMMARY =================
            st.markdown(
                '<div class="section-heading">🚦 Result Status Overview</div>',
                unsafe_allow_html=True
            )

            high_count = int((final_df["Status"] == "HIGH").sum())
            low_count = int((final_df["Status"] == "LOW").sum())
            normal_count = int((final_df["Status"] == "NORMAL").sum())
            unknown_count = int((final_df["Status"] == "UNKNOWN").sum())

            m1, m2, m3, m4 = st.columns(4)

            m1.metric("🔴 HIGH", high_count)
            m2.metric("🔵 LOW", low_count)
            m3.metric("🟢 NORMAL", normal_count)
            m4.metric("⚪ UNKNOWN", unknown_count)

            # ================= COLOR-CODED TABLE =================
            st.markdown(
                '<div class="section-heading">📋 Detailed Results</div>',
                unsafe_allow_html=True
            )

            st.dataframe(
                style_status_table(final_df),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Status is calculated only from the reference ranges available "
                "or manually entered. Verify all values with the original report."
            )

            # ================= CHART =================
            st.markdown(
                '<div class="section-heading">📈 Result Visualization</div>',
                unsafe_allow_html=True
            )

            chart_df = final_df.copy()

            chart_df["Numeric Result"] = pd.to_numeric(
                chart_df["Result"],
                errors="coerce"
            )

            chart_df = chart_df.dropna(subset=["Numeric Result"])

            if not chart_df.empty:
                st.bar_chart(
                    chart_df.set_index("Parameter")["Numeric Result"]
                )
            else:
                st.info("No numeric results are available for charting.")

            # ================= REPORT SUMMARY =================
            st.markdown(
                '<div class="section-heading">📝 Report Summary</div>',
                unsafe_allow_html=True
            )

            st.markdown("""
            <div class="summary-banner">
                <h2>🧾 Uploaded Report Overview</h2>
                <p>Extracted values and reference range review</p>
            </div>
            """, unsafe_allow_html=True)

            s1, s2, s3, s4 = st.columns(4)

            s1.metric("Detected Parameters", len(final_df))
            s2.metric("PDF Pages", page_count)
            s3.metric("Text Characters", f"{len(extracted_text):,}")
            s4.metric("Language", language)

            st.markdown("""
            <div class="info-card">
                <h4 style="color:#0b6390">🔍 Important Interpretation Note</h4>
                <p style="color:#557087">
                HIGH, LOW, and NORMAL labels are comparisons against reference
                ranges. They do not diagnose a disease. Clinical interpretation
                depends on symptoms, age, medical history, and other factors.
                </p>
            </div>
            """, unsafe_allow_html=True)

            # ================= GEMINI AI EXPLANATION =================
            st.markdown(
                '<div class="section-heading">🧠 AI Explanation</div>',
                unsafe_allow_html=True
            )

            st.caption(
                "Gemini can explain the report in simple language. "
                "This is educational and not a diagnosis."
            )

            if st.button(
                "✨ Explain report with Gemini AI",
                type="primary",
                use_container_width=True
            ):

                api_key = st.secrets.get("GEMINI_API_KEY", "")

                if not api_key:
                    st.error(
                        'Gemini API key missing. Add GEMINI_API_KEY in '
                        'Streamlit Manage app → Settings → Secrets.'
                    )

                elif not extracted_text:
                    st.error("No text was extracted from the PDF.")

                else:

                    status_summary = final_df.to_string(index=False)

                    prompt = f"""
Explain this medical report in simple {language}.

Educational purpose only.

Do NOT:
- Diagnose diseases.
- Prescribe medicines or dosage.
- Invent reference ranges.
- Claim that a HIGH or LOW value confirms a disease.

Explain:
1. Plain-language report overview.
2. What HIGH, LOW, NORMAL, and UNKNOWN mean in this table.
3. Results the patient may discuss with a clinician.
4. Possible general explanations, not diagnoses.
5. Questions to ask a doctor.
6. General safe next steps.

Use only the information provided.

REPORT TEXT:
{extracted_text[:18000]}

REVIEWED RESULT TABLE:
{status_summary}
"""

                    try:
                        client = genai.Client(api_key=api_key)

                        with st.spinner(
                            "Gemini is preparing the explanation..."
                        ):
                            response = client.models.generate_content(
                                model="gemini-2.5-flash",
                                contents=prompt
                            )

                        answer = response.text or "No explanation returned."

                        st.session_state["report_ai_explanation"] = answer

                    except Exception as err:
                        st.error(f"Gemini analysis failed: {err}")

            if st.session_state.get("report_ai_explanation"):

                st.markdown(
                    '<div class="info-card"><h4 style="color:#0b6390">'
                    '📘 AI Report Explanation</h4></div>',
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

            # ================= MEDICINE INFORMATION =================
            st.markdown(
                '<div class="section-heading">'
                '💊 High / Low Results — Medicine Information'
                '</div>',
                unsafe_allow_html=True
            )

            st.markdown("""
            <div class="info-card">
                <h4 style="color:#b45309">👨‍⚕️ Doctor Review Required</h4>
                <p style="color:#557087">
                A HIGH or LOW result alone does not identify a disease or
                determine the correct medicine. Treatment depends on the cause,
                symptoms, medical history, and clinician assessment.
                </p>
                <p style="color:#557087">
                This application does not recommend specific medicines or doses.
                </p>
                <b>Discuss with your clinician:</b>
                <ul>
                    <li>What could explain this result?</li>
                    <li>Should the test be repeated?</li>
                    <li>Are additional tests needed?</li>
                    <li>Is any treatment appropriate?</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

            # ================= DOWNLOAD REPORT =================
            report_text = f"""
AI MEDICAL REPORT SUMMARIZER
Report File: {uploaded_pdf.name}
PDF Pages: {page_count}
Language: {language}

RESULTS TABLE:
{final_df.to_string(index=False)}

HIGH: {high_count}
LOW: {low_count}
NORMAL: {normal_count}
UNKNOWN: {unknown_count}

IMPORTANT:
This is an educational prototype, not a diagnosis or prescription.
Verify results and reference ranges against the original report.
Consult a qualified healthcare professional.
"""

            st.download_button(
                "📥 Download Report Summary",
                report_text,
                file_name="Medical_Report_Summary.txt",
                mime="text/plain",
                use_container_width=True
            )

        else:
            st.warning(
                "No numeric parameter rows were detected. "
                "Check the extracted text above."
            )

    except Exception as e:
        st.error(f"Could not process this PDF: {e}")

else:

    st.markdown("""
    <div class="info-card" style="text-align:center;padding:28px">
        <div style="font-size:3rem">👨‍⚕️</div>
        <h2 style="color:#0b6390">Welcome to Your Health Dashboard</h2>
        <p style="color:#557087">
        Upload a PDF medical report to view extracted values,
        HIGH / LOW / NORMAL statuses, charts, and explanations.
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
