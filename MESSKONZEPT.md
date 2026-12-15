# Messkonzept meyssens.ch (Umami)

Auftrag Lionel 09.12.2026. Umami 3.5.1, selbst gehostet unter stats.meyssens.ch (`~/ms/statistik`). Ohne Cookies,
ohne Personendaten in Ereignissen. Nicht veröffentlicht (`_config.yml` exclude).

## Grundsätze

- **Keine Personendaten:** keine Formularinhalte, keine E-Mail-Adressen, keine Namen, keine Einwohnerzahl oder Name einer
  Gemeinde, keine IDs (weder Besucher- noch Bestell- oder Konfigurationskennung). Der Bestell-Link `?k=…` wird nie gemeldet.
- **Eigenschaften** nur aus festen Listen (Branche, Paket-Kennung des Katalogs, Prozent, Ort des Knopfs, Sprache) oder
  bereinigt: Kleinbuchstaben, Ziffern, `. _ -`, höchstens 40 Zeichen (`wert()` in `assets/statistik.js`).
- **Feste Knöpfe** tragen `data-umami-event` und `data-umami-event-*` (gesetzt von `build.py`, `statistik_attribute`);
  Umami meldet den Klick selbst. **Zustände** (Konfigurator, Scrolltiefe, Herkunft, Rechner, ausgehende Links) meldet
  `assets/statistik.js` mit `umami.track`. `konfigurator.js` bleibt unverändert, `statistik.js` hört nur zu.
- **Do Not Track** wird respektiert (`data-do-not-track="true"`), nur Domain meyssens.ch zählt (`data-domains`).
  Eigene Besuche: `?statistik=aus` (pro Browser). Werkzeugseiten mit eigener CSP haben keine Statistik.
- **Aufbewahrung:** Umami-Daten 12 Monate (`~/ms/statistik/aufbewahrung.sh`, täglich 04:20 UTC).

## Ereignisse

### 1 Konfigurator-Trichter (`/konfigurator/`, statistik.js)

| Ereignis | Eigenschaften | Wann | Zweck |
|---|---|---|---|
| `konfigurator-1-branche` | `branche`, `vorwahl` (ja/nein) | Branche gewählt (je Wert einmal pro Seitenaufruf) | Einstieg in den Trichter, welche Branchen konfigurieren |
| `konfigurator-1-gemeinde` | `vorwahl` | Zielgruppe «Gemeinde» gewählt | Einstieg Gemeinden (ohne Name, ohne Einwohnerzahl) |
| `konfigurator-2-paket` | `paket` (Katalog-Kennung), `vorwahl` | Baustein angehakt | Welche Bausteine gewählt werden |
| `konfigurator-3-zusatz` | `zusatz` (einrichtung, jahreszahlung, groesse) | Zusatz gewählt | Nutzung von Einrichtung durch uns, Jahreszahlung, grösserer Staffel |
| `konfigurator-4-zusammenfassung` | – | Preis vollständig, «Weiter zur Bestellung» wird aktiv | Wer einen gültigen Preis sieht |
| `anfrage-abgeschickt` | `bereich` (erster Pfadteil) | Anfrageformular (eigener Endpunkt app.meyssens.ch/api/v1/kontakt) gültig abgeschickt, auf jeder Seite | Schritt «Anfrage gesendet» |
| `konfigurator-5-bestellen` | – | Klick auf aktives «Weiter zur Bestellung» (app.meyssens.ch) | Ziel: Bestellung begonnen |

`vorwahl: ja` heisst: Auswahl kam von der Branchenseite (`?branche=`), nicht von einem Klick.

### 2 Branchenseiten (`/branchen/<slug>/`, auch fr/it/en; data-umami-event)

