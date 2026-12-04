import streamlit as st
import fitz
import pandas as pd
import re
from google import genai

st.set_page_config(page_title="AI Medical Report Summarizer", page_icon="🩺", layout="wide")
st.markdown("""
<style>
.stApp{background:linear-gradient(135deg,#eff7ff,#f7fbff 55%,#eafaf5);color:#17324d}
.block-container{max-width:1400px;padding-top:1.5rem}
.hero{padding:28px;border-radius:22px;background:linear-gradient(120deg,#063b66,#07858b);color:white;box-shadow:0 10px 28px #174b6818}
.hero h1{color:white;margin:0;font-size:2.3rem}.hero p{color:#e1f7ff;margin:8px 0 0}
div[data-testid="stMetric"]{background:white;border:1px solid #dceaf5;padding:16px;border-radius:16px;box-shadow:0 5px 16px #174b6810}
div[data-testid="stExpander"]{border-radius:13px;border:1px solid #dceaf5}
.stButton button,.stDownloadButton button{border-radius:11px;font-weight:650}
</style>
""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>🩺 AI Medical Report Summarizer</h1><p>Understand your report in simple language • English & Tamil • TRIVORA 2026</p></div>',unsafe_allow_html=True)
st.info("Educational prototype only. It does not diagnose disease or prescribe medicine. Please discuss report findings with a qualified healthcare professional.")
st.caption("Privacy: report text is sent to Gemini only after you press Analyze. Avoid uploading personal identifiers.")
with st.sidebar:
    st.header("⚙️ Settings")
    language=st.selectbox("Explanation language",["English","Tamil"])
    model=st.selectbox("Gemini model",["gemini-2.5-flash","gemini-2.0-flash"])
    st.markdown("---")
    st.write("**Steps**\n1. Upload PDF\n2. Check extracted text\n3. Analyze with AI\n4. Discuss with your clinician")
def extract_text(file):
    with fitz.open(stream=file.getvalue(),filetype="pdf") as pdf:
        return "\n".join(page.get_text("text") for page in pdf).strip(),len(pdf)
def parse_rows(text):
    found=[]
    for raw in text.splitlines():
        line=re.sub(r"\s+"," ",raw).strip()
        m=re.search(r"(?<![A-Za-z])([-+]?\d+(?:\.\d+)?)",line)
        if not m: continue
        label=line[:m.start()].strip(" :-|"); details=line[m.end():].strip(" :-|")
        if len(label)<2 or len(label)>90 or sum(x.isalpha() for x in label)<2: continue
        if re.search(r"\b(date|page|patient|phone|report no|invoice)\b",label,re.I): continue
        found.append({"Parameter":label,"Result":m.group(1),"Other text / units / range":details[:120]})
    unique=[]; seen=set()
    for row in found:
        k=(row["Parameter"].lower(),row["Result"])
        if k not in seen: seen.add(k); unique.append(row)
    return unique[:100]
file=st.file_uploader("📄 Upload medical report (PDF)",type=["pdf"])
if file:
    try:
        text,pages=extract_text(file)
        st.success(f"Uploaded: {file.name} • {pages} page(s)")
        with st.expander("🔍 View extracted report text"):
            st.text_area("Extracted text",text[:18000],height=250,disabled=True)
        if not text: st.error("No selectable text found. Scanned PDFs need OCR, which is not included in this version.")
        else:
            rows=parse_rows(text)
            a,b,c=st.columns(3); a.metric("PDF pages",pages); b.metric("Text characters",f"{len(text):,}"); c.metric("Potential numeric rows",len(rows))
            st.subheader("📊 Detected report values")
            if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
            else: st.warning("No parameter rows were detected automatically. Review the extracted text.")
            st.caption("Basic prototype parser: verify values, units, and reference ranges against the original PDF. It does not automatically determine normal/high/low status.")
            st.subheader("🧠 AI explanation")
            if st.button("✨ Analyze report with Gemini",type="primary",use_container_width=True):
                key=st.secrets.get("GEMINI_API_KEY","")
                if not key: st.error('API key missing. In Streamlit Manage app → Settings → Secrets, add GEMINI_API_KEY = "your-key". Never commit the key to GitHub or share it in chat.')
                else:
                    prompt=f"""Explain this medical report to a layperson in {language}, for education only. Do not diagnose diseases or prescribe/recommend specific medicines, doses, or treatment. Use only report information; do not invent results or ranges. Identify only abnormalities explicitly flagged by the report/ranges. Explain possible general meanings cautiously, not as diagnoses. State interpretation depends on clinician review, age, symptoms, history, medicines, units, and lab ranges. Use sections: Plain-language overview; Report values to discuss; Possible explanations (not diagnoses); Questions to ask a clinician; General next steps; Safety note. If unclear, say so.\nReport text:\n{text[:24000]}"""
                    try:
                        client=genai.Client(api_key=key)
                        with st.spinner("Analyzing report…"):
                            result=client.models.generate_content(model=model,contents=prompt)
                        st.session_state["explanation"]=result.text or "No explanation returned. Please retry."
                    except Exception as e: st.error(f"Analysis error: {e}")
            if st.session_state.get("explanation"):
                st.markdown("### 📝 AI explanation")
                st.markdown(st.session_state["explanation"])
                st.download_button("⬇️ Download explanation",st.session_state["explanation"],"medical_report_explanation.txt",mime="text/plain")
    except Exception as e: st.error(f"Unable to read PDF: {e}")
st.markdown("---")
st.markdown('<div style="text-align:center;color:#6b8195;padding:12px">✨ TRIVORA 2026 • Educational prototype • Not a substitute for medical care</div>',unsafe_allow_html=True)
