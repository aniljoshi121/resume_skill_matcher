# Resume_skill_matcher

A rule-based resume parsing tool that extracts and matches skills from resumes (PDF, DOCX, or TXT) against a customizable master skill list. Available as both a **command-line tool** and an interactive **Streamlit web app**, with Excel/CSV/JSON export support.

---

## 📋 Features

- **Multi-format resume parsing** — supports `.pdf`, `.docx`, and `.txt` files
- **Section-aware extraction** — automatically detects and separates Experience, Projects, and Technical Skills sections using heading-detection heuristics
- **Customizable skill matching** — matches skills (and their aliases) against a user-defined `master_skills.json` file using word-boundary-safe regex patterns
- **Two interfaces**:
  - **CLI** (`resume_skill_matcher.py`) — batch process a single resume or an entire folder, output JSON + CSV reports
  - **Web App** (`streamlit_app.py`) — upload one or more resumes via browser, filter by skill, preview matches with example sentences, and download an Excel report
- **Basic candidate info extraction** — name, email, phone number, and education heuristically extracted from resume text (web app)
- **Dockerized** — includes a `Dockerfile` for containerized deployment

---

## 🛠️ Tech Stack

| Component         | Technology                          |
|--------------------|--------------------------------------|
| Language           | Python 3                            |
| Web UI              | Streamlit                           |
| PDF parsing         | pdfminer.six                        |
| DOCX parsing        | python-docx                         |
| Data export         | pandas, openpyxl                    |
| Containerization    | Docker                              |

---

## 📁 Project Structure

```
resume_skill_matcher/
├── resume_skill_matcher.py   # Core parsing/matching logic + CLI entry point
├── streamlit_app.py          # Streamlit web interface
├── master_skills.json        # Master list of skills (and aliases) to match against
├── requirements.txt          # Python dependencies
├── Dockerfile                # Container build definition
└── README.md
```

---

## 🚀 Getting Started Locally

### Prerequisites

- Python 3.8+ installed
- pip
- Git

### 1. Clone the repository

```bash
git clone https://github.com/aniljoshi121/resume_skill_matcher.git
cd resume_skill_matcher
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
```

Activate it:
- **Windows (PowerShell)**: `venv\Scripts\activate`
- **Mac/Linux**: `source venv/bin/activate`

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the app

You have two options:

#### Option A — Web App (recommended for most users)

```bash
streamlit run streamlit_app.py
```

This opens the app automatically in your browser at `http://localhost:8501`. From there you can:
1. Select which skills to focus on from the sidebar (defaults to all skills in `master_skills.json`)
2. Upload one or more resumes (`.pdf`, `.docx`, `.txt`)
3. View matched skills per resume, broken down by Experience and Projects sections, with example sentences
4. Download a consolidated Excel report with extracted name, email, phone, education, and skill match indicators

#### Option B — Command Line

```bash
python resume_skill_matcher.py --skills master_skills.json --input path/to/resume_or_folder --out path/to/output_folder
```

**Arguments:**
| Flag | Description |
|------|-------------|
| `--skills` | Path to the master skills JSON file (e.g. `master_skills.json`) |
| `--input` | Path to a single resume file, or a folder containing multiple resumes |
| `--out` | Output directory where reports will be saved |

This generates two files in your output directory:
- `skills_match_report.json` — detailed per-resume, per-section skill matches with example snippets
- `skills_match_summary.csv` — flat summary table (resume, section, skill, count)

**Example:**
```bash
python resume_skill_matcher.py --skills master_skills.json --input ./resumes --out ./results
```

---

## 🐳 Running with Docker

If you'd rather not set up a local Python environment:

### 1. Build the image

```bash
docker build -t resume-skill-matcher .
```

### 2. Run the container (Streamlit web app)

```bash
docker run -p 8501:8501 resume-skill-matcher
```

Then open `http://localhost:8501` in your browser.

> **Note:** Check the `Dockerfile` to confirm which entry point it runs by default (Streamlit vs. CLI) and adjust the `docker run` command/port if needed.

---

## ✏️ Customizing the Skill List

Skills are defined in `master_skills.json`. You can structure it in two ways:

**As a dictionary with aliases** (recommended — improves match accuracy):
```json
{
  "python": ["python3", "py"],
  "javascript": ["js", "node.js", "nodejs"],
  "machine learning": ["ml", "deep learning"]
}
```

**As a simple list** (no aliases):
```json
["python", "javascript", "machine learning"]
```

Skill matching is case-insensitive and uses word-boundary regex, so partial substring matches (e.g. "java" matching inside "javascript") are avoided.

---

## 📄 License

Add a license of your choice (e.g. MIT) if you intend to share or open-source this project.

## 👤 Author

**Anil Joshi**
GitHub: [@aniljoshi121](https://github.com/aniljoshi121)
