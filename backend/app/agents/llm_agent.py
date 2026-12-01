import json
import os
from urllib import error, request

from dotenv import load_dotenv

load_dotenv()


class LLMAgent:
    """
    Local LLM agent backed by Ollama.

    The application deliberately uses a local model so that RAG questions
    and autonomous workflow summaries do not require an external LLM API.
    Ollama must be running locally and the selected model must be installed.
    """

    DEFAULT_BASE_URL = "http://127.0.0.1:11434"
    DEFAULT_MODEL = "qwen2.5:3b"
    DEFAULT_TIMEOUT = 60000

    def __init__(self, timeout_ms: int = DEFAULT_TIMEOUT):
        self.base_url = os.getenv("OLLAMA_BASE_URL", self.DEFAULT_BASE_URL).rstrip("/")
        self.MODEL_NAME = os.getenv("OLLAMA_MODEL", self.DEFAULT_MODEL)
        self.timeout_seconds = max(timeout_ms, 1000) / 1000

    def health_check(self) -> dict:
        try:
            req = request.Request(f"{self.base_url}/api/tags", method="GET")
            with request.urlopen(req, timeout=min(self.timeout_seconds, 5)) as response:
                payload = json.loads(response.read().decode("utf-8"))
            models = [item.get("name") for item in payload.get("models", []) if item.get("name")]
            return {
                "available": True,
                "base_url": self.base_url,
                "configured_model": self.MODEL_NAME,
                "installed_models": models,
                "model_installed": self.MODEL_NAME in models,
            }
        except Exception as exc:
            return {
                "available": False,
                "base_url": self.base_url,
                "configured_model": self.MODEL_NAME,
                "installed_models": [],
                "model_installed": False,
                "error": str(exc),
            }

    def generate_response(self, query: str, context: str = "") -> str:
        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        if context and context.strip():
            prompt = f"""
You are the local AI assistant inside an autonomous work management system.

Answer the user's question using ONLY the retrieved knowledge-base context
below. Do not invent facts. If the context is insufficient, say that clearly.

Retrieved context:
{context}

User question:
{query}

Keep the answer concise and practical. When useful, mention the chunk number
that supports the statement, for example [Chunk 2].
"""
        else:
            prompt = f"""
You are the local AI assistant inside an autonomous work management system.
Answer clearly and concisely.

User question:
{query}
"""

        payload = json.dumps({
            "model": self.MODEL_NAME,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.2},
        }).encode("utf-8")

        req = request.Request(
            f"{self.base_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as response:
                result = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Ollama request failed with HTTP {exc.code}: {body}") from exc
        except error.URLError as exc:
            raise RuntimeError(
                f"Local Ollama service is unavailable at {self.base_url}. "
                "Start Ollama and make sure the configured model is installed."
            ) from exc
        except TimeoutError as exc:
            raise RuntimeError("Local Ollama request timed out.") from exc

        response_text = (result.get("response") or "").strip()
        if not response_text:
            raise RuntimeError("Ollama returned an empty response.")

        return response_text
