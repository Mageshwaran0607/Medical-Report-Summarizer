
import streamlit as st
import pandas as pd
import pymupdf
import re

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
    "medical diagnosis or treatment advice. Always verify the extracted "
    "values and reference ranges with the original report."
)

# ---------------- LANGUAGE ----------------
language = st.selectbox(
    "🌐 Choose Summary Language",
    ["English", "Tamil"]
)

# ---------------- CBC PARAMETER ALIASES ----------------
PARAMETER_ALIASES = {
    "Hemoglobin": [
        "hemoglobin", "haemoglobin"
    ],
    "Red Blood Cell Count": [
        "red blood cell count", "erythrocyte count", "rbc count"
    ],
    "Total Leukocyte Count": [
        "total leukocyte count", "total leucocyte count",
        "total wbc count", "total white blood cell count", "tlc"
    ],
    "Platelet Count": [
        "platelet count", "platelets"
    ],
    "Hematocrit": [
        "hematocrit", "haematocrit", "packed cell volume", "pcv"
    ],
    "MCV": [
        "mean corpuscular volume", "mcv"
    ],
    "MCH": [
        "mean corpuscular hemoglobin", "mean corpuscular haemoglobin", "mch"
    ],
    "MCHC": [
        "mean corpuscular hemoglobin concentration",
        "mean corpuscular haemoglobin concentration", "mchc"
    ],
    "Neutrophils": [
        "neutrophils", "neutrophil"
    ],
    "Lymphocytes": [
        "lymphocytes", "lymphocyte"
    ],
    "Monocytes": [
        "monocytes", "monocyte"
    ],
    "Eosinophils": [
        "eosinophils", "eosinophil"
    ],
    "Basophils": [
        "basophils", "basophil"
    ]
}

# ---------------- EXTRACT REFERENCE RANGE ----------------
def extract_reference_range(line):

    patterns = [
        r"(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)",
        r"(\d+(?:\.\d+)?)\s+to\s+(\d+(?:\.\d+)?)",
        r"\[\s*(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)\s*\]"
    ]

    for pattern in patterns:

        match = re.search(pattern, line, re.IGNORECASE)

        if match:
            low = float(match.group(1))
            high = float(match.group(2))

            if low <= high:
                return low, high, match.span()

    return None, None, None

# ---------------- EXTRACT CBC PARAMETERS ----------------
def extract_parameters(report_text):

    extracted_data = []
    lines = report_text.splitlines()

    # Long aliases first to avoid matching short names too early
    aliases_sorted = []

    for parameter, aliases in PARAMETER_ALIASES.items():
        for alias in aliases:
            aliases_sorted.append((parameter, alias))

    aliases_sorted.sort(
        key=lambda item: len(item[1]),
        reverse=True
    )

    for line in lines:

        clean_line = line.strip()

        if not clean_line:
            continue

        matched_parameter = None
        matched_alias = None

        # Identify parameter
        for parameter, alias in aliases_sorted:

            pattern = r"\b" + re.escape(alias) + r"\b"

            if re.search(pattern, clean_line, re.IGNORECASE):
                matched_parameter = parameter
                matched_alias = alias
                break

        if matched_parameter is None:
            continue

        # Avoid duplicate parameter entries
        if any(
            row["Parameter"] == matched_parameter
            for row in extracted_data
        ):
            continue

        # Remove parameter name from line
        result_line = re.sub(
            r"\b" + re.escape(matched_alias) + r"\b",
            "",
            clean_line,
            count=1,
            flags=re.IGNORECASE
        )

        # Extract reference range
        low, high, range_span = extract_reference_range(result_line)

        # Remove range from text before detecting result
        if range_span:
            start, end = range_span
            result_line = (
                result_line[:start] + " " + result_line[end:]
            )

        # Extract remaining numeric values
        numbers = re.findall(
            r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?",
            result_line
        )

        if not numbers:
            continue

        try:
            result_value = float(numbers[0])
        except ValueError:
            continue

        # Extract unit approximately
        unit_pattern = (
            r"(g/dL|g/L|mg/dL|mmol/L|"
            r"10\^?\d*/L|10\^?\d*/µL|"
            r"x10\^?\d*/L|cells/µL|cells/uL|"
            r"fL|pg|%)"
        )

        unit_match = re.search(
            unit_pattern,
            clean_line,
            re.IGNORECASE
        )

        unit = unit_match.group(1) if unit_match else ""

        extracted_data.append({
            "Parameter": matched_parameter,
            "Result": result_value,
            "Unit": unit,
            "Reference Low": low,
            "Reference High": high
        })

    return pd.DataFrame(extracted_data)

