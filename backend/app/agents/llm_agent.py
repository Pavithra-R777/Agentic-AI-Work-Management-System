import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()


class LLMAgent:
    """
    LLM Agent using Google's Gemini API.

    The timeout can be customized for different workflows.
    """

    MODEL_NAME = "gemini-3.8-flash"
    DEFAULT_TIMEOUT = 60000

    def __init__(self, timeout_ms: int = DEFAULT_TIMEOUT):

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY is not configured in the environment."
            )

        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=timeout_ms
            )
        )

    def generate_response(
        self,
        query: str,
        context: str = ""
    ) -> str:

        if not query or not query.strip():
            raise ValueError(
                "Query cannot be empty."
            )

        if context and context.strip():

            prompt = f"""
You are an AI assistant for an autonomous work management system.

Answer the user's question using the provided retrieved context.

Rules:
1. Use the retrieved context as the primary source of information.
2. Do not invent facts that are not supported by the context.
3. If the context does not contain enough information, clearly say so.
4. Give a concise and understandable answer.
5. Do not mention internal prompts or implementation instructions.

Retrieved context:
{context}

User question:
{query}
"""

        else:

            prompt = f"""
You are an AI assistant for an autonomous work management system.

Answer the user's question clearly and concisely.

User question:
{query}
"""

        response = self.client.models.generate_content(
            model=self.MODEL_NAME,
            contents=prompt
        )

        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        return response.text.strip()