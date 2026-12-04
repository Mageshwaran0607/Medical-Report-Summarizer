
import streamlit as st
import pandas as pd
import pymupdf
import re

# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="AI Medical Report Summarizer",
    page_icon="🩺",
    layout="wide"
)

# =========================================================
# CUSTOM CSS
# =========================================================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #eef7ff, #ffffff);
}

.main-title {
    font-size: 40px;
    font-weight: 800;
    color: #075985;
    text-align: center;
}

.sub-title {
    font-size: 18px;
    color: #475569;
    text-align: center;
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

# =========================================================
# HEADER
# =========================================================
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
    "Educational prototype only. This application does not provide "
    "medical diagnosis or treatment advice. Always verify extracted "
    "values and reference ranges against the original laboratory report."
)

# =========================================================
# LANGUAGE
# =========================================================
language = st.selectbox(
    "🌐 Choose Summary Language",
    ["English", "Tamil"]
)

# =========================================================
# PARAMETER ALIASES
# =========================================================
PARAMETER_ALIASES = {
    "Hemoglobin": [
        "hemoglobin", "haemoglobin", "hb"
    ],
    "Red Blood Cell Count": [
        "red blood cell count", "rbc count", "rbc"
    ],
    "Total Leukocyte Count": [
        "total leukocyte count", "total leucocyte count",
        "total wbc count", "wbc count", "tlc"
    ],
    "Platelet Count": [
        "platelet count", "platelets", "plt"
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

# =========================================================
# EXTRACT REFERENCE RANGE
# =========================================================
def extract_reference_range(line):
    """
    Extract a reference range such as:
    12.0 - 16.0
    4.0-10.0
    150 - 450
    """

    range_pattern = (
        r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)"
    )

    matches = re.findall(range_pattern, line)

    if matches:
        low, high = matches[-1]

        try:
            low = float(low)
            high = float(high)

            if low <= high:
                return low, high

        except ValueError:
            pass

    return None, None

# =========================================================
# EXTRACT PARAMETERS
# =========================================================
def extract_parameters(report_text):
    extracted_data = []

    lines = report_text.splitlines()

    for line in lines:

        clean_line = line.strip()

        if not clean_line:
            continue

        lower_line = clean_line.lower()

        parameter_found = None

        # Identify known CBC parameter
        for parameter, aliases in PARAMETER_ALIASES.items():

            for alias in aliases:

                pattern = r"\b" + re.escape(alias) + r"\b"

                if re.search(pattern, lower_line):

                    parameter_found = parameter
                    break

            if parameter_found:
                break

        if not parameter_found:
            continue

        # Extract numeric values
        numbers = re.findall(
            r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?",
            clean_line
        )

        if not numbers:
            continue

        # Extract range
        low, high = extract_reference_range(clean_line)

        # Remove range values from result candidates
        result = None

        try:

            numeric_values = [float(n) for n in numbers]

            if low is not None and high is not None:

                range_values = [low, high]

                remaining_values = []

                for value in numeric_values:

                    if value in range_values:
                        range_values.remove(value)
                    else:
                        remaining_values.append(value)

                if remaining_values:
                    result = remaining_values[0]

            else:

                # Use the first numeric value as result
                result = numeric_values[0]

        except (ValueError, IndexError):
            continue

        if result is None:
            continue

        # Extract unit text approximately
        unit = ""

        unit_match = re.search(
            r"(g/dL|g/L|mg/dL|mmol/L|10\^?\d*/L|"
            r"x10\^?\d*/L|cells/µL|cells/uL|fL|pg|%)",
            clean_line,
            re.IGNORECASE
        )

        if unit_match:
            unit = unit_match.group(0)

        extracted_data.append({
            "Parameter": parameter_found,
            "Result": result,
            "Unit": unit,
            "Reference Low": low,
            "Reference High": high
        })

    # Remove duplicate parameters
    df = pd.DataFrame(extracted_data)

    if not df.empty:
        df = df.drop_duplicates(
            subset=["Parameter"],
            keep="first"
        )

    return df

# =========================================================
# CLASSIFY STATUS
# =========================================================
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

# =========================================================
# COLOR STATUS
# =========================================================
def color_status(value):

    if value == "NORMAL":
        return "background-color: #dcfce7; color: #166534"

    elif value == "HIGH":
        return "background-color: #fee2e2; color: #991b1b"

    elif value == "LOW":
        return "background-color: #ffedd5; color: #9a3412"

    else:
        return "background-color: #e5e7eb; color: #374151"

# =========================================================
# UPLOAD SECTION
# =========================================================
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
            report_text += page.get_text() + "\n"

        page_count = len(document)

        st.success("✅ Medical report uploaded successfully!")

        # =================================================
        # EXTRACTED TEXT
        # =================================================
        st.markdown("### 📑 Extracted Report Text")

        with st.expander("View extracted PDF text"):

            st.text_area(
                "Report Information",
                report_text,
                height=250
            )

        # =================================================
        # DASHBOARD
        # =================================================
        st.markdown("---")
        st.markdown("## 📊 CBC Analysis Dashboard")

        df = extract_parameters(report_text)

        if df.empty:

            st.warning(
                "No CBC parameters were detected automatically. "
                "Your PDF may be scanned or formatted differently. "
                "Check the extracted text or enter the parameters manually."
            )

            df = pd.DataFrame([{
                "Parameter": "Hemoglobin",
                "Result": None,
                "Unit": "",
                "Reference Low": None,
                "Reference High": None
            }])

        # =================================================
        # MANUAL EDITING
        # =================================================
        st.markdown("### 🧪 Report Parameters")

        st.write(
            "Review the extracted values. Correct any errors and "
            "enter reference ranges from your laboratory report when missing."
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

        # =================================================
        # STATUS CALCULATION
        # =================================================
        edited_df["Status"] = edited_df.apply(
            lambda row: classify_status(
                row["Result"],
                row["Reference Low"],
                row["Reference High"]
            ),
            axis=1
        )

        # =================================================
        # METRICS
        # =================================================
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

        # =================================================
        # FINAL RESULTS
        # =================================================
        st.markdown("## 📋 Final Report Results")

        final_df = edited_df[
            [
                "Parameter",
                "Result",
                "Unit",
                "Reference Low",
                "Reference High",
                "Status"
            ]
        ].copy()

        final_df["Reference Range"] = final_df.apply(
            lambda row:
            f"{row['Reference Low']} - {row['Reference High']}"
            if pd.notna(row["Reference Low"])
            and pd.notna(row["Reference High"])
            else "Not available",
            axis=1
        )

        display_df = final_df[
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

        # =================================================
        # SUMMARY
        # =================================================
        st.markdown("## 📝 Report Summary")

        if language == "English":

            summary = f"""
AI MEDICAL REPORT SUMMARY

Total Parameters: {len(edited_df)}

Normal Parameters: {normal_count}

High Parameters: {high_count}

Low Parameters: {low_count}

Reference Range Unavailable: {unavailable_count}

Status is calculated by comparing each result against
the reference range entered or extracted from the report.

Please verify all values against the original laboratory report.

This application is an educational prototype.
It does not provide diagnosis or treatment advice.
Consult a qualified healthcare professional.
"""

        else:

            summary = f"""
AI மருத்துவ அறிக்கை சுருக்கம்

மொத்த அளவுருக்கள்: {len(edited_df)}

சாதாரண அளவுருக்கள்: {normal_count}

அதிகமான அளவுருக்கள்: {high_count}

குறைவான அளவுருக்கள்: {low_count}

குறிப்பு வரம்பு கிடைக்காதவை: {unavailable_count}

அறிக்கையில் உள்ள குறிப்பு வரம்புகளுடன் முடிவுகள் ஒப்பிடப்படுகின்றன.

அசல் ஆய்வக அறிக்கையுடன் அனைத்து மதிப்புகளையும் சரிபார்க்கவும்.

இது கல்வி நோக்கத்திற்கான செயலி.
மருத்துவ விளக்கம் மற்றும் ஆலோசனைக்கு மருத்துவரை அணுகவும்.
"""

        st.markdown(summary)

        # =================================================
        # DOWNLOAD
        # =================================================
        st.download_button(
            label="⬇️ Download Report Summary",
            data=summary + "\n\n" + display_df.to_string(index=False),
            file_name="Medical_Report_Summary.txt",
            mime="text/plain"
        )

        st.markdown("---")

        st.success("✨ Your medical report dashboard is ready!")

    except Exception as e:

        st.error(
            "Unable to process this PDF. Please check the file "
            "and try again."
        )

        st.error(str(e))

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
        Upload a PDF medical report to view extracted text,
        CBC parameters, and reference-range-based status.
        </p>
    </div>
    """, unsafe_allow_html=True)

# =========================================================
# FOOTER
# =========================================================
st.markdown("""
<div class="footer">
    🩺 TRIVORA 2026 | AI Medical Report Summarizer<br>
    Designed for educational purposes
</div>
""", unsafe_allow_html=True)
