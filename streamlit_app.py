import streamlit as st
import os
import tempfile
import re
import pandas as pd
from io import BytesIO

from resume_skill_matcher import (
    load_master_skills,
    build_skill_patterns,
    extract_text_from_file,
    split_sections,
    match_skills_in_text,
    summarize_matches,
)

# --- Setup page ---
st.set_page_config(page_title="Resume Skill Matcher", layout="wide")
st.title("📄 Resume Skill Matcher — Rule-Based + Excel Export")

# --- Load master skills ---
skills_json_path = "master_skills.json"
if not os.path.exists(skills_json_path):
    st.error("Missing master_skills.json file in the project folder.")
    st.stop()

skills_master = load_master_skills(skills_json_path)
skill_patterns = build_skill_patterns(skills_master)
all_skills = list(skills_master.keys())

# --- Sidebar: skill selection ---
selected_skills = st.sidebar.multiselect(
    "🎯 Select skills to focus on (optional):",
    options=all_skills,
    default=all_skills,
    help="Choose skills to filter results and export"
)

# --- File uploader for resumes ---
uploaded_files = st.file_uploader(
    "Upload resumes (.pdf, .docx, .txt). Multiple allowed.", 
    type=["pdf", "docx", "txt"], 
    accept_multiple_files=True
)
def extract_basic_info(text, filename):
    # Extract email
    email = None
    m = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    if m:
        email = m.group(0)
    # Extract phone
    phone = None
    m = re.search(r'(\+?\d{1,3}[\s-])?(?:\d{10}|\d{3}[\s-]\d{3}[\s-]\d{4}|\d{5}[\s-]\d{5})', text)
    if m:
        phone = m.group(0)
    # Name heuristic
    name = os.path.splitext(filename)[0]
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or (email and email in ln) or (phone and phone in ln):
            continue
        if len(ln) < 120:
            name = ln
            break
    # Improved Education Extraction
    edu = None
    degree_patterns = [
        r'\b(b\.?tech|bachelor\s*of\s*technology)\b',
        r'\b(m\.?tech|master\s*of\s*technology)\b',
        r'\b(bca|b\.?c\.?a\.?|bachelor\s*of\s*computer\s*applications?)\b',
        r'\b(mca|m\.?c\.?a\.?|master\s*of\s*computer\s*applications?)\b',
        r'\b(b\.?e|bachelor\s*of\s*engineering)\b',
        r'\b(m\.?e|master\s*of\s*engineering)\b',
        r'\b(bachelor|master|phd|ph\.?d\.?|mba|msc|diploma)\b'
    ]
    for ln in text.splitlines():
        lower_ln = ln.lower()
        for pat in degree_patterns:
            if re.search(pat, lower_ln):
                edu = ln.strip()
                break
        if edu:
            break
    return name, email, phone, edu


# --- Process resumes and show matches + export option ---
if uploaded_files:
    # Prepare results for display and export
    rows = []
    st.subheader("📋 Skill Matches per Resume")

    for uploaded_file in uploaded_files:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp:
            tmp.write(uploaded_file.read())
            tmp_path = tmp.name

        st.write(f"**File:** {uploaded_file.name}")
        try:
            raw_text = extract_text_from_file(tmp_path)
            sections = split_sections(raw_text)

            exp_text = " ".join(sections.get("experience", [])) if isinstance(sections.get("experience", []), list) else sections.get("experience", "")
            proj_text = " ".join(sections.get("projects", [])) if isinstance(sections.get("projects", []), list) else sections.get("projects", "")

            exp_matches = match_skills_in_text(exp_text, skill_patterns)
            proj_matches = match_skills_in_text(proj_text, skill_patterns)
            overall = summarize_matches({"experience": exp_matches, "projects": proj_matches})

            # Filter by selected skills if any
            if selected_skills:
                exp_matches = {k: v for k, v in exp_matches.items() if k in selected_skills}
                proj_matches = {k: v for k, v in proj_matches.items() if k in selected_skills}
                overall["unique_skills"] = [s for s in overall["unique_skills"] if s in selected_skills]

            st.write(f"✅ {len(overall['unique_skills'])} unique skills matched")

            def render_matches(title, match_dict):
                if not match_dict:
                    st.info(f"No skills matched in {title}")
                    return
                rows_table = []
                for skill, info in match_dict.items():
                    rows_table.append({
                        "Skill": skill,
                        "Count": info["count"],
                        "Examples": "; ".join(info["snippets"][:2])  # Show first 2 examples
                    })
                st.write(f"**{title} Section Matches**")
                st.dataframe(rows_table, use_container_width=True)

            render_matches("Experience", exp_matches)
            render_matches("Projects", proj_matches)

            # Prepare rows for Excel export (one row per resume)
            name, email, phone, edu = extract_basic_info(raw_text, uploaded_file.name)
            skill_counts = {skill: (1 if skill in overall['unique_skills'] else 0) for skill in selected_skills}
            row = {
                "Name": name or "",
                "E-Mail": email or "",
                "Phone No.": phone or "",
                "Education": edu or ""
            }
            row.update(skill_counts)
            rows.append(row)

        except Exception as e:
            st.error(f"Error processing {uploaded_file.name}: {e}")
        finally:
            os.remove(tmp_path)

    # Show excel export if rows were generated
    if rows:
        df_out = pd.DataFrame(rows)
        st.subheader("📥 Download Results as Excel")
        st.dataframe(df_out, use_container_width=True)

        towrite = BytesIO()
        df_out.to_excel(towrite, index=False, engine="openpyxl")
        towrite.seek(0)
        st.download_button(
            "📥 Download Excel",
            data=towrite,
            file_name="resume_skill_matches.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
else:
    st.info("Upload one or more resumes to get started.")
