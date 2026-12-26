# Supporter-Pack (2,99 €)

Schaltet drei Outfits frei: Schattenwandler, Sonnenuntergang, Tiefsee. Rein optisch, kein Spielvorteil.

**Stand:** unsichtbar. Solange kein echter Link eingetragen ist, sehen Spieler weder Kaufknopf noch gesperrte Supporter-Outfits.

## Einschalten

1. In Stripe einen Payment Link über 2,99 € anlegen.
2. In `js/config.js` bei `SUPPORTER_LINK` eintragen, zum Beispiel `'https://buy.stripe.com/…'`.
3. In Stripe die Erfolgs-Adresse auf `https://DEINE-DOMAIN/?supporter=CODE` setzen.

## Freischalt-Codes

Die Codes stehen absichtlich nicht mehr in dieser Datei. Sie lagen vorher im öffentlichen Repository und sind auch in dessen Verlauf noch lesbar. **Vor dem Verkaufsstart neue Codes festlegen.**

So kommt ein neuer Code ins Spiel: Im Browser auf der Spielseite die Konsole öffnen und ausführen

    let s = 'NEUER-CODE' + 'gestrandet_2024_xK9', h = 0;
    for (const c of s) h = ((h << 5) - h + c.charCodeAt(0)) | 0;
    (h >>> 0).toString(16).padStart(8, '0')

Das Ergebnis in `js/config.js` bei `SUPPORTER_HASHES` eintragen und die alten Werte löschen.

## Grenze dieser Lösung

Die Freischaltung passiert im Browser und lässt sich mit etwas Technikwissen umgehen. Für freiwillige Unterstützung ist das vertretbar. Echter Schutz braucht einen Server, etwa eine Vercel Function mit Stripe-Webhook, die pro Kauf einen eigenen Code ausgibt.
