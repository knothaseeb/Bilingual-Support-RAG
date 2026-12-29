import os

from dotenv import load_dotenv
from groq import Groq


load_dotenv()


class LLMClient:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        self.model = os.getenv("LLM_MODEL")

        if not api_key:
            raise ValueError("GROQ_API_KEY is missing from .env")

        if not self.model:
            raise ValueError("LLM_MODEL is missing from .env")

        self.client = Groq(api_key=api_key)

    def generate_response(
        self,
        system_prompt,
        user_prompt,
        temperature=0.2,
        max_tokens=4096,
        response_format=None
    ):
        request_options = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        if response_format is not None:
            request_options["response_format"] = response_format

        response = self.client.chat.completions.create(
            **request_options
        )

        if not response.choices:
            raise RuntimeError(
                "The language model returned no response choices."
            )

        return response.choices[0].message.content or ""