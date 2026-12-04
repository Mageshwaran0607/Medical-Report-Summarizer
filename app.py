import streamlit as st
import pandas as pd
import pymupdf
import re
from google import genai

# =====================================================
# PAGE CONFIG
# =====================================================
st.set_page_config(
    page_title="AI Medical Report Summarizer",
    page_icon="🩺",
    layout="wide"
)

# =====================================================
# CUSTOM CSS
# =====================================================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #eef7ff, #f8fcff);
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

.status-normal {
    background-color: #dcfce7;
    color: #166534;
    padding: 6px 12px;
    border-radius: 8px;
    font-weight: bold;
}

.status-high {
    background-color: #fee2e2;
    color: #991b1b;
    padding: 6px 12px;
    border-radius: 8px;
    font-weight: bold;
}

.status-low {
    background-color: #ffedd5;
    color: #9a3412;
    padding: 6px 12px;
    border-radius: 8px;
    font-weight: bold;
}

.status-unavailable {
    background-color: #e5e7eb;
    color: #374151;
    padding: 6px 12px;
    border-radius: 8px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# HEADER
# =====================================================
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
    "medical diagnosis or treatment advice. Results must be reviewed "
    "by a qualified healthcare professional."
)

# =====================================================
# LANGUAGE
# =====================================================
language = st.selectbox(
    "🌐 Choose Summary Language",
    ["English", "Tamil"]
)

