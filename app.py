import streamlit as st

from chains import Chain
from portfolio_store import Portfolio
from utils import clean_text, search_job_openings, scrape_job_description, ensure_list, infer_role, build_search_query, safe_filename
import os
from os import path


BASE_DIR = path.abspath(path.join(path.dirname(__file__), os.pardir))
OUTPUTS_DIR = path.join(BASE_DIR, "outputs")


def create_streamlit_app(portfolio: Portfolio):
    st.title("📧 Cold Mail Generator")
    st.caption("Search the web for job postings, parse descriptions, and generate tailored cold emails using your portfolio.")
    st.caption(f"Outputs directory: {OUTPUTS_DIR}")

    # LLM Provider Selection
    with st.expander("⚙️ LLM Settings", expanded=False):
        col_provider, col_model = st.columns([1, 1])
        with col_provider:
            provider = st.selectbox(
                "AI Provider",
                options=["groq", "openai", "anthropic"],
                index=0,
                help="Select the LLM provider for email generation"
            )
        with col_model:
            model_options = {
                "groq": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
                "openai": ["gpt-5", "gpt-4o", "gpt-4"],
                "anthropic": ["claude-sonnet-4-20250514", "claude-3-7-sonnet-20250219"]
            }
            model = st.selectbox(
                "Model",
                options=model_options.get(provider, []),
                help="Select the specific model to use"
            )
        
        # Check for required API keys
        required_key = f"{provider.upper()}_API_KEY"
        if not os.getenv(required_key):
            st.warning(f"⚠️ {required_key} not found. Please add it to your secrets to use {provider}.")

    # Quick diagnostic: allow writing a test file to verify permissions/paths
    if st.button("Write a test file to outputs"):
        os.makedirs(OUTPUTS_DIR, exist_ok=True)
        test_path = os.path.join(OUTPUTS_DIR, f"test_{os.getpid()}.md")
        with open(test_path, "w", encoding="utf-8") as f:
            f.write("# Test file\n\nIf you can see this in the outputs folder, saving works.")
        st.success(f"Wrote {test_path}")

    # UI controls
    col1, col2, col3 = st.columns([3, 2, 2])
    with col1:
        query = st.text_input("Search query (e.g., 'Software Engineer remote Python')", value="Software Engineer remote Python")
    with col2:
        top_n = st.number_input("Top results", min_value=1, max_value=10, value=3, step=1)
    with col3:
        location = st.text_input("Location (optional)", value="")

    use_employee_roles = st.checkbox("Use inferred roles from portfolio skills", value=True, help="Augment/replace the query using roles inferred from your portfolio skills.")
    whitelist_only = st.checkbox("Prefer scrape-friendly job boards (recommended)", value=True, help="If unchecked, the search may include sites that block scraping (LinkedIn, Indeed, etc.).")
    run_button = st.button("Run search and generate emails")

    if run_button:
        try:
            # Initialize LLM with selected provider and model
            llm = Chain(provider=provider, model=model)
            
            portfolio.load_portfolio()
            # Build roles/skills dataset from portfolio CSV
            roles_and_skills = []
            df = portfolio.data
            for idx, row in df.iterrows():
                techs = ensure_list(row.get("Techstack", ""))
                # If comma-separated string in CSV
                if len(techs) == 1 and "," in techs[0]:
                    skills = [t.strip() for t in techs[0].split(",") if t.strip()]
                else:
                    skills = [t.strip() for t in techs if t.strip()]
                role = infer_role(skills)
                roles_and_skills.append({"employee": f"Portfolio Row {idx+1}", "role": role, "skills": skills})

            st.write("Roles inferred from portfolio:")
            for rs in roles_and_skills:
                st.write(f"- {rs['employee']}: {rs['role']} | skills: {', '.join(rs['skills'][:6])}")

            # Build search targets
            targets = []
            if use_employee_roles and roles_and_skills:
                for rs in roles_and_skills:
                    built_q = build_search_query(rs["role"], rs["skills"], location or None)
                    targets.append({"employee": rs["employee"], "role": rs["role"], "skills": rs["skills"], "query": built_q})
            else:
                targets.append({"employee": None, "role": None, "skills": [], "query": query})

            # For each target, search, scrape, parse, and generate emails
            for t in targets:
                st.subheader(f"Search: {t['query']}")
                urls = (
                    search_job_openings(t["role"] or "", t["skills"], max_results=int(top_n), location=location or None, whitelist_only=whitelist_only)
                    if use_employee_roles
                    else search_job_openings("", ensure_list(query), max_results=int(top_n), location=location or None, whitelist_only=whitelist_only)
                )
                if not urls:
                    st.warning("No URLs found. Try a different query or location.")
                    continue
                for u in urls:
                    with st.expander(f"Result: {u}"):
                        raw = scrape_job_description(u)
                        if not raw:
                            st.info("Couldn't fetch this page.")
                            continue
                        cleaned = clean_text(raw)
                        try:
                            jobs = llm.extract_job(cleaned)
                        except Exception as e:
                            st.error(f"Parsing error: {e}")
                            continue
                        if not jobs:
                            st.info("No structured jobs parsed; falling back to direct email generation from page text.")
                            # Fallback: generate an email directly from the cleaned text
                            links = portfolio.query_links(t.get("skills", []))
                            email = llm.write_mail(
                                {"role": None, "description": cleaned[:1500]},
                                links,
                                employee_name=t.get("employee"),
                                employee_role=t.get("role"),
                                employee_skills=t.get("skills", []),
                            )
                            st.code(email, language='markdown')
                            out_dir = OUTPUTS_DIR
                            os.makedirs(out_dir, exist_ok=True)
                            title = safe_filename("unparsed-job")
                            fname = f"{title}-{safe_filename(t.get('employee') or 'general')}.md"
                            fpath = os.path.join(out_dir, fname)
                            with open(fpath, 'w', encoding='utf-8') as f:
                                f.write(email)
                            st.success(f"Saved to {fpath}")
                            st.download_button(
                                label="Download email", 
                                data=email, 
                                file_name=fname, 
                                mime="text/markdown",
                                key=f"download_unparsed_{u}_{t.get('employee', 'general')}"
                            )
                            continue
                        for job_idx, job in enumerate(jobs):
                            skills = job.get('skills', []) or (t["skills"] if t["skills"] else [])
                            links = portfolio.query_links(skills)
                            email = llm.write_mail(
                                job,
                                links,
                                employee_name=t.get("employee"),
                                employee_role=t.get("role"),
                                employee_skills=t.get("skills", []),
                            )
                            st.code(email, language='markdown')
                            # Save output
                            out_dir = OUTPUTS_DIR
                            os.makedirs(out_dir, exist_ok=True)
                            title = safe_filename(job.get('role') or job.get('title') or 'job')
                            fname = f"{title}-{safe_filename(t.get('employee') or 'general')}.md"
                            fpath = os.path.join(out_dir, fname)
                            with open(fpath, 'w', encoding='utf-8') as f:
                                f.write(email)
                            st.success(f"Saved to {fpath}")
                            st.download_button(
                                label="Download email", 
                                data=email, 
                                file_name=fname, 
                                mime="text/markdown",
                                key=f"download_job_{u}_{job_idx}_{t.get('employee', 'general')}"
                            )
        except Exception as e:
            st.error(f"An Error Occurred: {e}")


if __name__ == "__main__":
    portfolio = Portfolio()
    st.set_page_config(layout="wide", page_title="Cold Email Generator", page_icon="📧")
    # Ensure outputs folder exists on startup
    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    create_streamlit_app(portfolio)
