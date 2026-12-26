# Gestrandet – Vorgaben fuer Modell- und Audio-Zulieferung
Spiel: duesteres, realistisch anmutendes Insel-Survival (Three.js, iPhone zuerst). Kamera schaut aus 10–20 m schraeg von oben,
Spielfigur ist 1,8 m gross. Stimmung: verwittert, feucht, einsam, 1970er-Flugzeugabsturz im Pazifik. Kein Comic, keine Knallfarben.
Werkzeug: `/home/claude/blend/bl.py` (ZUERST GANZ LESEN) + Beispiel `/home/claude/blend/veg.py`. Ausfuehren: `cd /home/claude/blend && python3 deinskript.py`.
Regeln
- Meter, Z oben, Vorderseite -Y, Ursprung Bodenmitte. `reset(seed)` vor jedem Modell. Teile bauen -> `join` -> `ao(o)` -> `export(name,[o])`.
- Farbe = Textur * Vertexfarbe (linear). Texturen sind schon farbig, also Toene um (.6–1.3) nehmen; 'plain'/'metal' hat keine Textur, dort echte lineare Farben (dunkel, entsaettigt).
- Dreiecke: kleine Bauten 300–1500, grosse Wracks 2500–6000, Gegenstaende 100–700. Alle Teile eines Modells zu EINEM Objekt joinen (mehrere Materialien ok), ausser unten steht "Knoten".
- Liebe zum Detail: schiefe Balken, Seilwicklungen (lash), ungleiche Bretter, fehlende Bleche, Rost, Beulen, Bewuchs. Keine perfekten Quader.
- Jedes Modell mit render(...) ansehen (Read auf das PNG, mehrere in ein Kontaktblatt montieren) und nachbessern, bis es glaubwuerdig aussieht. Nur eigene Dateien anlegen, bl.py nicht aendern (Hilfsfunktionen ins eigene Skript).
- Keine Marken, keine realen Firmenlogos. Rechner hat nur 2 Kerne ohne GPU: Renders klein halten (<=600px, 12–16 Samples).