# ---------------- CLASSIFY STATUS ----------------
def classify_status(result, low, high):

    if pd.isna(result) or pd.isna(low) or pd.isna(high):
        return "RANGE UNAVAILABLE"

    try:
        result = float(result)
        low = float(low)
        high = float(high)

        if result < low:
            return "LOW"

        elif result > high:
            return "HIGH"

        else:
            return "NORMAL"

    except (ValueError, TypeError):
        return "RANGE UNAVAILABLE"

# ---------------- STATUS COLORS ----------------
def color_status(value):

    if value == "NORMAL":
        return "background-color: #dcfce7; color: #166534"

    elif value == "HIGH":
        return "background-color: #fee2e2; color: #991b1b"

    elif value == "LOW":
        return "background-color: #ffedd5; color: #9a3412"

    else:
        return "background-color: #e5e7eb; color: #374151"

# ---------------- UPLOAD SECTION ----------------
st.markdown("## 📄 Upload Your Medical Report")

uploaded_file = st.file_uploader(
    "Upload your medical report in PDF format",
    type=["pdf"]
)

if uploaded_file is not None:

    try:

        document = pymupdf.open(
            stream=uploaded_file.getvalue(),
            filetype="pdf"
        )

        report_text = ""

        for page in document:
            report_text += page.get_text("text") + "\n"

        st.success("✅ Medical report uploaded successfully!")

        # ---------------- EXTRACTED TEXT ----------------
        st.markdown("### 📑 Extracted Report Text")

        with st.expander("View extracted PDF text"):

            st.text_area(
                "Report Information",
                report_text,
                height=250
            )

        st.markdown("---")

        # ---------------- CBC DASHBOARD ----------------
        st.markdown("## 📊 CBC Analysis Dashboard")

        df = extract_parameters(report_text)

        if df.empty:

            st.warning(
                "No CBC parameters were detected automatically. "
                "Your PDF may be scanned or formatted differently. "
                "Please enter the values and reference ranges manually."
            )

            df = pd.DataFrame({
                "Parameter": ["Hemoglobin"],
                "Result": [None],
                "Unit": [""],
                "Reference Low": [None],
                "Reference High": [None]
            })

        # ---------------- REPORT PARAMETERS ----------------
        st.markdown("### 🧪 Report Parameters")

        st.caption(
            "Review the detected values. You can edit the result, unit, "
            "and reference range to match your original laboratory report."
        )

        edited_df = st.data_editor(
            df,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "Parameter": st.column_config.TextColumn(
                    "Parameter",
                    required=True
                ),
                "Result": st.column_config.NumberColumn(
                    "Result",
                    format="%.3f"
                ),
                "Unit": st.column_config.TextColumn("Unit"),
                "Reference Low": st.column_config.NumberColumn(
                    "Reference Low",
                    format="%.3f"
                ),
                "Reference High": st.column_config.NumberColumn(
                    "Reference High",
                    format="%.3f"
                )
            }
        )

        # ---------------- STATUS CALCULATION ----------------
        edited_df["Status"] = edited_df.apply(
            lambda row: classify_status(
                row["Result"],
                row["Reference Low"],
                row["Reference High"]
            ),
            axis=1
        )

        # ---------------- METRICS ----------------
        normal_count = (
            edited_df["Status"] == "NORMAL"
        ).sum()

        high_count = (
            edited_df["Status"] == "HIGH"
        ).sum()

        low_count = (
            edited_df["Status"] == "LOW"
        ).sum()

        unavailable_count = (
            edited_df["Status"] == "RANGE UNAVAILABLE"
        ).sum()

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("🟢 Normal Parameters", normal_count)
        col2.metric("🔴 High Parameters", high_count)
        col3.metric("🟠 Low Parameters", low_count)
        col4.metric("⚪ Range Unavailable", unavailable_count)

        # ---------------- FINAL TABLE ----------------
        st.markdown("### 📋 Final Report Results")

        display_df = edited_df.copy()

        display_df["Reference Range"] = display_df.apply(
            lambda row:
            f"{row['Reference Low']} - {row['Reference High']}"
            if pd.notna(row["Reference Low"])
            and pd.notna(row["Reference High"])
            else "Range unavailable",
            axis=1
        )

        display_df = display_df[
            [
                "Parameter",
                "Result",
                "Unit",
                "Reference Range",
                "Status"
            ]
        ]

        styled_df = display_df.style.map(
            color_status,
            subset=["Status"]
        )

        st.dataframe(
            styled_df,
            use_container_width=True,
            hide_index=True
        )

        st.warning(
            "⚠️ Classification is based only on the reference ranges "
            "entered or detected. Verify all values against the original "
            "laboratory report. This is not a medical diagnosis."
        )

        # ---------------- SUMMARY ----------------
        st.markdown("## 📝 Report Summary")

        if language == "English":

            summary = f"""
### Medical Report Summary

- Total parameters: {len(edited_df)}
- Normal parameters: {normal_count}
- High parameters: {high_count}
- Low parameters: {low_count}
- Reference ranges unavailable: {unavailable_count}

Status is calculated by comparing each result with its reference range.

Please verify all values with the original laboratory report.
This application does not provide diagnosis or treatment advice.
Consult a qualified healthcare professional for interpretation.
"""

        else:

            summary = f"""
### மருத்துவ அறிக்கை சுருக்கம்

- மொத்த அளவுருக்கள்: {len(edited_df)}
- சாதாரண அளவுருக்கள்: {normal_count}
- அதிகமான அளவுருக்கள்: {high_count}
- குறைவான அளவுருக்கள்: {low_count}
- குறிப்பு வரம்பு கிடைக்காதவை: {unavailable_count}

ஒவ்வொரு மதிப்பும் அதன் குறிப்பு வரம்புடன் ஒப்பிடப்படுகிறது.

அசல் ஆய்வக அறிக்கையுடன் மதிப்புகளை சரிபார்க்கவும்.
மருத்துவ விளக்கத்திற்கு தகுதியான மருத்துவரை அணுகவும்.
"""

        st.markdown(summary)

        # ---------------- DOWNLOAD ----------------
        st.download_button(
            label="⬇️ Download Report Summary",
            data=summary + "\n\n" + display_df.to_string(index=False),
            file_name="Medical_Report_Summary.txt",
            mime="text/plain"
        )

        st.markdown("---")

        st.success("✨ Your medical report dashboard is ready!")

    except Exception as e:

        st.error(f"Unable to process PDF: {str(e)}")

else:

    st.markdown("""
    <div style="
        background-color: white;
        padding: 30px;
        border-radius: 20px;
        text-align: center;
        border: 1px solid #dbeafe;
    ">
        <h2 style="color:#0369a1;">
            👨‍⚕️ Welcome to Your Health Dashboard
        </h2>
        <p style="color:#475569;">
        Upload a PDF medical report to view extracted parameters,
        reference ranges, and HIGH / LOW / NORMAL status.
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
