# Cold Mail Generator

## Overview

This application is an AI-powered cold email generator for business development. It searches the web for job postings, scrapes and parses job descriptions, then generates personalized cold emails by matching job requirements with portfolio projects. The system uses LLM-based extraction to parse job postings and retrieve relevant portfolio items through vector similarity search.

**Core Purpose:** Automate the process of finding relevant job opportunities and crafting tailored outreach emails that showcase relevant portfolio work and skills.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Application Framework
- **Frontend:** Streamlit web application for user interaction
- **Language:** Python 3.x
- **Entry Point:** `app.py` contains the main Streamlit UI logic

**Design Rationale:** Streamlit provides rapid prototyping for ML/AI applications with minimal frontend code, ideal for internal tools and demos.

### LLM Integration Layer (`chains.py`)
- **Provider:** Groq API with Llama3-70B model via LangChain
- **Two Primary Chains:**
  1. **Job Extraction Chain:** Parses scraped text into structured JSON (role, experience, skills, description)
  2. **Email Generation Chain:** Creates personalized cold emails based on job details and portfolio matches

**Design Rationale:** LangChain provides a structured abstraction for prompt engineering and output parsing. Groq offers fast inference for production use cases. Temperature set to 0 for consistent, deterministic outputs.

### Portfolio Management (`portfolio_store.py`)
- **Storage:** ChromaDB vector database for semantic search
- **Data Source:** CSV file at `app/resource/my_portfolio.csv` containing techstack and project links
- **Dual Vectorstore Strategy:** 
  - Primary: `vectorstore_v2/` 
  - Fallback: `vectorstore_autogen/` (handles schema migration issues)
- **Embedding Strategy:** Uses ChromaDB's default embedding function for skill-based similarity matching

**Design Rationale:** Vector search enables semantic matching between job requirements and portfolio projects. Dual-store approach provides resilience against schema changes. CSV provides simple, human-editable portfolio management.

### Web Scraping & Search (`utils.py`)
- **Job Search:** References functions `search_job_openings`, `build_search_query` (implementation not shown but imported)
- **Web Scraping:** References `scrape_job_description` function for extracting job posting content
- **Text Processing:** Regex-based HTML/URL/special character cleaning
- **Role Inference:** Heuristic mapping from skill sets to job titles (Frontend, Backend, Full Stack, ML, DevOps, Mobile)

**Design Rationale:** Rule-based role inference provides quick categorization without additional LLM calls. Text cleaning ensures consistent LLM input quality.

### Data Flow Architecture

1. **Input:** User provides search query, location, and preferences via Streamlit UI
2. **Search:** System queries web for job postings (with optional whitelist filtering for scrape-friendly sites)
3. **Extraction:** Scraped HTML is cleaned and passed to LLM for structured extraction
4. **Portfolio Matching:** Job skills are used as queries against ChromaDB to retrieve relevant portfolio links
5. **Generation:** LLM generates personalized cold email incorporating job details and portfolio matches
6. **Output:** Emails saved to `outputs/` directory as markdown files

### File System Architecture
- **Base Directory:** Parent of application directory
- **Outputs:** `{BASE_DIR}/outputs/` - Generated emails stored as markdown
- **Vectorstore:** `{BASE_DIR}/vectorstore_v2/` (primary) or `vectorstore_autogen/` (fallback)
- **Portfolio Data:** `app/resource/my_portfolio.csv`

**Design Rationale:** Separation of code, data, and outputs follows clean architecture principles. Parent directory structure suggests deployment flexibility.

## External Dependencies

### AI/ML Services
- **Groq API:** LLM inference provider (requires `GROQ_API_KEY` environment variable)
  - Model: `llama3-70b-8192`
  - Used for: Job extraction and email generation

### Vector Database
- **ChromaDB:** Local persistent vector store
  - Collection: "portfolio"
  - Stores: Technology stack strings with project link metadata
  - Enables: Semantic similarity search for portfolio matching

### Python Libraries
- **streamlit:** Web application framework
- **langchain / langchain-groq / langchain-community:** LLM orchestration and prompt management
- **chromadb:** Vector database for embeddings
- **pandas:** CSV data processing for portfolio management
- **beautifulsoup4:** HTML parsing for web scraping
- **requests:** HTTP client for web requests
- **duckduckgo-search (ddgs):** Web search functionality
- **python-dotenv:** Environment variable management

### Environment Configuration
- Requires `.env` file with `GROQ_API_KEY` for LLM access
- No database credentials needed (local ChromaDB storage)

### Web Scraping Considerations
- Optional whitelist mode to avoid anti-scraping measures
- Targets job boards that permit scraping
- May exclude major platforms (LinkedIn, Indeed) when whitelist enabled