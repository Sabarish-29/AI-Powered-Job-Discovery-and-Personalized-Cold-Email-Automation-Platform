# AI-Powered Job Discovery and Personalized Cold Email Automation Platform

A Streamlit app that searches the web for job postings, parses descriptions, and generates tailored cold emails using your portfolio. It supports multiple LLM providers (Groq, OpenAI, Anthropic), uses a ChromaDB vector store to surface relevant portfolio links, and saves generated emails to an `outputs/` folder. 

Maintained by Sabarish S.

## What this app does
1. **Builds role context from your portfolio** by inferring roles from your tech stack.
2. **Searches the web** for job postings using DuckDuckGo with an optional whitelist of scrape-friendly boards.
3. **Scrapes and cleans** job descriptions with a readability fallback for blocked pages.
4. **Parses roles/skills** from job text using an LLM in JSON mode.
5. **Generates a cold email** that references the most relevant portfolio links.
6. **Saves output** as markdown and provides a one-click download in the UI.

## Key features
- Web search via DuckDuckGo (`ddgs`)
- Whitelist-only boards for reliable scraping (Greenhouse, Lever, Ashby, etc.)
- Readability proxy fallback (`r.jina.ai`) for blocked pages
- Portfolio vector search using ChromaDB to pick the best links
- Role inference from the portfolio skill stack
- Cold email generation with:
  - Groq (Llama 3.3 / 3.1)
  - OpenAI (GPT-5 / GPT-4 family)
  - Anthropic (Claude Sonnet 4)
- One-click save and download of generated emails

## Maintainer
- Name: Sabarish S
- GitHub: https://github.com/Sabarish-29
- Repository: https://github.com/Sabarish-29/AI-Powered-Job-Discovery-and-Personalized-Cold-Email-Automation-Platform.git
- Website: <your-website>
- Email: <your-email>

## Project structure
```
ColdEmailGen/
  app.py                       # Streamlit entrypoint and UI
  chains.py                    # LLM wrappers (Groq, OpenAI, Anthropic)
  portfolio_store.py           # Portfolio CSV + Chroma vectorstore integration
  utils.py                     # Search, scrape, role inference, helpers
  pyproject.toml               # Python dependencies (PEP 621)
  app/resource/my_portfolio.csv  # Portfolio source
  outputs/                     # Generated markdown emails
  vectorstore_v2/              # Chroma persistent store (created at runtime)
```

## Requirements
- Python 3.11
- Windows PowerShell (commands below are PowerShell-ready)

## Installation
1. Create/activate your Python environment (optional but recommended).
2. Install dependencies:

```powershell
# Run from project root: d:\microproject\ColdEmailGen\ColdEmailGen
C:/Users/sabari/AppData/Local/Programs/Python/Python311/python.exe -m pip install -r "attached_assets/requirements_1760274406953.txt"

# Providers used by chains.py (ensure these are present)
C:/Users/sabari/AppData/Local/Programs/Python/Python311/python.exe -m pip install langchain-openai langchain-anthropic

# Fix ChromaDB compatibility if NumPy 2.x is present
C:/Users/sabari/AppData/Local/Programs/Python/Python311/python.exe -m pip install "numpy<2.0"
```

## Environment variables
Create a `.env` file in the project root with one or more of the following keys. The app loads them automatically.

```env
# Use GROQ alone (recommended; free tier available)
GROQ_API_KEY=your_groq_api_key_here

# Optional providers
# OPENAI_API_KEY=your_openai_api_key_here
# ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

A template is available at `.env.example`. You can copy it:
```powershell
Copy-Item .env.example .env
# Then edit .env to add your real keys
```

## Running the app
Start Streamlit from the project root:

```powershell
# Headless mode (no auto browser)
$env:STREAMLIT_SERVER_HEADLESS="true";
C:/Users/sabari/AppData/Local/Programs/Python/Python311/python.exe -m streamlit run "app.py" --server.port 8501

# Or non-headless mode (auto browser)
$env:STREAMLIT_SERVER_HEADLESS="false";
C:/Users/sabari/AppData/Local/Programs/Python/Python311/python.exe -m streamlit run "app.py" --server.port 8501
```

Then open http://localhost:8501

## Usage walkthrough
1. **Choose provider and model** in *LLM Settings*. If the required key is missing, you’ll see a warning.
2. **Set search parameters** (query, top results, location).
3. Optionally enable **Use inferred roles from portfolio skills** to generate role-specific searches.
4. Click **Run search and generate emails**.
5. For each URL, the app will:
   - Scrape and clean the job description
   - Parse job details (role, skills, experience)
   - Query portfolio links via ChromaDB
  - Generate a cold email in your brand’s voice
6. Emails are shown in the UI and saved to `outputs/`.

## Portfolio CSV format
The portfolio file is read from `app/resource/my_portfolio.csv`. Required columns:

| Column | Description |
| --- | --- |
| Techstack | Comma-separated or list-like skills (e.g., Python, React, AWS) |
| Links | URL(s) to portfolio artifacts (case studies, demos, repos) |

Tips:
- Keep skills concise and relevant to roles you want to target.
- Add multiple links if you want the vector search to pick the best fit.

## How the data flows
1. **Portfolio loading**: CSV is loaded and indexed into ChromaDB if the collection is empty.
2. **Role inference**: Skills are mapped to likely roles (Frontend, Backend, Full Stack, etc.).
3. **Search**: DuckDuckGo query is built from role + top skills (+ location).
4. **Scrape & clean**: HTML is stripped and normalized to a concise text blob.
5. **Job extraction**: LLM converts raw text into structured JSON.
6. **Email generation**: LLM writes a cold email referencing relevant portfolio links.

## Outputs
- Markdown files are saved in `outputs/` with safe filenames based on job titles and portfolio rows.
- The UI provides a download button for each generated email.

## Troubleshooting
- **Port already in use**:
```powershell
Stop-Process -Name "python" -Force -ErrorAction SilentlyContinue
```
- **NumPy 2.0 error (np.float_ removed)**:
```powershell
C:/Users/sabari/AppData/Local/Programs/Python/Python311/python.exe -m pip install "numpy<2.0"
```
- **Missing provider package errors** (e.g., `langchain_openai` not found):
```powershell
C:/Users/sabari/AppData/Local/Programs/Python/Python311/python.exe -m pip install langchain-openai langchain-anthropic
```
- **Missing API key** (e.g., GROQ_API_KEY):
  - Create `.env` and add `GROQ_API_KEY=...`
  - Or set in PowerShell session: `$env:GROQ_API_KEY="your_key"`

## Notes
- The portfolio CSV path is resolved relative to this repository: `app/resource/my_portfolio.csv`.
- ChromaDB persistence directories are `vectorstore_v2/` (primary) and `vectorstore_autogen/` (fallback).
- External scraping uses DuckDuckGo and a readability proxy fallback (`r.jina.ai`) for blocked sites.
