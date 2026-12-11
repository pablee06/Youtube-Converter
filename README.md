# Playlist ZIP Converter

YouTube-Video- oder Playlist-URL eingeben, Audio mit yt-dlp/FFmpeg in MP3 umwandeln und alle erfolgreich verarbeiteten Titel als eine ZIP-Datei laden.

## Optionale Cookie-Datei

Wenn YouTube eine Anmeldung bzw. Bot-Prüfung verlangt, kann im Webformular optional eine von yt-dlp unterstützte `cookies.txt` im Netscape-Format hochgeladen werden. Die Datei wird pro Auftrag in einem temporären Verzeichnis abgelegt, mit Dateirechten `0600` geschützt und direkt nach Ende von yt-dlp gelöscht. Sie wird weder in die ZIP aufgenommen noch dauerhaft gespeichert oder absichtlich protokolliert. Bei Fehlern wird das gesamte Auftragsverzeichnis entfernt.

**Sicherheit:** Eine Cookie-Datei kann den Zugriff auf dein YouTube-Konto ermöglichen. Nur selbst exportierte Cookies verwenden, niemals öffentlich teilen und nach Möglichkeit nach der Verwendung die YouTube-Sitzung abmelden bzw. Cookies widerrufen. Cookies umgehen keine Rechtebeschränkungen und garantieren nicht, dass YouTube Render-Zugriffe zulässt.

## Voraussetzungen
- Python 3.11+
- FFmpeg
- yt-dlp (wird über `requirements.txt` installiert)

## Lokal starten
1. FFmpeg installieren und `ffmpeg` im PATH verfügbar machen.
2. Virtuelle Umgebung erstellen und Abhängigkeiten installieren: `pip install -r requirements.txt`
3. `uvicorn app.main:app --reload` starten.
4. `http://127.0.0.1:8000` öffnen.

## Cloud
Docker-fähigen Webdienst mit dem enthaltenen Dockerfile deployen. `render.yaml` ist eine mögliche Startkonfiguration. Kostenlose Webdienste können schlafen gehen, begrenzte Laufzeit/CPU/RAM haben und sind für große Playlists möglicherweise ungeeignet.

Nur Inhalte verarbeiten, für die du die erforderlichen Rechte bzw. eine Download-Erlaubnis hast und beachte die Nutzungsbedingungen der Plattform. Es gibt keinen API-Key und keine Google-Cloud-Abhängigkeit.
