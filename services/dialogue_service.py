from pathlib import Path

import config as cfg

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


DEFAULT_FALLBACK_TEXT = "Me confused. Brain bonk."
EMPTY_INPUT_TEXT = "Me hear nothing. Tiny silence."
EMPTY_OUTPUT_TEXT = "Me no words. Beep."


class DialogueService:
    """Generate tiny MochatBot-style replies through OpenAI."""

    def __init__(self, client=None, model=None, prompt_path=None):
        self.model = model or cfg.MOCHI_MODEL
        self.prompt_path = Path(prompt_path or "prompts/mochabot_system.txt")
        self.system_prompt = self.prompt_path.read_text(encoding="utf-8")
        self.client = client

    def _create_client(self):
        if OpenAI is None:
            raise RuntimeError("openai package is not installed")
        return OpenAI(api_key=cfg.OPENAI_API_KEY)

    def reply(self, user_text: str) -> str:
        if not user_text or not user_text.strip():
            return EMPTY_INPUT_TEXT

        try:
            if self.client is None:
                self.client = self._create_client()
            response = self.client.responses.create(
                model=self.model,
                instructions=self.system_prompt,
                input=user_text,
                max_output_tokens=25,
                temperature=0.9,
            )
            text = getattr(response, "output_text", "")
            return self._sanitize(text)
        except Exception as exc:
            print(f"[DialogueService] error: {exc}")
            return DEFAULT_FALLBACK_TEXT

    def _sanitize(self, text: str) -> str:
        if not text or not text.strip():
            return EMPTY_OUTPUT_TEXT

        text = " ".join(text.replace("\n", " ").split())
        words = text.split()
        if len(words) > 12:
            text = " ".join(words[:12])
        return text
