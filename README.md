# Playlist ZIP Converter

Web-App: YouTube-Video- oder Playlist-URL eingeben, Audio mit yt-dlp/FFmpeg in MP3 umwandeln und alle erfolgreich verarbeiteten Titel als eine ZIP-Datei laden.

## Voraussetzungen
- Python 3.11+
- FFmpeg
- yt-dlp (wird über `requirements.txt` installiert)

## Lokal starten
1. FFmpeg installieren und `ffmpeg` im PATH verfügbar machen.
2. Virtuelle Umgebung erstellen und Abhängigkeiten installieren:
   `python -m venv .venv`
   Windows: `.venv\\Scripts\\activate`
   Linux/macOS: `source .venv/bin/activate`
   `pip install -r requirements.txt`
3. `uvicorn app.main:app --reload` starten.
4. `http://127.0.0.1:8000` öffnen.

## Cloud
Docker-fähigen Webdienst mit dem enthaltenen Dockerfile deployen. `render.yaml` ist eine mögliche Startkonfiguration. Kostenlose Webdienste können schlafen gehen, begrenzte Laufzeit/CPU/RAM haben und sind für große Playlists möglicherweise ungeeignet.

## Rechtliches und Betrieb
Nur Inhalte verarbeiten, für die du die erforderlichen Rechte bzw. eine Download-Erlaubnis hast und beachte die Nutzungsbedingungen der Plattform. Es gibt keinen API-Key und keine Google-Cloud-Abhängigkeit.
Für öffentlichen Betrieb sollten Authentifizierung, Rate-Limits, Größen-/Laufzeitlimits, Job-Queue, temporäre Dateibereinigung und Missbrauchsschutz ergänzt werden.
