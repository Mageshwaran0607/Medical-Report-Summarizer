
import streamlit as st
import fitz
import pandas as pd
import re
from google import genai

# ================= PAGE CONFIG =================
st.set_page_config(
    page_title="AI Medical Report Summarizer",
    page_icon="🩺",
    layout="wide"
)

# ================= DESIGN =================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg,#eff8ff,#f6fbff,#eaf8f4);
}
.block-container {
    max-width: 1450px;
    padding-top: 1.5rem;
}
h1, h2, h3 {
    color: #064b73;
}
div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #d6e8f4;
    padding: 18px;
    border-radius: 16px;
    box-shadow: 0 4px 12px #00000008;
}
.status-high {
    background: #fee2e2;
    color: #991b1b;
    padding: 5px 12px;
    border-radius: 8px;
    font-weight: bold;
}
.status-low {
    background: #dbeafe;
    color: #1e40af;
    padding: 5px 12px;
    border-radius: 8px;
    font-weight: bold;
}
.status-normal {
    background: #dcfce7;
    color: #166534;
    padding: 5px 12px;
    border-radius: 8px;
    font-weight: bold;
}
.status-unknown {
    background: #f3f4f6;
    color: #374151;
    padding: 5px 12px;
    border-radius: 8px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

st.title("🩺 AI Medical Report Summarizer")
st.caption("Understand your medical report in simple language.")

st.info(
    "Educational prototype only. It does not provide diagnosis "
    "or treatment advice."
)

language = st.selectbox(
    "🌐 Explanation Language",
    ["English", "Tamil"]
)

uploaded_pdf = st.file_uploader(
    "📄 Upload Medical Report (PDF)",
    type=["pdf"]
)

# ================= PDF TEXT EXTRACTION =================
def extract_pdf_text(pdf_file):
    doc = fitz.open(
        stream=pdf_file.getvalue(),
        filetype="pdf"
    )

    page_count = len(doc)
    text = "\n".join(page.get_text("text") for page in doc)

    doc.close()

    return text, page_count


# ================= REFERENCE RANGE PARSER =================
def extract_range(text):
    """
    Recognizes common ranges such as:
    4.0 - 10.0
    12-16
    < 5.0
    > 10.0

    Returns low, high, and readable range.
    """

    text = text.replace("−", "-")
    text = text.replace("–", "-")
    text = text.replace("—", "-")
    text = text.replace("≤", "<=")
    text = text.replace("≥", ">=")

    # Normal numeric interval
    interval = re.search(
        r"(?<![\d.])"
        r"([-+]?\d+(?:\.\d+)?)"
        r"\s*-\s*"
        r"([-+]?\d+(?:\.\d+)?)"
        r"(?![\d.])",
        text
    )

    if interval:
        low = float(interval.group(1))
        high = float(interval.group(2))

        if low <= high:
            return low, high, f"{low:g} - {high:g}", interval.span()

    # Upper limit
    less = re.search(
        r"(?:<=|<)\s*([-+]?\d+(?:\.\d+)?)",
        text
    )

    if less:
        high = float(less.group(1))
        return None, high, f"< {high:g}", less.span()

    # Lower limit
    greater = re.search(
        r"(?:>=|>)\s*([-+]?\d+(?:\.\d+)?)",
        text
    )

    if greater:
        low = float(greater.group(1))
        return low, None, f"> {low:g}", greater.span()

    return None, None, "UNKNOWN", None


# ================= ROW PARSER =================
def parse_lab_rows(text):
    rows = []

    for original_line in text.splitlines():

        line = re.sub(r"\s+", " ", original_line).strip()

        if len(line) < 3:
            continue

        # Ignore likely administrative data
        if re.search(
            r"patient name|registration id|address|phone|invoice|"
            r"report date|lab address|gst|working hours|license",
            line,
            re.I
        ):
            continue

        low, high, range_text, range_span = extract_range(line)

        if range_span is None:
            continue

        # Extract numeric values before the reference range.
        before_range = line[:range_span[0]]

        numbers = list(
            re.finditer(
                r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?",
                before_range
            )
        )

        if not numbers:
            continue

        # Common report structure:
        # Test name | Result | Unit | Reference Range
        result_match = numbers[-1]

        result_value = result_match.group(0)

        parameter = before_range[:result_match.start()].strip(
            " :-|"
        )

        unit_text = before_range[result_match.end():].strip(
            " :-|"
        )

        if len(parameter) < 2:
            continue

        if not re.search(r"[A-Za-z]", parameter):
            continue

        # Skip table header labels
        if re.search(
            r"parameter|reference range|normal range|result",
            parameter,
            re.I
        ):
            continue

        rows.append({
            "Parameter": parameter,
            "Result": result_value,
            "Unit": unit_text,
            "Reference Range": range_text,
            "Low Limit": low,
            "High Limit": high
        })

    # Deduplicate
    unique_rows = []
    seen = set()

    for row in rows:
        key = (
            row["Parameter"].lower(),
            row["Result"],
            row["Reference Range"]
        )

        if key not in seen:
            seen.add(key)
            unique_rows.append(row)

    return unique_rows


# ================= STATUS CLASSIFICATION =================
def classify(value, low, high):

    try:
        result = float(value)
    except (ValueError, TypeError):
        return "UNKNOWN"

    if low is None and high is None:
        return "UNKNOWN"

    if low is not None and result < low:
        return "LOW"

    if high is not None and result > high:
        return "HIGH"

    return "NORMAL"


def get_color(status):

    colors = {
        "HIGH": "#fee2e2",
        "LOW": "#dbeafe",
        "NORMAL": "#dcfce7",
        "UNKNOWN": "#f3f4f6"
    }

    return colors.get(status, "#f3f4f6")


# ================= MAIN APPLICATION =================
if uploaded_pdf:

    try:
        report_text, pages = extract_pdf_text(uploaded_pdf)

        st.success("✅ PDF uploaded successfully")

        with st.expander("View extracted PDF text"):
            st.text_area(
                "Extracted text",
                report_text,
                height=200
            )

        # ================= DASHBOARD =================
        st.header("📊 Medical Analysis Dashboard")

        parsed_rows = parse_lab_rows(report_text)

        col1, col2, col3 = st.columns(3)

        col1.metric("PDF Pages", pages)
        col2.metric("Text Characters", len(report_text))
        col3.metric("Detected Test Rows", len(parsed_rows))

        if parsed_rows:

            original_df = pd.DataFrame(parsed_rows)

            st.header("🧬 Report Parameters")

            st.warning(
                "Review the detected reference ranges. "
                "Incorrectly extracted ranges must be corrected manually."
            )

            editable_df = st.data_editor(
                original_df[
                    ["Parameter", "Result", "Unit", "Reference Range"]
                ],
                use_container_width=True,
                hide_index=True,
                num_rows="fixed",
                column_config={
                    "Parameter": st.column_config.TextColumn(
                        disabled=True
                    ),
                    "Result": st.column_config.TextColumn(
                        disabled=True
                    ),
                    "Unit": st.column_config.TextColumn(
                        disabled=True
                    ),
                    "Reference Range": st.column_config.TextColumn(
                        help="Edit the range using a format like 12 - 16"
                    )
                },
                key="lab_results_editor"
            )

            # ================= RECLASSIFY =================
            results = []

            for _, row in editable_df.iterrows():

                low, high, range_display, _ = extract_range(
                    str(row["Reference Range"])
                )

                status = classify(
                    row["Result"],
                    low,
                    high
                )

                results.append({
                    "Parameter": row["Parameter"],
                    "Result": row["Result"],
                    "Unit": row["Unit"],
                    "Reference Range": range_display,
                    "Status": status
                })

            final_df = pd.DataFrame(results)

            # ================= STATUS CARDS =================
            st.header("🚦 Result Status Overview")

            high_count = (final_df["Status"] == "HIGH").sum()
            low_count = (final_df["Status"] == "LOW").sum()
            normal_count = (final_df["Status"] == "NORMAL").sum()
            unknown_count = (final_df["Status"] == "UNKNOWN").sum()

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("🔴 HIGH", int(high_count))
            c2.metric("🔵 LOW", int(low_count))
            c3.metric("🟢 NORMAL", int(normal_count))
            c4.metric("⚪ UNKNOWN", int(unknown_count))

            # ================= STATUS TABLE =================
            st.header("📋 Detailed Medical Results")

            def color_status(value):

                if value == "HIGH":
                    return "background-color: #fee2e2; color: #991b1b; font-weight: bold"

                if value == "LOW":
                    return "background-color: #dbeafe; color: #1e40af; font-weight: bold"

                if value == "NORMAL":
                    return "background-color: #dcfce7; color: #166534; font-weight: bold"

                return "background-color: #f3f4f6; color: #374151; font-weight: bold"

            styled_df = final_df.style.map(
                color_status,
                subset=["Status"]
            )

            st.dataframe(
                styled_df,
                use_container_width=True,
                hide_index=True
            )

            st.markdown("""
            **Status guide**

            🔴 HIGH: Above the extracted reference range

            🔵 LOW: Below the extracted reference range

            🟢 NORMAL: Within the extracted reference range

            ⚪ UNKNOWN: Reference range not detected
            """)

            # ================= CHART =================
            st.header("📈 Test Result Chart")

            chart_df = final_df.copy()

            chart_df["Numeric Result"] = pd.to_numeric(
                chart_df["Result"],
                errors="coerce"
            )

            chart_df = chart_df.dropna(
                subset=["Numeric Result"]
            )

            if not chart_df.empty:

                st.bar_chart(
                    chart_df.set_index("Parameter")["Numeric Result"]
                )

            # ================= GEMINI EXPLANATION =================
            st.header("🧠 AI Explanation")

            st.caption(
                "Gemini provides educational explanations only."
            )

            if st.button(
                "✨ Explain report with Gemini AI",
                type="primary",
                use_container_width=True
            ):

                api_key = st.secrets.get(
                    "GEMINI_API_KEY",
                    ""
                )

                if not api_key:

                    st.error(
                        "Gemini API key missing. Add GEMINI_API_KEY "
                        "in Streamlit Settings → Secrets."
                    )

                else:

                    prompt = f"""
Explain this medical report in simple {language}.

This is for educational purposes only.

Do not diagnose diseases.
Do not prescribe medicines or dosage.
Do not invent reference ranges.
Explain abnormal results as possible topics to discuss with a clinician.

Report text:
{report_text[:15000]}

Extracted results:
{final_df.to_string(index=False)}

Explain:
1. General overview.
2. What HIGH, LOW, NORMAL and UNKNOWN mean.
3. What the abnormal results may generally relate to.
4. Questions to discuss with a doctor.
5. Safe next steps.
"""

                    try:

                        client = genai.Client(
                            api_key=api_key
                        )

                        with st.spinner(
                            "Gemini is explaining the report..."
                        ):

                            response = client.models.generate_content(
                                model="gemini-2.5-flash",
                                contents=prompt
                            )

                        st.session_state["ai_explanation"] = (
                            response.text or "No explanation returned."
                        )

                    except Exception as error:

                        st.error(
                            f"Gemini analysis failed: {error}"
                        )

            if st.session_state.get("ai_explanation"):

                st.subheader("📘 Report Explanation")

                st.markdown(
                    st.session_state["ai_explanation"]
                )

                st.download_button(
                    "⬇️ Download AI Explanation",
                    st.session_state["ai_explanation"],
                    file_name="AI_Report_Explanation.txt",
                    mime="text/plain"
                )

            # ================= MEDICINE INFORMATION =================
            st.header("💊 High / Low Results — Medicine Information")

            st.info(
                "A HIGH or LOW result does not automatically mean "
                "a disease or that medicine is required. Treatment "
                "must be decided by a qualified clinician."
            )

            st.markdown("""
            **Questions to ask your doctor:**

            - What could explain this result?
            - Should the test be repeated?
            - Are additional tests needed?
            - Is treatment appropriate?
            """)

            # ================= DOWNLOAD SUMMARY =================
            st.header("📥 Download Report Summary")

            summary = f"""
AI MEDICAL REPORT SUMMARIZER

File: {uploaded_pdf.name}
PDF pages: {pages}
Language: {language}

RESULTS:
{final_df.to_string(index=False)}

HIGH: {high_count}
LOW: {low_count}
NORMAL: {normal_count}
UNKNOWN: {unknown_count}

Educational prototype only.
Verify results and reference ranges against the original report.
Consult a qualified healthcare professional.
"""

            st.download_button(
                "📥 Download Medical Report Summary",
                summary,
                file_name="Medical_Report_Summary.txt",
                mime="text/plain",
                use_container_width=True
            )

        else:

            st.warning(
                "No reliable test rows with reference ranges were detected. "
                "This PDF may have a different layout or be scanned."
            )

    except Exception as error:

        st.error(f"PDF processing failed: {error}")

else:

    st.markdown("""
    ## 👨‍⚕️ Welcome to Your Health Dashboard

    Upload a medical report PDF to see:

    - Test parameters
    - HIGH / LOW / NORMAL / UNKNOWN status
    - Reference ranges
    - Result charts
    - Gemini AI explanation
    - Downloadable summary
    """)

st.divider()

st.caption(
    "TRIVORA 2026 | AI Medical Report Summarizer | "
    "Educational use only — not medical diagnosis or treatment."
)
