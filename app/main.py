from pathlib import Path
from uuid import uuid4
import shutil
import subprocess
import tempfile
import zipfile
from urllib.request import urlopen

from fastapi import FastAPI, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

BASE = Path(__file__).resolve().parent
WORK = Path(tempfile.gettempdir()) / "playlist-zip-converter"
WORK.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Playlist ZIP Converter")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "music.youtube.com",
}


def valid_youtube_url(url: str) -> bool:
    from urllib.parse import urlparse

    try:
        parsed = urlparse(url.strip())
        host = (parsed.hostname or "").lower()
        return parsed.scheme in {"http", "https"} and host in YOUTUBE_HOSTS
    except Exception:
        return False


def remove_job(job: Path) -> None:
    shutil.rmtree(job, ignore_errors=True)


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/health")
def health():
    try:
        with urlopen("http://127.0.0.1:4416/ping", timeout=1) as response:
            provider = response.read(512).decode("utf-8", errors="replace")
        return {"status": "ok", "po_token_provider": "ready", "provider": provider}
    except Exception:
        raise HTTPException(503, "PO-token provider is not ready.")


@app.post("/convert-youtube")
def convert_youtube(url: str = Form(...)):
    url = url.strip()
    if not valid_youtube_url(url):
        raise HTTPException(
            400, "Bitte einen gültigen YouTube-Video- oder Playlist-Link eingeben."
        )

    job = WORK / str(uuid4())
    output = job / "audio"
    output.mkdir(parents=True)

    command = [
        "yt-dlp",
        "--ignore-errors",
        "--no-abort-on-error",
        "--no-warnings",
        "--yes-playlist",
        "--extract-audio",
        "--audio-format", "mp3",
        "--audio-quality", "0",
        "--embed-metadata",
        "--restrict-filenames",
        "--force-ipv4",
        "--socket-timeout", "30",
        "--retries", "3",
        "--fragment-retries", "3",
        "--extractor-retries", "3",
        "--retry-sleep", "http:1:3",
        "--js-runtimes", "deno",
        "--remote-components", "ejs:github",
        "--extractor-args", "youtube:player-client=mweb,tv,web_safari",
        "--output", str(output / "%(playlist_index)03d - %(title).180B.%(ext)s"),
        url,
    ]

    try:
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=3600,
            )
        except FileNotFoundError:
            raise HTTPException(
                500, "yt-dlp, Deno oder FFmpeg ist auf dem Server nicht installiert."
            )
        except subprocess.TimeoutExpired:
            raise HTTPException(
                504, "Die Verarbeitung hat das Zeitlimit von 60 Minuten überschritten."
            )

        mp3_files = sorted(output.glob("*.mp3"))
        combined_output = "\n".join(
            part for part in (result.stdout, result.stderr) if part
        )
        error_lines = [
            line.strip()[:400]
            for line in combined_output.splitlines()
            if "ERROR:" in line or "WARNING:" in line
        ]

        if not mp3_files:
            detail = combined_output[-1400:] or "Keine Audiodatei erstellt."
            if "Sign in to confirm" in detail or "not a bot" in detail.lower():
                detail += (
                    "\n\nHinweis: Der automatische PO-Token-Provider ist aktiv, "
                    "aber YouTube kann zusätzlich die Server-IP blockieren. "
                    "Ein PO-Token kann eine IP-Sperre nicht aufheben."
                )
            raise HTTPException(
                422, "Keine MP3-Dateien erstellt. Details: " + detail
            )

        zip_path = job / "playlist-mp3.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in mp3_files:
                archive.write(path, arcname=path.name)

            if error_lines or result.returncode != 0:
                report = [
                    "YouTube-Converter: Verarbeitungsbericht",
                    f"Erfolgreich erstellte MP3-Dateien: {len(mp3_files)}",
                    "Nicht verfügbare oder eingeschränkte Einträge wurden übersprungen.",
                    "",
                    "Meldungen von yt-dlp:",
                    *(error_lines[:60] or [
                        "yt-dlp hat einen Fehlercode zurückgegeben, aber keine Details ausgegeben."
                    ]),
                ]
                archive.writestr(
                    "verarbeitungsbericht.txt", "\n".join(report)
                )

        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename="playlist-mp3.zip",
            background=BackgroundTask(remove_job, job),
        )
    except HTTPException:
        remove_job(job)
        raise
    except Exception:
        remove_job(job)
        raise HTTPException(
            500, "Interner Fehler bei der Verarbeitung. Bitte später erneut versuchen."
        )
