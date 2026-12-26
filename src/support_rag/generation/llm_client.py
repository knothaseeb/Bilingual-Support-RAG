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
        max_tokens=1024
    ):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            temperature=temperature,
            max_tokens=max_tokens
        )

        return response.choices[0].message.content