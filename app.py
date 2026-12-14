import io
import re
from datetime import datetime

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Data Cleaning & Reporting Automation", page_icon="🧹", layout="wide")


def clean_column_names(columns):
    names = []
    counts = {}
    for col in columns:
        name = re.sub(r"[^A-Za-z0-9_]", "", re.sub(r"\s+", "_", str(col).strip())) or "column"
        counts[name] = counts.get(name, 0) + 1
        names.append(name if counts[name] == 1 else f"{name}_{counts[name]}")
    return names


def load_dataset(file):
    raw = file.getvalue()
    if file.name.lower().endswith(".csv"):
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                return pd.read_csv(io.BytesIO(raw), encoding=encoding)
            except UnicodeDecodeError:
                pass
        raise ValueError("Unable to decode CSV file.")
    return pd.read_excel(io.BytesIO(raw))


def clean_dataset(df, missing_option, duplicate_option, trim_spaces, title_case):
    result = df.copy()
    original_rows, original_columns = result.shape
    result.columns = clean_column_names(result.columns)
    result = result.dropna(how="all").dropna(axis=1, how="all")

    for col in result.select_dtypes(include=["object", "string"]).columns:
        result[col] = result[col].astype("string")
        if trim_spaces:
            result[col] = result[col].str.strip()
        result[col] = result[col].replace(r"^\\s*$", pd.NA, regex=True)
        if title_case and not any(x in col.lower() for x in ["id", "email", "url", "code"]):
            result[col] = result[col].str.title()

    # Convert mostly numeric text columns, but protect common identifier columns.
    protected = ("id", "phone", "mobile", "zip", "postal", "code")
    for col in result.columns:
        if result[col].dtype == "object" and not any(x in col.lower() for x in protected):
            values = pd.to_numeric(result[col].astype("string").str.replace(",", "", regex=False), errors="coerce")
            count = result[col].notna().sum()
            if count and values.notna().sum() / count >= 0.85:
                result[col] = values

    missing_before = int(result.isna().sum().sum())
    duplicates_found = int(result.duplicated().sum())

    if missing_option == "Fill numeric with median and text with mode":
        for col in result.columns:
            if pd.api.types.is_numeric_dtype(result[col]):
                fill = result[col].median()
                if pd.notna(fill):
                    result[col] = result[col].fillna(fill)
            else:
                mode = result[col].mode(dropna=True)
                result[col] = result[col].fillna(mode.iloc[0] if not mode.empty else "Unknown")
    elif missing_option == "Fill numeric with 0 and text with Unknown":
        for col in result.columns:
            result[col] = result[col].fillna(0 if pd.api.types.is_numeric_dtype(result[col]) else "Unknown")
    elif missing_option == "Drop rows with missing values":
        result = result.dropna()

    if duplicate_option == "Remove duplicate rows":
        result = result.drop_duplicates()
    elif duplicate_option == "Keep first occurrence":
        result = result.drop_duplicates(keep="first")

    stats = {
        "original_rows": original_rows, "cleaned_rows": len(result),
        "original_columns": original_columns, "cleaned_columns": len(result.columns),
        "missing_before": missing_before, "missing_after": int(result.isna().sum().sum()),
        "duplicates_found": duplicates_found, "duplicates_after": int(result.duplicated().sum()),
        "rows_removed": original_rows - len(result)
    }
    return result, stats


def create_report(original, cleaned, stats):
    numeric = cleaned.describe(include="number").to_string() if not cleaned.select_dtypes("number").empty else "No numeric columns."
    return f"""DATA CLEANING & REPORTING AUTOMATION
Generated: {datetime.now():%Y-%m-%d %H:%M:%S}

CLEANING SUMMARY
Original rows: {stats['original_rows']}
Cleaned rows: {stats['cleaned_rows']}
Original columns: {stats['original_columns']}
Cleaned columns: {stats['cleaned_columns']}
Missing values before: {stats['missing_before']}
Missing values after: {stats['missing_after']}
Duplicate rows found: {stats['duplicates_found']}
Duplicate rows remaining: {stats['duplicates_after']}
Rows removed: {stats['rows_removed']}

MISSING VALUES BY COLUMN - ORIGINAL
{original.isna().sum().to_string()}

MISSING VALUES BY COLUMN - CLEANED
{cleaned.isna().sum().to_string()}

NUMERIC SUMMARY - CLEANED DATA
{numeric}

DATA TYPES
{cleaned.dtypes.astype(str).to_string()}
"""


