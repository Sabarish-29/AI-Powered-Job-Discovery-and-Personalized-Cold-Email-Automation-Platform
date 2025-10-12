import re
from typing import List, Dict, Optional

# Optional dependencies are imported lazily inside functions to avoid import errors during tooling.


def clean_text(text: str) -> str:
    """Basic HTML/URL/whitespace cleanup for large scraped pages."""
    # Remove HTML tags
    text = re.sub(r'<[^>]*?>', '', text)
    # Remove URLs
    text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
    # Remove special characters
    text = re.sub(r'[^a-zA-Z0-9 \n\r\t]', ' ', text)
    # Replace multiple spaces with a single space
    text = re.sub(r'\s{2,}', ' ', text)
    # Trim leading and trailing whitespace
    text = text.strip()
    # Remove extra whitespace
    text = ' '.join(text.split())
    return text


def infer_role(skills: List[str]) -> str:
    """Heuristically infer a role title from a list of skills.

    Falls back to a generic role if no clear mapping is found.
    """
    s = {x.strip().lower() for x in skills}
    frontend = {"react", "angular", "vue", "typescript", "javascript", "next.js", "nextjs"}
    backend = {"node", "node.js", "nodejs", "express", "django", "flask", "spring", "spring boot", "rails", "ruby on rails", "kotlin", "java", "php"}
    mobile = {"android", "kotlin", "swift", "ios", "react native", "flutter"}
    ml = {"machine learning", "ml", "tensorflow", "pytorch", "scikit", "scikit-learn"}
    devops = {"devops", "jenkins", "docker", "kubernetes", "k8s", "ci/cd"}

    if s & ml:
        return "Machine Learning Engineer"
    if s & devops:
        return "DevOps Engineer"
    if (s & frontend) and (s & backend):
        return "Full Stack Engineer"
    if s & frontend:
        return "Frontend Engineer"
    if s & backend:
        return "Backend Engineer"
    if s & mobile:
        return "Mobile Engineer"
    # Fallbacks
    if any("data" in k for k in s):
        return "Data Engineer"
    return "Software Engineer"


def build_search_query(role: str, skills: List[str], location: Optional[str] = None) -> str:
    """Compose a pragmatic job search query string."""
    top_skills = ", ".join(skills[:3]) if skills else ""
    loc = location or "remote"
    return f"{role} job openings {loc} {top_skills}".strip()


def search_job_openings(
    role: str,
    skills: List[str],
    max_results: int = 5,
    location: Optional[str] = None,
    whitelist_only: bool = True,
) -> List[str]:
    """Search the web for job postings using DuckDuckGo (ddgs) and return a list of URLs.

    Prioritizes whitelisted job boards for reliable scraping. Falls back to unfiltered results if none found.
    Requires: ddgs
    """
    try:
        from ddgs import DDGS  # type: ignore
    except Exception:
        return []

    # Known job boards that are generally scrape-friendly
    WHITELIST = [
        "boards.greenhouse.io",
        "greenhouse.io",
        "jobs.lever.co",
        "lever.co",
        "ashbyhq.com",
        "jobs.ashbyhq.com",
        "workable.com",
        "remoteok.com",
        "weworkremotely.com",
        "remotive.com",
    ]

    base_query = build_search_query(role, skills, location)
    site_filter = " OR ".join([f"site:{d}" for d in WHITELIST])
    filtered_query = f"{base_query} ({site_filter})"

    def run_ddg(q: str) -> List[str]:
        urls: List[str] = []
        with DDGS() as ddgs:
            for r in ddgs.text(q, max_results=max_results * 2, safesearch="Moderate", region="wt-wt"):
                url = r.get("href") or r.get("link") or r.get("url")
                if url:
                    urls.append(url)
        # Deduplicate while preserving order
        seen = set()
        deduped: List[str] = []
        for u in urls:
            if u not in seen:
                seen.add(u)
                deduped.append(u)
        return deduped

    from urllib.parse import urlparse

    if whitelist_only:
        # First try filtered query
        urls = run_ddg(filtered_query)
        whitelisted: List[str] = []
        for u in urls:
            try:
                host = urlparse(u).netloc.lower()
            except Exception:
                continue
            if any(host.endswith(d) or d in host for d in WHITELIST):
                whitelisted.append(u)
            if len(whitelisted) >= max_results:
                break

        if whitelisted:
            return whitelisted[:max_results]

    # Fallback to unfiltered query (or when whitelist_only is False)
    fallback = run_ddg(base_query)
    return fallback[:max_results]


def scrape_job_description(url: str, max_chars: int = 8000) -> str:
    """Fetch and extract visible text from a job posting page.

    Requires: requests, beautifulsoup4
    Returns a cleaned text blob suitable for LLM parsing.
    """
    try:
        import requests  # type: ignore
        from bs4 import BeautifulSoup  # type: ignore
    except Exception:
        return ""

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }
    def extract_text_from_html(html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript", "header", "footer", "svg"]):
            tag.decompose()
        main = soup.find("main") or soup
        txt = main.get_text(separator=" ")
        return clean_text(txt)

    text = ""
    try:
        resp = requests.get(url, headers=headers, timeout=20)
        resp.raise_for_status()
        text = extract_text_from_html(resp.text)
    except Exception:
        text = ""

    # Fallback via readability proxy if blocked or too little text
    if not text or len(text) < 400:
        try:
            # r.jina.ai fetches and returns extracted readable text server-side
            # Try both http and https prefixes
            for prefix in ("https://r.jina.ai/http://", "https://r.jina.ai/https://"):
                try:
                    r2 = requests.get(prefix + url.replace("http://", "").replace("https://", ""), headers=headers, timeout=20)
                    if r2.ok and r2.text:
                        # r.jina.ai returns plain text already; still clean it
                        text = clean_text(r2.text)
                        if len(text) >= 300:
                            break
                except Exception:
                    continue
        except Exception:
            pass

    # Truncate to avoid overly long prompts
    return (text or "")[:max_chars]


def ensure_list(x) -> List[str]:
    if not x:
        return []
    if isinstance(x, list):
        return [str(i) for i in x]
    return [str(x)]


def safe_filename(name: str, max_len: int = 100) -> str:
    """Convert arbitrary text to a filesystem-safe filename.

    Replaces non-alphanumerics with dashes, collapses repeats, trims length.
    """
    # Replace separators with space, then collapse to alnum and dashes
    s = re.sub(r"[\s/\\:;|]+", "-", name.strip())
    s = re.sub(r"[^A-Za-z0-9._-]", "-", s)
    s = re.sub(r"-+", "-", s)
    s = s.strip("-._")
    if not s:
        s = "email"
    return s[:max_len]
