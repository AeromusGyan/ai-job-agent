import json
from typing import Optional
import httpx
from config.settings import settings
from core.logger import setup_logger

logger = setup_logger("llm_client")


class LLMClient:
    """Unified LLM wrapper supporting Gemini, OpenAI, Ollama, and heuristic fallback."""

    def __init__(self) -> None:
        self.provider = settings.LLM_PROVIDER

    def is_configured(self) -> bool:
        if self.provider == "gemini":
            return bool(settings.GEMINI_API_KEY)
        if self.provider == "openai":
            return bool(settings.OPENAI_API_KEY)
        if self.provider == "ollama":
            return True
        return False

    def generate_json(self, prompt: str, system_prompt: str = "") -> Optional[dict]:
        """Call the configured LLM and parse a JSON object response. Returns None if unavailable."""
        text = self.generate_text(prompt, system_prompt=system_prompt, json_mode=True)
        if not text:
            return None
        cleaned = text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            logger.warning("Failed to parse LLM JSON output: %s", exc)
            return None

    def generate_text(
        self,
        prompt: str,
        system_prompt: str = "",
        json_mode: bool = False,
    ) -> Optional[str]:
        if self.provider == "heuristic" or not self.is_configured():
            return None

        try:
            if self.provider == "gemini":
                from google import genai
                from google.genai import types

                client = genai.Client(api_key=settings.GEMINI_API_KEY)
                cfg = types.GenerateContentConfig(
                    system_instruction=system_prompt or None,
                    response_mime_type="application/json" if json_mode else "text/plain",
                    temperature=0.2,
                )
                resp = client.models.generate_content(
                    model=settings.GEMINI_MODEL,
                    contents=prompt,
                    config=cfg,
                )
                return resp.text

            if self.provider == "openai":
                from openai import OpenAI

                client = OpenAI(api_key=settings.OPENAI_API_KEY)
                messages = []
                if system_prompt:
                    messages.append({"role": "system", "content": system_prompt})
                messages.append({"role": "user", "content": prompt})
                kwargs = {"model": settings.OPENAI_MODEL, "messages": messages, "temperature": 0.2}
                if json_mode:
                    kwargs["response_format"] = {"type": "json_object"}
                resp = client.chat.completions.create(**kwargs)
                return resp.choices[0].message.content

            if self.provider == "ollama":
                payload = {
                    "model": settings.OLLAMA_MODEL,
                    "prompt": f"{system_prompt}\n\n{prompt}" if system_prompt else prompt,
                    "stream": False,
                }
                if json_mode:
                    payload["format"] = "json"
                r = httpx.post(
                    f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate",
                    json=payload,
                    timeout=45.0,
                )
                r.raise_for_status()
                return r.json().get("response")
        except Exception as exc:
            logger.warning("LLM call failed (%s): %s", self.provider, exc)
            return None

        return None


llm_client = LLMClient()
