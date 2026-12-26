# Gestrandet

Isometrisches 3D-Survival im Browser. Läuft ohne Build-Schritt auf GitHub Pages und als App auf dem Homescreen, nach dem ersten Laden auch offline.

## Lokal starten

Ein Doppelklick auf `index.html` reicht nicht, weil Browser Module nur über einen Webserver laden. Im Ordner:

    python -m http.server 8000

Dann `http://localhost:8000` öffnen.

## Wo finde ich was?

| Ordner / Datei | Inhalt |
|---|---|
| `js/config.js` | **Alle Spielwerte:** Gegenstände, Rezepte, Balance, Orte, Texte der Blätter, Ziele, Erfolge, Outfits |
| `js/game.js` | Regeln: Bauen, Handlungen, Zeit, Wetter, Ereignisse, Enden |
| `js/world.js` | Insel, Höhle, Wasser, Himmel, Licht, Bewuchs |
| `js/player.js`, `js/animals.js` | Figur und Tiere |
| `js/ui.js`, `css/style.css` | Oberfläche |
| `js/story.js` | Logbuch-Einträge und Schlusstexte |
| `js/audio.js` | Musik und Geräusche, vollständig im Browser erzeugt |
| `js/state.js` | Spielstand, Erfolge, Rang |
| `assets/` | Modelle (`models.bin`), Texturen, Icons, Schriften |
| `vendor/` | Three.js r188 (MIT-Lizenz) |
| `blender/` | Python-Skripte, die alle Modelle und Texturen erzeugen. Nicht zum Spielen nötig |
| `archiv/` | Das Spiel vor der Überarbeitung |

Änderst du Dateien in `assets/` oder `vendor/`, erhöhe in `sw.js` die Zahl bei `ASSETS`, sonst behalten Spieler die alten Dateien.

## Lizenzen

Three.js: MIT. Schriften: Saira Stencil One und Barlow Condensed (SIL OFL 1.1), Special Elite (Apache 2.0). Modelle, Texturen, Icons und Ton sind für dieses Projekt entstanden.
