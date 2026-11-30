import os
import httpx


async def generate(prompt: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{os.getenv('OLLAMA_HOST')}/api/generate",
            json={"model": os.getenv("OLLAMA_MODEL"), "prompt": prompt, "stream": False},
            timeout=60.0,
        )
        response.raise_for_status()
        return response.json()
