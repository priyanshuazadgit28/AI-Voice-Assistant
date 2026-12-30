import os
import re
import shutil
from typing import Any, cast
from urllib.parse import parse_qs, urlparse

# Ensure Homebrew / local binaries (ffmpeg, node) are discoverable before importing pydub
for _bin_dir in ("/opt/homebrew/bin", "/usr/local/bin"):
    if os.path.isdir(_bin_dir) and _bin_dir not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = _bin_dir + os.pathsep + os.environ.get("PATH", "")

import yt_dlp
from pydub import AudioSegment

DOWNLOAD_DIR = 'downloades'
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def download_youtube_audio(url: str) -> str:
    output_path = os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s")
    ydl_opts: dict[str, Any] = {
        "format": "bestaudio/best",
        "outtmpl": output_path,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "192",
            }
        ],
        "quiet": True,
    }
    node_path = shutil.which("node")
    if node_path:
        ydl_opts["js_runtimes"] = {"node": {"path": node_path}}
        ydl_opts["remote_components"] = ["ejs:github"]

    with yt_dlp.YoutubeDL(cast(Any, ydl_opts)) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = os.path.splitext(ydl.prepare_filename(info))[0] + ".wav"
    return filename



def convert_to_wav(input_path: str) -> str:
    """Convert any audio/video file to WAV format using pydub."""
    output_path = os.path.splitext(input_path)[0] + "_converted.wav"
    audio: Any = AudioSegment.from_file(input_path)
    audio = audio.set_channels(1).set_frame_rate(16000) #16khz
    audio.export(output_path, format="wav")
    return output_path



def chunk_audio(wav_path : str , chunk_minutes : int = 10) -> list:
    audio: Any = AudioSegment.from_wav(wav_path)
    chunk_ms = chunk_minutes * 60 * 1000 

    chunks = []

    for i, start in enumerate(range(0,len(audio),chunk_ms)):
        chunk: Any = audio[start : start + chunk_ms]
        chunk_path = f"{wav_path}_chunk_{i}.wav"
        chunk.export(chunk_path , format = "wav")

        chunks.append(chunk_path)
    
    return chunks

def extract_youtube_video_id(url: str) -> str | None:
    """Extract the 11-character YouTube video ID from standard, short, embed, or shorts URLs."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host in ("youtu.be", "www.youtu.be"):
        return parsed.path.lstrip("/").split("/")[0] or None
    if "youtube.com" in host:
        qs_id = parse_qs(parsed.query).get("v")
        if qs_id:
            return qs_id[0]
        match = re.search(r"/(?:embed|shorts|live|v)/([^/?#]+)", parsed.path)
        if match:
            return match.group(1)
    return None


def fetch_youtube_transcript(url: str, language: str = "english") -> str:
    """Fetch captions directly from YouTube (used as a fallback when audio download hits 403)."""
    from youtube_transcript_api import YouTubeTranscriptApi

    video_id = extract_youtube_video_id(url)
    if not video_id:
        raise ValueError(f"Could not extract a YouTube video ID from URL: {url}")

    preferred = (
        ("hi", "en", "en-US", "en-GB")
        if language.lower() == "hinglish"
        else ("en", "en-US", "en-GB", "hi")
    )
    api = YouTubeTranscriptApi()
    try:
        fetched = api.fetch(video_id, languages=preferred)
    except Exception:
        transcript_list = api.list(video_id)
        fetched = next(iter(transcript_list)).fetch()

    text = " ".join(snippet.text.strip() for snippet in fetched if getattr(snippet, "text", "").strip())
    if not text:
        raise RuntimeError("YouTube returned an empty transcript.")
    return text


def process_input(source: str) -> list:
    if source.startswith("http://") or source.startswith("https://"):
        print("Detected YouTube URL. Downloading audio...")
        wav_path = download_youtube_audio(source)
    else:
        print("Detected local file. Converting to WAV...")
        wav_path = convert_to_wav(source)

    print("Chunking audio...")
    chunks = chunk_audio(wav_path)
    print(f"Audio ready — {len(chunks)} chunk(s) created.")
    return chunks


