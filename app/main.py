from pathlib import Path
from uuid import uuid4
import re, shutil, subprocess, tempfile, zipfile

from fastapi import FastAPI, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).resolve().parent
WORK = Path(tempfile.gettempdir()) / "playlist-zip-converter"
WORK.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Playlist ZIP Converter")

# Erlaubt der GitHub-Pages-Webseite, das Render-Backend aufzurufen.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "music.youtube.com"}

def valid_youtube_url(url: str) -> bool:
    from urllib.parse import urlparse
    try:
        parsed = urlparse(url.strip())
        host = (parsed.hostname or "").lower()
        return parsed.scheme in {"http", "https"} and host in YOUTUBE_HOSTS
    except Exception:
        return False

@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/convert-youtube")
def convert_youtube(url: str = Form(...)):
    url = url.strip()
    if not valid_youtube_url(url):
        raise HTTPException(400, "Bitte einen gültigen YouTube-Video- oder Playlist-Link eingeben.")

    job = WORK / str(uuid4())
    output = job / "audio"
    output.mkdir(parents=True)

    # yt-dlp handles both single videos and playlists. FFmpeg performs the audio conversion.
    command = [
        "yt-dlp",
        "--ignore-errors",
        "--no-warnings",
        "--yes-playlist",
        "--extract-audio",
        "--audio-format", "mp3",
        "--audio-quality", "0",
        "--embed-metadata",
        "--output", str(output / "%(playlist_index)03d - %(title).180B.%(ext)s"),
        "--restrict-filenames",
        url,
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=3600)
    except FileNotFoundError:
        shutil.rmtree(job, ignore_errors=True)
        raise HTTPException(500, "yt-dlp oder FFmpeg ist auf dem Server nicht installiert.")
    except subprocess.TimeoutExpired:
        shutil.rmtree(job, ignore_errors=True)
        raise HTTPException(504, "Die Verarbeitung hat das Zeitlimit überschritten.")

    mp3_files = sorted(output.glob("*.mp3"))
    if not mp3_files:
        detail = (result.stderr or result.stdout or "Keine Audiodatei erstellt.")[-1200:]
        shutil.rmtree(job, ignore_errors=True)
        raise HTTPException(422, "Keine MP3-Dateien erstellt. Details: " + detail)

    zip_path = job / "playlist-mp3.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in mp3_files:
            archive.write(path, arcname=path.name)
        if result.returncode != 0:
            archive.writestr(
                "hinweis.txt",
                "Einige Playlist-Einträge konnten möglicherweise nicht verarbeitet werden. "
                "Nicht verfügbare oder nicht zugängliche Videos wurden übersprungen."
            )

    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename="playlist-mp3.zip",
        background=None,
    )
