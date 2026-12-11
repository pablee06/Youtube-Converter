from pathlib import Path
from uuid import uuid4
import os
import re
import shutil
import subprocess
import tempfile
import zipfile

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

BASE = Path(__file__).resolve().parent
WORK = Path(tempfile.gettempdir()) / "playlist-zip-converter"
WORK.mkdir(parents=True, exist_ok=True)
MAX_COOKIE_BYTES = 2 * 1024 * 1024

app = FastAPI(title="Playlist ZIP Converter")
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


def remove_job(job: Path) -> None:
    shutil.rmtree(job, ignore_errors=True)


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/convert-youtube")
async def convert_youtube(
    url: str = Form(...),
    cookies: UploadFile | None = File(default=None),
):
    url = url.strip()
    if not valid_youtube_url(url):
        raise HTTPException(400, "Bitte einen gültigen YouTube-Video- oder Playlist-Link eingeben.")

    job = WORK / str(uuid4())
    output = job / "audio"
    output.mkdir(parents=True)
    cookie_path = None

    try:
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
        ]

        if cookies is not None and cookies.filename:
            if not cookies.filename.lower().endswith(".txt"):
                raise HTTPException(400, "Die Cookie-Datei muss eine .txt-Datei im Netscape-Format sein.")
            content = await cookies.read(MAX_COOKIE_BYTES + 1)
            if len(content) > MAX_COOKIE_BYTES:
                raise HTTPException(413, "Die Cookie-Datei ist zu groß (maximal 2 MB).")
            if b"Netscape HTTP Cookie File" not in content[:4096] and b"HTTP Cookie File" not in content[:4096]:
                raise HTTPException(400, "Ungültiges Cookie-Format. Erwartet wird das Netscape-Format von yt-dlp.")
            cookie_path = job / "cookies.txt"
            cookie_path.write_bytes(content)
            try:
                os.chmod(cookie_path, 0o600)
            except OSError:
                pass
            command += ["--cookies", str(cookie_path)]

        command.append(url)
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=3600)
        except FileNotFoundError:
            raise HTTPException(500, "yt-dlp oder FFmpeg ist auf dem Server nicht installiert.")
        except subprocess.TimeoutExpired:
            raise HTTPException(504, "Die Verarbeitung hat das Zeitlimit überschritten.")
        finally:
            # Die Zugangsdaten werden unmittelbar nach yt-dlp entfernt, nicht in der ZIP gespeichert.
            if cookie_path is not None:
                cookie_path.unlink(missing_ok=True)

        mp3_files = sorted(output.glob("*.mp3"))
        if not mp3_files:
            detail = (result.stderr or result.stdout or "Keine Audiodatei erstellt.")[-1400:]
            raise HTTPException(422, "Keine MP3-Dateien erstellt. Details: " + detail)

        zip_path = job / "playlist-mp3.zip"
        error_lines = []
        for line in (result.stderr or "").splitlines():
            if "ERROR:" in line or "WARNING:" in line:
                # Cookie-Dateiinhalte werden nicht protokolliert oder in den Bericht übernommen.
                error_lines.append(line[:400])

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in mp3_files:
                archive.write(path, arcname=path.name)
            if error_lines or result.returncode != 0:
                report = [
                    "YouTube-Converter: Verarbeitungsbericht",
                    f"Erfolgreich erstellte MP3-Dateien: {len(mp3_files)}",
                    "Einzelne Einträge konnten möglicherweise nicht verarbeitet werden.",
                    "",
                    "Meldungen von yt-dlp:",
                    *(error_lines[:40] or ["yt-dlp hat einen Fehlercode zurückgegeben, aber keine Details ausgegeben."]),
                ]
                archive.writestr("verarbeitungsbericht.txt", "\n".join(report))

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
        raise HTTPException(500, "Interner Fehler bei der Verarbeitung. Bitte später erneut versuchen.")
