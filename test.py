from utils.audio_processor import process_input
from dotenv import load_dotenv
load_dotenv()
from core.transcriber import transcribe_all



source = "https://youtu.be/SEk-A8OjqBs?si=IAoVuPopC3IY_Qdi"

chunks = process_input(source)

print(transcribe_all(chunks, "hinglish"))