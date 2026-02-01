import streamlit as st
import re
import pandas as pd
from io import StringIO

st.set_page_config(page_title="PR Error Log Analyzer", layout="wide")

st.title("📄 PR Error Log Analyzer")
st.write("Upload CMS Backfilling log file to extract PR-wise ERROR details.")

uploaded_file = st.file_uploader(
    "Upload log file",
    type=["log", "txt"]
)

if uploaded_file:
    log_text = uploaded_file.read().decode("utf-8", errors="ignore")
    lines = StringIO(log_text)

    # Regex patterns
    pr_pattern = re.compile(r"Start proces[s]?ing PR:\s*(\d+)")
    timestamp_line_pattern = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")
    error_line_pattern = re.compile(
        r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*ERROR"
    )

    results = []

    current_pr = None
    capturing_error = False
    current_timestamp = None
    error_lines = []

    for line in lines:
        # Capture PR ID
        pr_match = pr_pattern.search(line)
        if pr_match:
            current_pr = pr_match.group(1)

        # Detect ERROR line
        err_match = error_line_pattern.search(line)
        if err_match:
            capturing_error = True
            current_timestamp = err_match.group(1)
            error_lines = [line.rstrip()]
            continue

        # Capture multiline error block
        if capturing_error:
            if timestamp_line_pattern.match(line):
                results.append({
                    "pr_id": current_pr,
                    "timestamp": current_timestamp,
                    "error": "\n".join(error_lines)
                })
                capturing_error = False
            else:
                error_lines.append(line.rstrip())

    # Edge case: file ends during error
    if capturing_error:
        results.append({
            "pr_id": current_pr,
            "timestamp": current_timestamp,
            "error": "\n".join(error_lines)
        })

    if results:
        df = pd.DataFrame(results)

        # Clean data
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['pr_id'] = (
            pd.to_numeric(df['pr_id'], errors='coerce')
              .astype('Int64')
        )

        st.success(f"✅ {len(df)} error(s) found")

        # Display dataframe
        st.dataframe(df, use_container_width=True)

        # Download button
        excel_data = df.to_excel(index=False, engine="openpyxl")
        st.download_button(
            label="⬇ Download Excel",
            data=excel_data,
            file_name="PR_Error_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    else:
        st.warning("⚠ No ERROR entries found in the uploaded log.")
