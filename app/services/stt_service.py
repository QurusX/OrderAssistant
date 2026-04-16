import logging
from io import BytesIO
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

class SttService:
    def __init__(self, api_key: str):
        self.client = AsyncOpenAI(api_key=api_key)

    async def transcribe(self, file_bytes: bytes, language: str = "ru") -> str:
        """Распознать речь через официальный Whisper API."""
        try:
            audio_file = BytesIO(file_bytes)
            audio_file.name = "voice.ogg"

            response = await self.client.audio.transcriptions.create(
                model="whisper-1", 
                file=audio_file,
                language=language,
                response_format="text"
            )
            return response.strip()
        except Exception as e:
            logger.error(f"STT transcription failed: {e}")
            raise