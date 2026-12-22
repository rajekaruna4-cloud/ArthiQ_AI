
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


# Load environment variables
load_dotenv()


# Gemini AI Assistant
def ask(contents, system=None):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY missing. "
            "Please add your API key in the .env file."
        )

    model = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-latest"
    )

    try:

        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=180000,
                api_version="v1beta"
            )
        )

        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.4,
            max_output_tokens=1500
        )

        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=config
        )

        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        return response.text.strip()

    except Exception as e:

        raise RuntimeError(
            f"AI Assistant error: {str(e)}"
        ) from e
