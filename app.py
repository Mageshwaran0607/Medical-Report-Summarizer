                st.text_area("Extracted PDF text", extracted[:20000], height=280, disabled=True)
            else:
                st.warning("No selectable text found. This PDF may be scanned; OCR is not available in this version.")

        st.markdown('<div class="section">🧠 Health Dashboard</div>', unsafe_allow_html=True)
        st.markdown("""
        <div style="background:white;border:1px solid #dceaf5;border-radius:18px;padding:20px 24px;box-shadow:0 7px 22px rgba(22,72,110,.05)">
          <h3 style="color:#0b4b78;margin-top:0">👨‍⚕️ Report text is ready</h3>
          <p style="color:#617b91;margin-bottom:0">The uploaded report text is extracted. To provide real parameter analysis, the application must parse the lab values and reference ranges from the actual document.</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown('<div class="section">📝 Report Summary</div>', unsafe_allow_html=True)
        if extracted:
            st.write("**Text extraction preview:**")
            st.write(extracted[:3000] + ("…" if len(extracted)>3000 else ""))
            st.download_button("⬇️ Download Extracted Text", extracted, file_name="extracted_medical_report.txt", mime="text/plain", use_container_width=True)
        st.warning("This interface does not diagnose diseases or suggest medicines. Please have abnormal findings reviewed by a clinician.")
    except Exception as err:
        st.error(f"Could not read this PDF: {err}")
else:
    st.markdown("""
    <div style="background:rgba(255,255,255,.88);border:1px solid #dceaf5;border-radius:22px;padding:30px;text-align:center;box-shadow:0 8px 24px rgba(22,72,110,.05);margin-top:10px">
      <div style="font-size:3rem">🧑‍⚕️</div>
      <h2 style="color:#0b6390;margin:8px 0">Welcome to Your Health Dashboard</h2>
      <p style="color:#607b91;font-size:1.03rem">Upload a PDF medical report to begin text extraction and review.</p>
      <div style="display:flex;justify-content:center;gap:12px;flex-wrap:wrap;margin-top:18px">
        <span style="background:#e7f3ff;color:#175c91;padding:8px 14px;border-radius:50px">📄 PDF Extraction</span>
        <span style="background:#e5f8f1;color:#16765d;padding:8px 14px;border-radius:50px">📊 Dashboard</span>
        <span style="background:#f1eaff;color:#6b4ca0;padding:8px 14px;border-radius:50px">🌐 English / Tamil</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")
st.markdown('<div class="footer">✨ <b>TRIVORA 2026 | AI Medical Report Summarizer</b><br>Designed for educational purposes • Not a substitute for professional medical care</div>', unsafe_allow_html=True)