def create_excel(cleaned, report):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        cleaned.to_excel(writer, sheet_name="Cleaned_Data", index=False)
        pd.DataFrame({"Report": report.splitlines()}).to_excel(writer, sheet_name="Cleaning_Report", index=False)
    return buffer.getvalue()


st.title("🧹 Data Cleaning & Reporting Automation")
st.write("Upload a CSV or Excel dataset, clean missing values and duplicate records, and generate downloadable reports.")

with st.sidebar:
    st.header("Cleaning options")
    missing_option = st.selectbox("Missing values", [
        "Fill numeric with median and text with mode",
        "Fill numeric with 0 and text with Unknown",
        "Drop rows with missing values",
        "Keep missing values"
    ])
    duplicate_option = st.selectbox("Duplicate rows", [
        "Remove duplicate rows", "Keep first occurrence", "Keep all rows"
    ])
    trim_spaces = st.checkbox("Trim extra spaces", True)
    title_case = st.checkbox("Standardize text to Title Case", False)

uploaded = st.file_uploader("Upload dataset", type=["csv", "xlsx", "xls"])
if uploaded is None:
    st.info("Upload a CSV or Excel file to start.")
    st.markdown("**Features:** missing-value handling, duplicate removal, text cleanup, summary statistics, charts, CSV/Excel/TXT downloads.")
    st.stop()

try:
    original = load_dataset(uploaded)
except Exception as error:
    st.error(f"Could not read file: {error}")
    st.stop()

if original.empty:
    st.warning("The uploaded dataset is empty.")
    st.stop()

st.subheader("1. Original dataset")
st.caption(f"{len(original):,} rows × {len(original.columns):,} columns")
st.dataframe(original.head(100), use_container_width=True)

if st.button("Run data cleaning", type="primary"):
    cleaned, stats = clean_dataset(original, missing_option, duplicate_option, trim_spaces, title_case)
    st.session_state["cleaned"] = cleaned
    st.session_state["stats"] = stats
    st.session_state["report"] = create_report(original, cleaned, stats)
    st.session_state["original"] = original

if "cleaned" in st.session_state:
    cleaned = st.session_state["cleaned"]
    stats = st.session_state["stats"]
    report = st.session_state["report"]
    original_saved = st.session_state["original"]

    st.subheader("2. Cleaning results")
    a, b, c, d = st.columns(4)
    a.metric("Original rows", stats["original_rows"])
    b.metric("Cleaned rows", stats["cleaned_rows"])
    c.metric("Missing values left", stats["missing_after"])
    d.metric("Duplicates found", stats["duplicates_found"])
    st.dataframe(cleaned.head(100), use_container_width=True)

    st.subheader("3. Visual summaries")
    left, right = st.columns(2)
    with left:
        counts = original_saved.isna().sum()
        counts = counts[counts > 0]
        fig, ax = plt.subplots(figsize=(7, 4))
        if counts.empty:
            ax.text(0.5, 0.5, "No missing values found", ha="center", va="center")
            ax.axis("off")
        else:
            counts.sort_values(ascending=False).plot(kind="bar", ax=ax)
            ax.set_title("Missing values before cleaning")
            ax.set_ylabel("Count")
            ax.tick_params(axis="x", rotation=45)
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
    with right:
        numeric = cleaned.select_dtypes(include="number")
        fig, ax = plt.subplots(figsize=(7, 4))
        if numeric.empty:
            ax.text(0.5, 0.5, "No numeric columns to plot", ha="center", va="center")
            ax.axis("off")
        else:
            column = numeric.columns[0]
            numeric[column].dropna().plot(kind="hist", bins=20, ax=ax)
            ax.set_title(f"Distribution of {column}")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    st.subheader("4. Automated report")
    st.text_area("Report", report, height=300)
    st.download_button("Download cleaned CSV", cleaned.to_csv(index=False).encode("utf-8-sig"),
                       "cleaned_data.csv", "text/csv")
    st.download_button("Download Excel report", create_excel(cleaned, report),
                       "data_cleaning_report.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.download_button("Download text report", report.encode("utf-8"),
                       "cleaning_report.txt", "text/plain")