| Ereignis | Eigenschaften | Knopf | Zweck |
|---|---|---|---|
| `branche-einrichten` | `branche`, `ort` (oben, seite, leiste) | «Bestellen und selbst einrichten» → /konfigurator/?branche= | Hauptziel der Branchenseite; welcher Knopf wirkt |
| `branche-preise` | `branche`, `ort` | Links auf /preise/ | Preisinteresse |
| `branche-anfrage` | `branche`, `ort` | «Anfrage senden» / «vormerken» (#anfrage) | Anfrageabsicht |
| `branche-rechner` | `branche` | erste Eingabe im Mini-Rechner (Werte werden nicht gesendet) | Nutzung des Rechners |

### 3 Lesen

| Ereignis | Eigenschaften | Wann | Zweck |
|---|---|---|---|
| `scrolltiefe` | `prozent` (25, 50, 75, 100), `bereich` | je Schwelle einmal pro Seitenaufruf (100 = ab 98 %) | Wie weit Seiten gelesen werden |
| `ratgeber-gelesen` | `artikel` (Slug) | Ratgeber oder Artikel zu 75 % gescrollt und mindestens 30 s sichtbar | Echte Lektüre statt Absprung |

### 4 Herkunft

| Ereignis | Eigenschaften | Wann | Zweck |
|---|---|---|---|
| `herkunft` | `quelle`, `medium`, `kampagne`, `einstieg` | einmal pro Besuch (sessionStorage, Tab) | Kanäle vergleichen: utm_source/utm_medium/utm_campaign; sonst verweisende Domain (`medium` suche oder verweis), sonst `direkt` |

Umami speichert utm_* und die verweisende Seite zusätzlich bei jedem Seitenaufruf (Berichte «UTM» und «Attribution»).
**Regel für Links in Briefen, Mails und QR-Codes:** immer `utm_source` (z. B. `brief`, `mail`, `linkedin`),
`utm_medium` (`print`, `email`, `social`) und `utm_campaign` (z. B. `gemeinden-2026-12`), nur Kleinbuchstaben und Bindestriche,
nie Namen oder Adressen der Empfänger.

### 5 Sprache und ausgehende Klicks

| Ereignis | Eigenschaften | Wann | Zweck |
|---|---|---|---|
| `sprache-wechseln` | `sprache` (de, fr, it, en) | Klick auf die Sprachwahl (data-umami-event; auf Seiten mit Sprachfassungen meldet das Kopfskript aus sprachseiten.py, weil es den Klick abfängt) | Nachfrage nach FR/IT/EN |
| `ausgehend` | `ziel` (nur Domain), `bereich` | Klick auf Link zu anderer Domain (inkl. app.meyssens.ch, demo.meyssens.ch) | Wohin Besucher die Website verlassen |
| `mailto-link` | – | Klick auf E-Mail-Link | Kontaktwunsch |

### 6 Ergänzung 15.12.2026 (Auftrag Lionel)

| Ereignis | Eigenschaften | Wann | Zweck |
|---|---|---|---|
| `konfigurator-ansicht` | `schritt` (1/2), `ansicht` (wer, branche, bausteine, gemeinde) | Ansicht oder Schritt des adaptiven Konfigurators gezeigt (je Kombination einmal pro Seitenaufruf; Signal «ka-schritt» aus konfigurator-schritte.js) | Trichter über die Ansichten |
| `konfigurator-weiter` | `schritt`, `ansicht` | Knopf «Weiter» geklickt | Fortschritt |
| `konfigurator-zurueck` | `schritt`, `ansicht` | Knopf «Zurück» geklickt | Wo Besucher umkehren |
| `konfigurator-abbruch` | `schritt`, `ansicht` | Seite verlassen, nachdem der Konfigurator begonnen wurde, ohne «Bestellen» | Wo Besucher aussteigen |
| `vormerken` | `paket` (Katalog-ID oder Modul, z. B. kanzlei, fristwaechter, baupaket, buero_plus), `bereich` | Klick auf «Bald verfügbar: vormerken» (Branchenseiten, /buero/; data-umami-event) | Nachfrage nach Paketen, die noch nicht bestellbar sind |
| `preise-klick` | `bereich` | Klick auf einen Link zu /preise/ (ohne eigene Knöpfe mit data-umami-event) | Preisinteresse je Bereich |
| `kontakt-klick` | `bereich` | Klick auf einen Link zu Kontakt oder Anfrageformular (#kontakt, #anfrage, #anfrage-bereich, /kontakt/) | Kontaktabsicht |
| `telefon-link` | `bereich` | Klick auf einen tel:-Link (heute ohne Telefonnummer auf der Website, für später) | Telefonkontakt |

Korrektur: Anfrageformulare zählen jetzt als `anfrage-abgeschickt`; bisher meldete jedes Formular wegen des Attributs `data-anfrage` fälschlich `pilotformular-abgeschickt`, das Ziel «Anfrage gesendet» blieb leer.

Ein Branchen-Chip im Konfigurator meldet `konfigurator-1-branche` mit `vorwahl: nein` (gleicher Name wie bisher, je Branche einmal).

### Bestehende Ereignisse (seit 05.12.2026, unverändert)

`gespraech-vereinbaren` (thema), `demo-ansehen`, `beispiele-ansehen`, `paket-klick` (paket), `branche-klick` (branche),
`abacus-anfrage` (thema), `abacus-seite-klick`, `pilotformular-abgeschickt` (Formular /gemeinden/).

## Ziele und Trichter in Umami

Angelegt mit `python3 -I ~/ms/statistik/messkonzept_berichte.py` (idempotent; `--liste` zeigt den Stand). In Umami unter
Website meyssens.ch → «Ziele» bzw. «Trichter».

| Name | Art | Definition |
|---|---|---|
| Ziel: Bestellen geklickt | Ziel | Ereignis `konfigurator-5-bestellen` |
| Ziel: Anfrage gesendet | Ziel | Ereignis `anfrage-abgeschickt` |
| Ziel: Konfigurator geöffnet | Ziel | Pfad `/konfigurator/` |
| Ziel: Einrichten auf Branchenseite | Ziel | Ereignis `branche-einrichten` |
| Ziel: Ratgeber gelesen | Ziel | Ereignis `ratgeber-gelesen` |
| Ziel: Gespräch vereinbaren | Ziel | Ereignis `gespraech-vereinbaren` |
| Trichter: Konfigurator bis Bestellung | Trichter, 60 min | 1-branche → 2-paket → 4-zusammenfassung → 5-bestellen |
| Trichter: Konfigurator mit Zusatz | Trichter, 60 min | 1-branche → 2-paket → 3-zusatz → 4-zusammenfassung → 5-bestellen |
| Trichter: Branchenseite bis Bestellung | Trichter, 60 min | branche-einrichten → /konfigurator/ → 4-zusammenfassung → 5-bestellen |
| Trichter: Konfigurator bis Anfrage | Trichter, 24 h | 1-branche → anfrage-abgeschickt |

| Trichter: Konfigurator-Ansichten | Trichter, 60 min | konfigurator-ansicht (wer) → konfigurator-ansicht (bausteine) → konfigurator-weiter → konfigurator-5-bestellen |
| Ziel: Vormerken | Ziel | Ereignis `vormerken` (Eigenschaft `paket`) |
| Trichter: Vormerken bis Anfrage | Trichter, 60 min | vormerken → anfrage-abgeschickt |

Auswertung nach Branche: im Trichter bzw. unter «Ereignisse» die Eigenschaft `branche` wählen (Umami: Event-Daten).

## Prüfen

- `test_seiten.py` prüft: Attribute auf allen Branchenseiten, nur erlaubte Ereignisnamen, keine verbotenen Eigenschaften.
- Browser-Test mit Umami-Stub (keine echten Daten, 09.12.2026): Branchenseite mit UTM, Scrollen, Rechner, Sprachwechsel, Einrichten, Konfigurator mit Vorwahl, Zusatz, Handauswahl, Bestellen, Gemeinde mit Name/Einwohnerzahl (darf nicht erscheinen), Ratgeber 36 s: 27 Ereignisse, keine verbotenen Inhalte.
