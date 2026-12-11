# Playlist ZIP Converter

FastAPI-Backend mit GitHub-Pages-Frontend. YouTube-Videos und Playlists werden mit yt-dlp in MP3 umgewandelt und als ZIP bereitgestellt.

## Neu: automatische YouTube-Unterstützung ohne Cookie-Upload

- yt-dlp wird bei jedem Docker-Build auf eine aktuelle Version aktualisiert.
- Deno wird als JavaScript-Laufzeit für yt-dlp installiert.
- Der offizielle `bgutil-ytdlp-pot-provider` (Version 2.0.2) wird als lokaler Dienst im selben Container gestartet.
- Das passende yt-dlp-Plugin wird in derselben Python-Umgebung installiert.
- Das Frontend enthält kein Cookie-Upload-Feld mehr.
- Playlist-Einträge, die nicht verfügbar sind, werden übersprungen. Erfolgreiche MP3-Dateien kommen gemeinsam in eine ZIP. Bei Teilerfolgen wird ein `verarbeitungsbericht.txt` beigefügt.

## Deployment auf Render

1. Den Inhalt dieses ZIPs in das Repository `pablee06/Youtube-Converter` übernehmen.
2. Auf Render einen neuen Docker-Deploy auslösen (oder den automatischen Deploy nach dem Git-Push abwarten).
3. Nach erfolgreichem Deploy `https://youtube-converter-esuu.onrender.com/health` öffnen. Die Antwort muss `status: ok` und `po_token_provider: ready` enthalten.
4. Die GitHub-Pages-Webseite kann unverändert auf denselben Backend-Endpunkt zeigen.

## Wichtige Einschränkung

Ein PO-Token hilft bei YouTubes Proof-of-Origin-Prüfungen, garantiert aber nicht, dass YouTube eine Anfrage akzeptiert. Insbesondere IP-basierte Sperren von Rechenzentrums-Servern können weiterhin zu `Sign in to confirm you're not a bot` führen. Der Token-Provider hebt solche IP-Sperren nicht auf.

## Rechtmäßige Nutzung

Nur Inhalte herunterladen, für die eine entsprechende Berechtigung besteht. YouTube-Verfügbarkeit, Altersbeschränkungen, private Playlists und regionale Sperren können die Verarbeitung einschränken.
