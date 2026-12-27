
import asyncio

from google import genai
from app.config import GEMINI_API_KEY, GEMINI_MODEL


async def main():
    if not GEMINI_API_KEY:
        print("ERROR: Gemini API key is missing.")
        return

    client = genai.Client(api_key=GEMINI_API_KEY)

    try:
        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents="Reply with exactly: Twiggy Genie Gemini connection successful."
        )

        print("Model:", GEMINI_MODEL)
        print("Response:", response.text)
        print("GEMINI CONNECTION: SUCCESS")

    except Exception as error:
        print("GEMINI CONNECTION: FAILED")
        print("Error:", str(error)[:1000])

    finally:
        await client.aio.aclose()


if __name__ == "__main__":
    asyncio.run(main())