# =====================================================
# PARAMETER ALIASES
# =====================================================
PARAMETER_ALIASES = {
    "Hemoglobin": [
        "hemoglobin", "haemoglobin", "hb"
    ],
    "Red Blood Cell Count": [
        "rbc", "red blood cell count", "erythrocyte count"
    ],
    "Total Leukocyte Count": [
        "total leukocyte count", "total leucocyte count",
        "tlc", "wbc", "white blood cell count"
    ],
    "Platelet Count": [
        "platelet count", "platelets", "plt"
    ],
    "Hematocrit": [
        "hematocrit", "haematocrit", "pcv"
    ],
    "MCV": [
        "mcv", "mean corpuscular volume"
    ],
    "MCH": [
        "mch", "mean corpuscular hemoglobin",
        "mean corpuscular haemoglobin"
    ],
    "MCHC": [
        "mchc", "mean corpuscular hemoglobin concentration",
        "mean corpuscular haemoglobin concentration"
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

# =====================================================
# REFERENCE RANGE EXTRACTION
# =====================================================
def extract_reference_range(line):

    range_pattern = (
        r"(-?\d+(?:\.\d+)?)\s*"
        r"(?:-|–|—|to)\s*"
        r"(-?\d+(?:\.\d+)?)"
    )

    match = re.search(range_pattern, line, re.IGNORECASE)

    if match:
        low = float(match.group(1))
        high = float(match.group(2))

        if low <= high:
            return low, high

    return None, None


# =====================================================
# PARAMETER EXTRACTION
# =====================================================
def extract_parameters(report_text):

    extracted_data = []

    lines = report_text.splitlines()

    for line in lines:

        clean_line = line.strip()

        if not clean_line:
            continue

        lower_line = clean_line.lower()

        for parameter, aliases in PARAMETER_ALIASES.items():

            matched_alias = None

            for alias in aliases:

                pattern = r"\b" + re.escape(alias) + r"\b"

                if re.search(pattern, lower_line):
                    matched_alias = alias
                    break

            if matched_alias is None:
                continue

            # Extract range from this line
            low, high = extract_reference_range(clean_line)

            # Remove parameter name from line
            result_text = re.sub(
                r"\b" + re.escape(matched_alias) + r"\b",
                "",
                clean_line,
                flags=re.IGNORECASE
            )

            # Find numerical values
            numbers = re.findall(
                r"-?\d+(?:\.\d+)?",
                result_text
            )

            if not numbers:
                continue

            # First numeric value assumed to be result
            result_value = float(numbers[0])

            # Skip duplicate parameters
            if any(
                item["Parameter"] == parameter
                for item in extracted_data
            ):
                continue

            extracted_data.append({
                "Parameter": parameter,
                "Result": result_value,
                "Unit": "",
                "Reference Low": low,
                "Reference High": high
            })

            break

    return extracted_data


# =====================================================
# STATUS CLASSIFICATION
# =====================================================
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


# =====================================================
# STATUS COLORS
# =====================================================
def color_status(value):

    if value == "NORMAL":
        return "background-color: #dcfce7; color: #166534"

    elif value == "HIGH":
        return "background-color: #fee2e2; color: #991b1b"

    elif value == "LOW":
        return "background-color: #ffedd5; color: #9a3412"

    else:
        return "background-color: #e5e7eb; color: #374151"


# =====================================================
# UPLOAD REPORT
# =====================================================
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

        st.success("✅ Medical report uploaded successfully!")

        # =====================================================
        # EXTRACTED TEXT
        # =====================================================
        st.markdown("### 📑 Extracted Report Text")

        with st.expander("View extracted PDF text"):

            st.text_area(
                "Report Information",
                report_text,
                height=250
            )

        st.markdown("---")

        # =====================================================
        # DASHBOARD
        # =====================================================
        st.markdown("## 📊 CBC Analysis Dashboard")

        extracted_data = extract_parameters(report_text)

        if not extracted_data:

            st.warning(
                "No CBC parameters were detected automatically. "
                "Your PDF may be scanned or formatted differently. "
                "Check the extracted text or enter the parameters manually."
            )

        # =====================================================
        # DATA EDITOR
        # =====================================================
        st.markdown("### 🧪 Report Parameters")

        if extracted_data:

            df = pd.DataFrame(extracted_data)

        else:

            df = pd.DataFrame({
                "Parameter": ["Hemoglobin"],
                "Result": [None],
                "Unit": [""],
                "Reference Low": [None],
                "Reference High": [None]
            })

        st.caption(
            "Review the extracted values. Correct any errors and enter "
            "reference ranges from your laboratory report when missing."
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
                    format="%.2f"
                ),
                "Unit": st.column_config.TextColumn(
                    "Unit"
                ),
                "Reference Low": st.column_config.NumberColumn(
                    "Reference Low",
                    format="%.2f"
                ),
                "Reference High": st.column_config.NumberColumn(
                    "Reference High",
                    format="%.2f"
                )
            }
        )

        # =====================================================
        # CLASSIFICATION
        # =====================================================
        edited_df["Status"] = edited_df.apply(
            lambda row: classify_status(
                row["Result"],
                row["Reference Low"],
                row["Reference High"]
            ),
            axis=1
        )

        # =====================================================
        # METRICS
        # =====================================================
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

        # =====================================================
        # STATUS TABLE
        # =====================================================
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
            "⚠️ HIGH, LOW, and NORMAL are calculated only from the "
            "reference ranges entered or extracted. Incorrect extraction "
            "or ranges can produce incorrect classifications."
        )

        # =====================================================
        # REPORT SUMMARY
        # =====================================================
        st.markdown("## 📝 Report Summary")

        if language == "English":

            summary = f"""
# Medical Report Summary

Total parameters: {len(edited_df)}

Normal parameters: {normal_count}

High parameters: {high_count}

Low parameters: {low_count}

Parameters with unavailable reference ranges: {unavailable_count}

This summary is based on the values and reference ranges
extracted from or entered for the uploaded report.

This application is an educational prototype.
It does not provide medical diagnosis or treatment advice.

Please consult a qualified healthcare professional
for interpretation.
"""

        else:

            summary = f"""
# மருத்துவ அறிக்கை சுருக்கம்

மொத்த அளவுருக்கள்: {len(edited_df)}

சாதாரண அளவுருக்கள்: {normal_count}

அதிகமான அளவுருக்கள்: {high_count}

குறைவான அளவுருக்கள்: {low_count}

குறிப்பு வரம்பு கிடைக்காத அளவுருக்கள்: {unavailable_count}

இந்த சுருக்கம் பதிவேற்றப்பட்ட அறிக்கையிலிருந்து
எடுக்கப்பட்ட அல்லது உள்ளிடப்பட்ட மதிப்புகள் மற்றும்
குறிப்பு வரம்புகளை அடிப்படையாகக் கொண்டது.

இது கல்வி நோக்கத்திற்கான செயலி.
மருத்துவ நோயறிதல் அல்லது சிகிச்சை ஆலோசனை வழங்காது.

விளக்கத்திற்கு தகுதியான மருத்துவரை அணுகவும்.
"""

        st.markdown(summary)

        # =====================================================
        # GEMINI AI EXPLANATION
        # =====================================================
        st.markdown("---")

        st.markdown("## 🧠 AI Explanation")

        st.caption(
            "Gemini can explain report values in simple language. "
            "This is educational, not a diagnosis."
        )

        if st.button(
            "✨ Explain Report with Gemini AI",
            use_container_width=True
        ):

            try:

                api_key = st.secrets.get(
                    "GEMINI_API_KEY",
                    ""
                )

                if not api_key:

                    st.error(
                        "Gemini API key missing. Add GEMINI_API_KEY "
                        "in Streamlit Manage app → Settings → Secrets."
                    )

                else:

                    client = genai.Client(
                        api_key=api_key
                    )

                    prompt = f"""
You are an educational medical report explanation assistant.

Explain the following CBC report in simple {language}.

Rules:
- Do not diagnose diseases.
- Do not prescribe medicines or dosages.
- Explain what each parameter generally measures.
- Identify HIGH, LOW, and NORMAL based only on the supplied status.
- Explain that laboratory ranges can differ.
- Mention when a doctor should review the report.
- Do not invent missing values or reference ranges.
- Do not claim certainty.

Report data:

{display_df.to_string(index=False)}

Provide a clear, organized explanation.
"""

                    with st.spinner(
                        "Gemini is analyzing the report..."
                    ):

                        response = client.models.generate_content(
                            model="gemini-2.5-flash",
                            contents=prompt
                        )

                    st.markdown("### 💡 AI Explanation")

                    st.markdown(response.text)

            except Exception as e:

                st.error(
                    f"Gemini analysis failed: {str(e)}"
                )

        # =====================================================
        # DOWNLOAD
        # =====================================================
        st.markdown("---")

        st.download_button(
            label="⬇️ Download Report Summary",
            data=summary + "\n\n" + display_df.to_string(index=False),
            file_name="Medical_Report_Summary.txt",
            mime="text/plain"
        )

        st.success("✨ Your medical report dashboard is ready!")

    except Exception as e:

        st.error(
            f"Error processing PDF: {str(e)}"
        )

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
        Upload a PDF medical report to extract parameters,
        view reference ranges, and calculate HIGH / LOW / NORMAL status.
        </p>
    </div>
    """, unsafe_allow_html=True)

# =====================================================
# FOOTER
# =====================================================
st.markdown("""
<div class="footer">
    🩺 TRIVORA 2026 | AI Medical Report Summarizer<br>
    Designed for educational purposes
</div>
""", unsafe_allow_html=True)
