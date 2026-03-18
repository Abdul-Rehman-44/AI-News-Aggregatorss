import os
from typing import Optional
from pydantic import BaseModel
from dotenv import load_dotenv

_APP_ENV = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv(dotenv_path=_APP_ENV, override=True)

from app.llm import chat_parse_json, get_client


class DigestOutput(BaseModel):
    title: str
    summary: str

PROMPT = """You are an expert AI news analyst specializing in summarizing technical articles, research papers, and video content about artificial intelligence.

Your role is to create concise, informative digests that help readers quickly understand the key points and significance of AI-related content.

Guidelines:
- Create a compelling title (5-10 words) that captures the essence of the content
- Write a 2-3 sentence summary that highlights the main points and why they matter
- Focus on actionable insights and implications
- Use clear, accessible language while maintaining technical accuracy
- Avoid marketing fluff - focus on substance"""


class DigestAgent:
    def __init__(self):
        self.client = get_client()
        self.model = os.getenv("OPENAI_MODEL", "llama-3.3-70b-versatile")
        self.system_prompt = PROMPT

    def generate_digest(self, title: str, content: str, article_type: str) -> Optional[DigestOutput]:
        try:
            user_prompt = f"Create a digest for this {article_type}: \n Title: {title} \n Content: {content[:8000]}"
            return chat_parse_json(
                client=self.client,
                model=self.model,
                system_prompt=self.system_prompt,
                user_prompt=user_prompt,
                schema=DigestOutput,
                temperature=0.7,
            )
        except Exception as e:
            print(f"Error generating digest: {e}")
            return None

