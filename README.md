
# djjessejay.ch
djjessejay.ch
@dependabot
## M10-4 Import your data

- [Notion · Obsidian · Paperclip Data Mythos](import-your-data.html)

## M10-46 Anthropic Mythos

- [Anthropic Mythos · IP Codex](anthropic-mythos.html)
- [Cloudflare Worker Assistent](workers/anthropic-mythos-assistant.js)

## M10-72 Recurring Anthropic Mythos

- [Recurring Anthropic Mythos · IP Codex](recurring-anthropic-mythos.html)
- [Recurring Cloudflare Worker Assistent](workers/recurring-anthropic-mythos-assistant.js)

## Abgesicherte Legacy-Auslieferung (Review erforderlich)

- Die vier Mythos-Originalseiten sind über feste Git-Blob- und SHA-256-Werte
  gebunden. Der statische Builder übernimmt drei byteidentisch. Nur die
  Booking-/Musiklinks in `mythos.html` werden umgebogen. `index.html` und
  `home.html` sind neue neutrale Navigation. Genau sechs HTML-Dateien
  gelangen in das Build-Artefakt; SQL, Flash, Medien, PHP, Guestbook,
  Worker und Repository-Metadaten bleiben ausgeschlossen. Keine Quelldatei
  und kein historischer Datensatz wird gelöscht.
- `static.yml`: Pull Requests und Pushes prüfen die sechs Dateien inklusive
  Artefakt-Download und Byte-Readback. **Kein automatisches Deployment.**
  Erst nach menschlichem Review, Abnahme des konkreten Artefakts und Prüfung
  der alten öffentlichen Pfade ist ein manuell bestätigter Workflow auf
  `main` mit `publish_approved=true` zulässig. Die Deploy-Job-Berechtigungen
  existieren ausschließlich in diesem Fall.
- Die konkurrierende Whole-Repo-Jekyll-Pipeline veröffentlicht nichts mehr.
  `cloudflare-pages.yml` erstellt nur einen lokalen CI-Kandidaten und nutzt
  keine Secrets. Das bisherige Projekt `djjessejay` darf nicht ungeprüft
  mit einer Legacy-Teilmenge überschrieben werden. Cloudflare-Projekt,
  Domains, Worker, Access und Rollback separat abnehmen und freigeben.
- Vor einer Freigabe: vier bekannte öffentliche Pfade + neue Navigation,
  kanonische Booking-/Musiklinks, Ausschluss-Probes (HTTP 404), Quell- und
  Artefakt-Hashes, tatsächliche externe Abhängigkeiten; danach live erneut
  prüfen. Ein fehlgeschlagener Build publiziert nichts.
- Rollback: vorherige nachweislich **sichere** Allowlist-Auslieferung (falls
  vorhanden) separat prüfen und nach Freigabe erneut ausliefern. Kein
  Wiederherstellen einer Whole-Repo-Publikation als Standard-Rollback.
  Noch existiert kein produktiver Nachweis; die alten Pages-Inhalte
  können bis zur autorisierten Auslieferung weiterhin erreichbar sein.
  Die Sichtbarkeit der GitHub-Repositorys und historischer Git-Blobs wird
  dadurch nicht geändert. Archivierung und Datenschutzbereinigung sind
  eigenständige Entscheidungen.

Lokal (nur in einem neuen Zielordner):
```sh
python3 -m unittest discover -s scripts -p test_build_mythos_pages.py -v
python3 scripts/build_mythos_pages.py build --out /tmp/mythos-candidate
python3 scripts/build_mythos_pages.py verify --out /tmp/mythos-candidate
```
