import os
import re
import requests
from pydub import AudioSegment

DOWNLOAD_DIR = "downloades"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def get_youtube_transcript(url: str) -> str:
    """Fetch a YouTube video transcript via FetchTranscript API (avoids cloud IP 403s)."""
    api_key = os.getenv("FETCHTRANSCRIPT_API_KEY")
    if not api_key:
        raise RuntimeError(
            "FETCHTRANSCRIPT_API_KEY is not set. Add it to Streamlit Secrets or .env."
        )

    match = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})", url)
    if not match:
        raise ValueError("Invalid YouTube URL. Please paste a standard video link.")
    video_id = match.group(1)

    resp = requests.get(
        f"https://api.fetchtranscript.com/v1/transcripts/{video_id}",
        headers={"X-API-Key": api_key},
        params={"format": "text"},
        timeout=30,
    )

    if resp.status_code == 404:
        raise RuntimeError(
            "No captions/transcript found for this video. Try another video or upload the file."
        )
    resp.raise_for_status()

    data = resp.json()
    if isinstance(data, str):
        return data.strip()
    if isinstance(data.get("text"), str):
        return data["text"].strip()
    if isinstance(data.get("transcript"), str):
        return data["transcript"].strip()
    if isinstance(data.get("segments"), list):
        return " ".join(seg.get("text", "") for seg in data["segments"]).strip()

    raise RuntimeError("Could not parse transcript from FetchTranscript response.")


def convert_to_mp3(input_path: str) -> str:
    """Convert any audio/video file to lightweight mono 16kHz MP3."""
    output_path = os.path.splitext(input_path)[0] + "_converted.mp3"
    audio = AudioSegment.from_file(input_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    audio.export(output_path, format="mp3", bitrate="64k")
    return output_path


def chunk_audio(audio_path: str, chunk_minutes: int = 10) -> list:
    audio = AudioSegment.from_file(audio_path)
    chunk_ms = chunk_minutes * 60 * 1000
    chunks = []

    for i, start in enumerate(range(0, len(audio), chunk_ms)):
        chunk = audio[start : start + chunk_ms]
        chunk_path = f"{os.path.splitext(audio_path)[0]}_chunk_{i}.mp3"
        chunk.export(chunk_path, format="mp3", bitrate="64k")
        chunks.append(chunk_path)
    return chunks


def process_input(source: str) -> list:
    audio_path = convert_to_mp3(source)
    return chunk_audio(audio_path)
