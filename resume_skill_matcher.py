#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Advanced Resume Skill Matcher
- Reads skills from Experience, Projects, and Technical Skills sections.
- Outputs JSON (detailed) and CSV (summary).
"""

import argparse, json, os, re, sys, csv
from typing import Dict, List, Tuple, Any

try:
    from pdfminer.high_level import extract_text as pdf_extract_text
except Exception:
    pdf_extract_text = None

try:
    import docx
except Exception:
    docx = None

# ---------------------------
# Section Keywords
# ---------------------------
SECTION_KEYWORDS = {
    "experience": [
        r"experience", r"work experience", r"employment history",
        r"professional experience", r"career history"
    ],
    "projects": [
        r"projects", r"project experience", r"key projects",
        r"academic projects", r"personal projects"
    ],
    "technical": [
        r"technical skills", r"skills", r"core competencies",
        r"technologies", r"tools", r"expertise"
    ],
}

HEADING_HINT = re.compile(r'^\s*(?:[A-Z][A-Za-z&/+\-\s]{0,35}){1,4}\s*$')

def is_heading(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 60:
        return False
    if re.fullmatch(r'[-_=]{3,}', s):
        return True
    if HEADING_HINT.match(s) and sum(ch in ":.•|[]()" for ch in s) <= 3:
        return True
    return False

def load_master_skills(path: str) -> Dict[str, List[str]]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    skills_map = {}
    if isinstance(data, dict):
        for k, v in data.items():
            aliases = [a.strip().lower() for a in v] if isinstance(v, list) else []
            skills_map[k.strip().lower()] = aliases
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, str):
                skills_map[item.strip().lower()] = []
    else:
        raise ValueError("Unsupported master skills JSON structure.")
    return skills_map

def walk_input_paths(input_path: str):
    if os.path.isfile(input_path):
        yield input_path
        return
    for root, _, files in os.walk(input_path):
        for name in files:
            if os.path.splitext(name)[1].lower() in (".pdf", ".docx", ".txt"):
                yield os.path.join(root, name)

def extract_text_from_file(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".txt":
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    elif ext == ".pdf":
        if pdf_extract_text is None:
            raise RuntimeError("pdfminer.six not installed.")
        return pdf_extract_text(path) or ""
    elif ext == ".docx":
        if docx is None:
            raise RuntimeError("python-docx not installed.")
        doc = docx.Document(path)
        return "\n".join(p.text for p in doc.paragraphs)
    raise ValueError(f"Unsupported file type: {ext}")

def split_sections(raw_text: str) -> Dict[str, str]:
    lines = [ln.rstrip() for ln in raw_text.splitlines()]
    buckets, current_title, current_buf = [], "intro", []

    def push():
        nonlocal current_title, current_buf
        if current_buf:
            buckets.append((current_title, current_buf))
        current_buf = []

    for ln in lines:
        if is_heading(ln):
            push()
            current_title = ln.strip().lower()
        else:
            current_buf.append(ln)
    push()

    out = {"experience": [], "projects": [], "technical": []}

    def matches(title: str, keys: List[str]) -> bool:
        return any(re.search(rf'\b{re.escape(k)}\b', title) for k in keys)

    for title, buf in buckets:
        if matches(title, SECTION_KEYWORDS["experience"]):
            out["experience"].extend(buf)
        elif matches(title, SECTION_KEYWORDS["projects"]):
            out["projects"].extend(buf)
        elif matches(title, SECTION_KEYWORDS["technical"]):
            out["technical"].extend(buf)
        elif "skill" in title:
            out["technical"].extend(buf)

    return {k: "\n".join(v).strip() for k, v in out.items()}

def sentence_split(text: str) -> List[str]:
    text = re.sub(r'[ \t]+', ' ', text)
    return [p.strip() for p in re.split(r'(?<=[\.\?\!])\s+|\n+', text) if p.strip()]

def build_skill_patterns(master: Dict[str, List[str]]) -> Dict[str, List[re.Pattern]]:
    def mk_pattern(term: str):
        esc = re.escape(term.strip().lower())
        return re.compile(rf'(?<![A-Za-z0-9]){esc}(?![A-Za-z0-9])', re.IGNORECASE)
    patterns = {}
    for skill, aliases in master.items():
        terms = [skill] + aliases
        patterns[skill] = [mk_pattern(t) for t in set(terms)]
    return patterns

def match_skills_in_text(text: str, skill_patterns: Dict[str, List[re.Pattern]]):
    result = {}
    for sent in sentence_split(text):
        sent_l = sent.lower()
        for skill, plist in skill_patterns.items():
            if any(p.search(sent_l) for p in plist):
                bucket = result.setdefault(skill, {"count": 0, "snippets": []})
                bucket["count"] += 1
                if len(bucket["snippets"]) < 5 and sent not in bucket["snippets"]:
                    bucket["snippets"].append(sent)
    return result

def summarize_matches(sections: Dict[str, Any]):
    all_skills = set()
    for sec in sections.values():
        all_skills.update(sec.keys())
    return {"unique_skills": sorted(all_skills), "count": len(all_skills)}

def ensure_outdir(path: str):
    os.makedirs(path, exist_ok=True)

def process_resume(path: str, skill_patterns: Dict[str, List[re.Pattern]]):
    try:
        text = extract_text_from_file(path)
    except Exception as e:
        return {"resume": path, "error": f"{e}"}

    sections = split_sections(text)
    matches = {sec: match_skills_in_text(sections.get(sec, ""), skill_patterns)
               for sec in ["experience", "projects", "technical"]}

    return {
        "resume": path,
        "sections": matches,
        "overall": summarize_matches(matches)
    }

def write_json_report(reports: List[Dict[str, Any]], outdir: str):
    ensure_outdir(outdir)
    with open(os.path.join(outdir, "skills_match_report.json"), "w", encoding="utf-8") as f:
        json.dump(reports, f, indent=2, ensure_ascii=False)
    print("[OK] JSON report saved.")

def write_csv_summary(reports: List[Dict[str, Any]], outdir: str):
    ensure_outdir(outdir)
    with open(os.path.join(outdir, "skills_match_summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["resume", "section", "skill", "count"])
        for r in reports:
            if "sections" not in r:
                continue
            for sec, skills in r["sections"].items():
                for skill, info in skills.items():
                    w.writerow([r["resume"], sec, skill, info["count"]])
    print("[OK] CSV summary saved.")

def main():
    ap = argparse.ArgumentParser(description="Advanced Resume Skill Matcher.")
    ap.add_argument("--skills", required=True, help="Master skills JSON file.")
    ap.add_argument("--input", required=True, help="Resume file or directory.")
    ap.add_argument("--out", required=True, help="Output directory.")
    args = ap.parse_args()

    master = load_master_skills(args.skills)
    patterns = build_skill_patterns(master)
    reports = [process_resume(p, patterns) for p in walk_input_paths(args.input)]
    write_json_report(reports, args.out)
    write_csv_summary(reports, args.out)
    print("[DONE]")

if __name__ == "__main__":
    main()
