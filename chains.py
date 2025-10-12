import os
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.exceptions import OutputParserException
from dotenv import load_dotenv

load_dotenv()

class Chain:
    def __init__(self, provider: str = "groq", model: str | None = None):
        """
        Initialize the LLM chain with specified provider and model.
        
        Args:
            provider: One of "groq", "openai", or "anthropic"
            model: Optional model name. If None, uses provider default.
        """
        self.provider = provider
        
        if provider == "groq":
            default_model = "llama-3.3-70b-versatile"
            self.llm = ChatGroq(
                temperature=0, 
                groq_api_key=os.getenv("GROQ_API_KEY"), 
                model_name=model or default_model
            )
        elif provider == "openai":
            # the newest OpenAI model is "gpt-5" which was released August 7, 2025.
            # do not change this unless explicitly requested by the user
            default_model = "gpt-5"
            self.llm = ChatOpenAI(
                temperature=0,
                api_key=os.getenv("OPENAI_API_KEY"),
                model=model or default_model
            )
        elif provider == "anthropic":
            # The newest Anthropic model is "claude-sonnet-4-20250514"
            default_model = "claude-sonnet-4-20250514"
            self.llm = ChatAnthropic(
                temperature=0,
                api_key=os.getenv("ANTHROPIC_API_KEY"),
                model=model or default_model
            )
        else:
            raise ValueError(f"Unsupported provider: {provider}. Choose from: groq, openai, anthropic")

    def extract_job(self, cleaned_text):
        prompt_extract = PromptTemplate.from_template(
            """
            ### SCRAPED TEXT FROM WEBSITE:
            {page_data}
            ### INSTRUCTION:
            The scraped text is from the career's page of a website.
            Your job is to extract the job postings and return them in JSON format containing the following keys: `role`, `experience`, `skills` and `description`.
            Only return the valid JSON.
            ### VALID JSON (NO PREAMBLE):
            """
        )
        chain_extract = prompt_extract | self.llm
        res = chain_extract.invoke(input={"page_data": cleaned_text})
        try:
            json_parser = JsonOutputParser()
            res = json_parser.parse(res.content)
        except OutputParserException:
            raise OutputParserException("Context too big. Unable to parse jobs.")
        return res if isinstance(res, list) else [res]

    def write_mail(self, job, links, employee_name: str | None = None, employee_role: str | None = None, employee_skills: list[str] | None = None):
        prompt_email = PromptTemplate.from_template(
            """
            ### JOB DESCRIPTION:
            {job_description}

            ### INSTRUCTION:
            You are Mohan, a business development executive at AtliQ. AtliQ is an AI & Software Consulting company dedicated to facilitating
            the seamless integration of business processes through automated tools. 
            Over our experience, we have empowered numerous enterprises with tailored solutions, fostering scalability, 
            process optimization, cost reduction, and heightened overall efficiency. 
            Your job is to write a cold email to the client regarding the job mentioned above describing the capability of AtliQ 
            in fulfilling their needs.
            Also add the most relevant ones from the following links to showcase Atliq's portfolio: {link_list}
            If available, you may personalize a line referencing the employee: {employee_name}.
            Employee context (if any): role={employee_role}, skills={employee_skills}
            Remember you are Mohan, BDE at AtliQ. 
            Do not provide a preamble.
            ### EMAIL (NO PREAMBLE):

            """
        )
        chain_email = prompt_email | self.llm
        res = chain_email.invoke({
            "job_description": str(job),
            "link_list": links,
            "employee_name": employee_name or "",
            "employee_role": employee_role or "",
            "employee_skills": ", ".join(employee_skills or []),
        })
        return res.content

if __name__ == "__main__":
    print(os.getenv("GROQ_API_KEY"))
