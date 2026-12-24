# Offene Fragen aus dem Dezember-Ausbau

Stand 24.12.2026. Hier steht, was nicht ohne dich entschieden werden sollte. Jede Frage hat zwei bis drei Möglichkeiten,
die empfohlene steht zuerst. Nichts davon blockiert den Zweig: Die Seite baut und funktioniert auch ohne Antworten.
Dieses Repo ist öffentlich, diese Liste also auch.

## Zuerst klären (vor dem Zusammenführen)

**1. Darf auf der Seite weiter „Keine Werbung“ stehen?**
Die Datenschutzseite erwähnt in § 3 „Sponsoren-Einblendungen im Spiel“. Der Satz „Keine Werbung“ stand schon vorher auf
der deutschen und englischen Seite und blieb dort stehen, auf den sechs neuen Sprachen fehlt er.
- a) Genauer sagen, was stimmt: „Keine Werbevideos, keine Zwangspausen“.
- b) So lassen, wenn es im Spiel wirklich keine Werbung von außen gibt.
- c) Überall streichen.

**2. Stimmen die Zahlen noch?**
Nationen, Vereine, Klientenzahl, Büro-Stufen und Ähnliches stammen aus dem Stand vor Version 2.0. Aus dem App Store ließ
sich nur Version, Datum und Größe bestätigen.
- a) `_src/data/product.json` einmal mit dem Spiel abgleichen (etwa zehn Werte), dann neu bauen.
- b) Zahlen bis dahin herausnehmen.

**3. Gibt es die Android-App schon?**
Die Datenschutzseite beschreibt sie (§ 12), die FAQ sagen seit Langem „im Moment nicht“. Eins von beidem passt nicht ganz.
- a) Ist sie noch nicht da: FAQ so lassen.
- b) Ist sie da: Link nennen, dann bekommen Startseite und FAQ einen zweiten Knopf.
- c) Die Android-Frage vorerst aus den FAQ nehmen.

## Bilder und Gestaltung

**4. Neue Bildschirmfotos aus Version 2.1.5?**
Die Bilder sind älter als die aktuelle Version, einige sind klein und wurden deshalb nicht mehr verwendet. In manchen
taucht ein Nachname auf, der an einen echten Spieler erinnert; auf der Startseite ist er nicht mehr im Bild.
- a) Acht neue Bilder auf Deutsch und Englisch, dann nach und nach für die anderen Sprachen. Anleitung: `ANLEITUNG.md`, „Bilder“.
- b) Nur die Bilder mit diesem Namen ersetzen.
- c) So lassen.

**5. App-Store-Knopf: eigenes Design oder Apples offizielles Abzeichen?**
Der Knopf ist selbst gestaltet und zeigt den Apfel. Apples Richtlinien sehen das offizielle Abzeichen vor.
- a) Offizielles Abzeichen in allen acht Sprachen einbauen (kostenlos bei Apple herunterladbar).
- b) Eigener Knopf ohne Apfel.
- c) So lassen.

**6. Hinweisleiste von Apple oben in Safari („Im App Store öffnen“)?**
Eine Zeile im Seitenkopf, die iPhone-Nutzern die App anbietet. Sie wurde nicht eingebaut, weil sie ein neuer Dienst wäre.
- a) Erst mit der Datenschutzberatung klären, dann ohne Kampagnenkennung einbauen.
- b) Mit Kampagnenkennung, damit man die Klicks im App Store sieht.
- c) Verzichten.

## Texte und Inhalte

**7. Fehlende Versionshinweise.** Für 2.0, 2.1 und 2.1.3 lag kein Text vor. Die Seite sagt deshalb „die meisten Versionen“.
- a) Die drei Texte aus App Store Connect kopieren und in `_src/data/releases.json` ergänzen.
- b) So lassen.

**8. Andere Spiele beim Namen nennen?** Viele suchen nach „Alternative zu …“ und dem Namen eines bekannten Managerspiels.
- a) Wie jetzt: keine fremden Namen, nur „was ist anders als bei einem Fußballmanager“.
- b) Eine sachliche Wegweiser-Seite („Welches Fußballspiel passt zu dir?“), die auch Spiele nennt, die für manche besser passen.

**9. Siebte weitere Sprache?** Der Auftrag nannte sieben. Laut den App-Store-Daten spricht die App acht Sprachen, also Deutsch,
Englisch und sechs weitere. Die neunte Store-Sprache ist vermutlich britisches Englisch.
- a) Bei sechs bleiben.
- b) Falls die App doch noch eine Sprache kann: Sprache nennen, die Seite dafür entsteht aus einer Textdatei.

**10. Wer schaut über die neuen Sprachen?** Jede wurde von einem zweiten Agenten gegengelesen, nicht von Menschen.
- a) Je einen Spieler aus dem Land bitten, zwei Seiten zu lesen.
- b) So veröffentlichen und auf Rückmeldungen reagieren.
- c) Nur die Sprachen veröffentlichen, die jemand geprüft hat.

## Reichweite außerhalb der Website

**11. Presse und Listen anschreiben?** Google und KI-Assistenten nennen vor allem Spiele, die auf fremden Listenseiten stehen.
Passend wären zum Beispiel lifesimulator.io, footyapps.com, gmgames.org, Pocket Gamer, TapSmart, appgefahren und ifun.
- a) Fünf bis zehn Seiten persönlich anschreiben, die Pressemappe unter `/press/` ist fertig.
- b) Nur die Seiten mit Einreichformular nutzen.
- c) Verzichten.

**12. App-Store-Eintrag überarbeiten?** Die Website kann den Rückgang im App Store nicht allein auffangen. Ein Beispiel: Der
türkische Untertitel nennt „Futbol menajeri“, das kann man auch als Vereinsmanager lesen.
- a) Untertitel, Schlagwörter und erste drei Bilder je Sprache durchgehen.
- b) Nur den türkischen Untertitel ändern.
- c) So lassen.

**13. Suchmaschinen nach dem Zusammenführen anstoßen?**
- a) In der Google Search Console die Sitemap neu einreichen und die acht Startseiten zur Aufnahme vorschlagen, dazu
  `python3 _src/indexnow.py --send` für Bing.
- b) Abwarten.

**14. QR-Code getrennt zählen?** Der QR-Code auf der Startseite (nur am Rechner sichtbar) nutzt dieselbe Kennung wie die Website.
- a) So lassen.
- b) Eigene Kennung, dann sieht man im App Store, ob er genutzt wird. Dafür muss der QR-Code neu erzeugt werden.

## Datenschutzseite: nur aufgefallen, nichts geändert

**15.** Diese Punkte passen beim Lesen nicht ganz zusammen:
- § 2 sagt, es gibt keine Nutzerkonten, § 4 beschreibt die freiwillige Anmeldung mit Apple.
- §§ 2, 6 und 11 erwähnen die Sicherung der Spielstände nicht.
- Das iPad kommt nicht vor.
- Logo, „Zurück“ und Fußzeile führen immer zur englischen Startseite.
- Bei stark vergrößerter Schrift ragt der Text über den Rand.

Möglichkeiten:
- a) Zusammen mit dem offenen Datenschutz-Entwurf prüfen lassen.
- b) Nur die Bedienpunkte (Links, Schriftgröße) ändern, den Text nicht.
