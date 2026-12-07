"""Pakete für Unternehmen (Entscheid Lionel, 24.11.2026; 07.12.2026): Mahnwesen, Anfragen, Wartung und Service, Unterlagen einfordern, Offerten nachfassen.

Preise nur als «ab»; verbindlicher Preis nach einem unverbindlichen Mail- oder Chat-Gespräch (20 Minuten), je nach Aufwand. Mindestlaufzeit 3 Monate für den
Monatsbetrag, danach monatlich kündbar (Entscheid Lionel, 06.12.2026). Anbindung an andere Software: Einrichtung nach Aufwand. Vorher/Nachher sind Beispielrechnungen mit
angenommenen Werten, keine Kundenergebnisse. Seiten baut build.py (paket_seite) mit vorlage_loesung.html.
"""

PAKETE_STAND = "2026-12-07"
PREIS_HINWEIS = "Verbindlicher Preis nach einem kurzen, unverbindlichen Mail- oder Chat-Gespräch (20 Minuten), je nach Aufwand."
START_HINWEIS = "Start nach Auftrag: Einrichtung einmalig, danach Monatsbetrag; den verbindlichen Preis erhalten Sie vorab."
MWST = "Alle Preise in CHF. Endpreise: Meyssens ist nicht MWST-pflichtig, es wird keine MWST verrechnet. Wird Meyssens MWST-pflichtig, werden die Preise zuzüglich der gesetzlichen MWST in Rechnung gestellt."
LAUFZEIT = "Mindestlaufzeit 3 Monate für den Monatsbetrag, danach monatlich kündbar."
ANBINDUNG = "Anbindung an andere Software: Einrichtung nach Aufwand."
# Testläufe (Auftrag Lionel 07.12.2026): schriftliches Angebot vorab, Vertrag zur Auftragsbearbeitung vor dem ersten
# Datenaustausch, Rechnung bei Start; bei Auftrag innert 30 Tagen an die Einrichtung angerechnet.
MAHN_TESTLAUF = "Testlauf 2 Monate für CHF 1'500, bei Auftrag an die Einrichtung angerechnet."
WARTUNG_TESTLAUF = "Testlauf 6 Wochen für CHF 900, bei Auftrag an die Einrichtung angerechnet."
UNTERLAGEN_TESTLAUF = "Testlauf 4 Wochen für CHF 600, bei Auftrag an die Einrichtung angerechnet."
OFFERTEN_TESTLAUF = "Testlauf 4 Wochen für CHF 600, bei Auftrag an die Einrichtung angerechnet."
# Einziger Rechtshinweis zur Fristenwache (keine weiteren Erklärungen zum Pfandrecht)
FRISTEN_HINWEIS = "Fristen werden überwacht, die rechtliche Prüfung bleibt beim Betrieb."

START_WEG = [
    {"symbol": "gespraech", "titel": "Gespräch", "text": "Unverbindliches Mail- oder Chat-Gespräch (20 Minuten): Sie zeigen uns, wie es heute läuft und welche Software Sie nutzen. Video oder Telefon ab 5. Januar 2027."},
    {"symbol": "angebot", "titel": "Vorschlag", "text": "Sie erhalten einen verbindlichen Preis für Einrichtung und Monatsbetrag, je nach Aufwand."},
    {"symbol": "betrieb", "titel": "Start", "text": "Wir richten das Paket ein und prüfen es mit Ihnen an echten Fällen. Danach läuft es, Sie geben frei."},
]

PAKETE = [
    {
        "slug": "mahnwesen", "pfad": "/mahnwesen/", "name": "Mahnwesen", "sitemap": True,
        "kurz": "Erinnerung, Mahnstufen, Zahlungsabgleich und Nachfassen bei offenen Offerten; für Bau und Handwerk mit Fristenwache für das Bauhandwerkerpfandrecht.",
        "titel": "Mahnwesen automatisieren: Paket für KMU | Meyssens",
        "beschreibung": "QR-Rechnung, Zahlungserinnerung, Mahnstufen und Zahlungsabgleich als Paket. Einrichtung ab CHF 3'500. Jetzt Preis anfragen.",
        "h1": "Mahnwesen: offene Rechnungen im Griff",
        "lead": "Offene Rechnungen und offene Offerten in einem Ablauf. Was Ihren Betrieb verlässt, geben Sie frei.",
        "kurzantwort": "Das Paket Mahnwesen erstellt QR-Rechnungen, bereitet Erinnerungen, Mahnungen und Nachfragen zu offenen Offerten als Entwurf vor und ordnet Zahlungen aus dem E-Banking zu, sodass bezahlte Rechnungen aus dem Mahnlauf fallen; Sie geben jede Nachricht frei. Für Bau, Elektro, Schreinerei und Gartenbau gehört eine Fristenwache für das Bauhandwerkerpfandrecht dazu, und ein Testlauf dauert 2 Monate für CHF 1'500, der bei Auftrag angerechnet wird.",
        "testlauf": MAHN_TESTLAUF,
        "einrichtung": "CHF 3'500", "monat": "CHF 290",
        "schritte": [
            {"symbol": "qr", "titel": "Rechnung", "zeile": "2027-018 · CHF 2 400.00", "text": "QR-Rechnung nach SIX-Standard, aus Ihrer Software oder neu erstellt."},
            {"symbol": "eingang", "titel": "Erinnerung", "zeile": "Fällig seit 10 Tagen", "text": "Freundliche Erinnerung als Entwurf, sobald die Frist abläuft."},
            {"symbol": "vorschlag", "titel": "Mahnung", "zeile": "2. Stufe, mit Verzugszins", "text": "Mahnstufen nach Ihren Regeln, mit Verzugszins, wenn Sie das wollen."},
            {"symbol": "zahlung", "titel": "Zahlung eingegangen", "zeile": "Abgeglichen, Mahnlauf gestoppt", "text": "Zahlungen aus dem E-Banking werden den offenen Rechnungen zugeordnet."},
        ],
        "leistungen": [
            ("QR-Rechnung", "Rechnungen mit QR-Zahlteil nach den Vorgaben der SIX, mit Referenz für den automatischen Abgleich."),
            ("Erinnerung", "Freundliche Zahlungserinnerung kurz nach Ablauf der Frist, als Entwurf zur Freigabe."),
            ("Mahnstufen", "Mahnung und letzte Mahnung nach Ihren Fristen; Verzugszins nach Obligationenrecht auf Wunsch."),
            ("Zahlungsabgleich", "Zahlungseingänge aus dem E-Banking (zum Beispiel als camt-Datei) werden zugeordnet; bezahlte Rechnungen fallen aus dem Mahnlauf."),
            ("Offerten nachfassen", "Offene Offerten im Blick, nach 7 und nach 14 Tagen eine kurze Nachfrage als Entwurf zur Freigabe."),
            ("Fristenwache Bauhandwerkerpfandrecht", "Sie tragen pro Baustelle ein, wann die Arbeiten fertig waren. Bei offener Forderung erinnern wir Sie rechtzeitig vor Ablauf der 4 Monate (Art. 839 ZGB). " + FRISTEN_HINWEIS),
        ],
        "beispiel": {
            "annahme": "Annahmen: 80 Rechnungen pro Monat, davon 16 mit Erinnerung und 5 mit Mahnung.",
            "vorher": [("Offene Posten prüfen", "80 × 1 Min.", 80), ("Erinnerungen schreiben", "16 × 8 Min.", 128),
                       ("Mahnungen schreiben", "5 × 12 Min.", 60), ("Zahlungen zuordnen", "80 × 1,5 Min.", 120)],
            "nachher": [("Entwürfe prüfen und freigeben", "21 × 1 Min.", 21), ("Ausnahmen beim Abgleich klären", "8 × 3 Min.", 24)],
        },
        "faq": [
            {"frage": "Was kostet das Paket Mahnwesen?", "antwort": "Einrichtung ab CHF 3'500, Betrieb ab CHF 290 pro Monat, Mindestlaufzeit 3 Monate für den Monatsbetrag, danach monatlich kündbar. " + MAHN_TESTLAUF + " Den verbindlichen Preis nennen wir nach einem unverbindlichen Mail- oder Chat-Gespräch (20 Minuten), je nach Aufwand."},
            {"frage": "Was ist die Fristenwache?", "antwort": "Sie tragen pro Baustelle ein, wann die Arbeiten fertig waren. Bei offener Forderung erinnern wir Sie rechtzeitig vor Ablauf der 4 Monate nach Art. 839 ZGB. " + FRISTEN_HINWEIS},
            {"frage": "Werden Mahnungen ohne mich verschickt?", "antwort": "Nein, ausser Sie wünschen es ausdrücklich. Erinnerungen und Mahnungen entstehen als Entwurf, Sie geben frei."},
            {"frage": "Funktioniert das mit meiner Buchhaltungssoftware?", "antwort": "Das prüfen wir im Gespräch. Die Anbindung an andere Software richten wir nach Aufwand ein; der Preis steht im Vorschlag."},
            {"frage": "Was ist anders als der Mahnlauf meiner Buchhaltung?", "antwort": "Viele Buchhaltungsprogramme mahnen nach festen Regeln und Vorlagen. Bei uns gilt persönliches Nachfassen statt nur Automatik: Jede Erinnerung und Mahnung liegt als Entwurf vor, Sie passen sie bei Bedarf an den Kunden und den Auftrag an und geben sie frei. Bezahlte Rechnungen fallen von selbst aus dem Mahnlauf. Besonders gefragt ist das in Bau, Elektro, Schreinerei und Gartenbau."},
            {"frage": "Wie hoch ist der Verzugszins?", "antwort": "Fünf Prozent pro Jahr nach Art. 104 OR, ausser vertraglich ist mehr vereinbart. Ob und ab welcher Stufe er erscheint, legen Sie fest."},
        ],
        "thema": "Paket Mahnwesen: verbindlicher Preis",
    },
    {
        "slug": "anfragen", "pfad": "/anfragen/", "name": "Anfragen", "sitemap": True,
        "kurz": "Anfrage beantworten in Minuten, Nachfassen und Terminbuchung: Interessenten erhalten rasch eine Antwort und einen Termin.",
        "titel": "Anfragen beantworten: Paket für KMU | Meyssens",
        "beschreibung": "Anfragen in Minuten beantworten, nachfassen und Termine buchen lassen, als Paket. Einrichtung ab CHF 4'500. Jetzt Preis anfragen.",
        "h1": "Anfragen: Antwort in Minuten",
        "lead": "Jede Anfrage erhält rasch eine passende Antwort, offene Anfragen werden nachgefasst, und Interessenten buchen selbst einen Termin. Sie geben frei.",
        "kurzantwort": "Das Paket Anfragen sammelt Anfragen aus Kontaktformular und Postfach, bereitet in Minuten eine Antwort mit Ihren Angaben und Preisen vor und fasst offene Anfragen nach. Interessenten buchen selbst einen freien Termin aus Ihrem Kalender. Antworten und Nachfassen entstehen als Entwurf, Sie geben frei.",
        "einrichtung": "CHF 4'500", "monat": "CHF 390",
        "schritte": [
            {"symbol": "eingang", "titel": "Anfrage", "zeile": "Website, 14:02", "text": "Anfragen aus Formular und E-Mail landen an einem Ort."},
            {"symbol": "vorschlag", "titel": "Antwort", "zeile": "Entwurf bereit, 14:04", "text": "Antwortentwurf mit den passenden Angaben, in Minuten bereit zur Freigabe."},
            {"symbol": "gespraech", "titel": "Nachfassen", "zeile": "Nach 3 Tagen", "text": "Bleibt die Antwort aus, liegt ein Nachfass-Entwurf bereit."},
            {"symbol": "freigabe", "titel": "Termin gebucht", "zeile": "Di, 10:30", "text": "Interessenten wählen selbst einen freien Termin aus Ihrem Kalender."},
        ],
        "leistungen": [
            ("Anfragen sammeln", "Anfragen aus dem Kontaktformular und aus dem Postfach an einem Ort, nach Thema sortiert."),
            ("Antwort in Minuten", "Antwortentwurf mit Ihren Angaben, Preisen und Unterlagen, bereit zur Freigabe."),
            ("Nachfassen", "Freundliches Nachfassen nach Tagen, die Sie festlegen, als Entwurf."),
            ("Terminbuchung", "Freie Termine aus Ihrem Kalender, die Interessenten selbst buchen."),
        ],
        "beispiel": {
            "annahme": "Annahmen: 40 Anfragen pro Monat, davon 20 mit Nachfassen und 15 mit Termin.",
            "vorher": [("Antworten schreiben", "40 × 12 Min.", 480), ("Nachfassen", "20 × 5 Min.", 100), ("Termin abstimmen", "15 × 10 Min.", 150)],
            "nachher": [("Antwortentwürfe prüfen und senden", "40 × 3 Min.", 120), ("Nachfassen freigeben", "20 × 1 Min.", 20), ("Gebuchte Termine bestätigen", "15 × 1 Min.", 15)],
        },
        "faq": [
            {"frage": "Was kostet das Paket Anfragen?", "antwort": "Einrichtung ab CHF 4'500, Betrieb ab CHF 390 pro Monat, Mindestlaufzeit 3 Monate für den Monatsbetrag, danach monatlich kündbar. Den verbindlichen Preis nennen wir nach einem unverbindlichen Mail- oder Chat-Gespräch (20 Minuten), je nach Aufwand."},
            {"frage": "Antwortet ein Programm an meiner Stelle?", "antwort": "Nein. Es bereitet die Antwort vor, Sie oder Ihr Team geben frei. Auf Wunsch können einfache Eingangsbestätigungen direkt gehen."},
            {"frage": "Welcher Kalender lässt sich anbinden?", "antwort": "Das prüfen wir im Gespräch. Die Anbindung an andere Software richten wir nach Aufwand ein; der Preis steht im Vorschlag."},
            {"frage": "Für welche Branchen eignet sich das Paket besonders?", "antwort": "Für Immobilienverwaltungen, Arztpraxen sowie Pflegeheime und Spitex. Die Fachsoftware führt dort Objekte, Patientendaten oder Pflegeleistungen; das Paket ergänzt sie um die Antwort in Minuten, die Terminbuchung durch die Interessenten selbst und das Nachfassen bei offenen Anfragen."},
            {"frage": "Was passiert mit den Daten der Interessenten?", "antwort": "Wir bearbeiten sie in Ihrem Auftrag. Vor dem Start schliessen wir einen Vertrag zur Auftragsbearbeitung ab."},
        ],
        "thema": "Paket Anfragen: verbindlicher Preis",
    },
    {
        "slug": "wartung", "pfad": "/wartung-service/", "name": "Wartung und Service", "sitemap": True,
        "fuer": "Garagen, Sanitär und Heizung, Elektro (Service- und Wartungsverträge)",
        "kurz": "Erinnerung an Wartung und Service mit Terminvorschlag, Reaktivierung und Bewertungsbitte: jede Nachricht als Entwurf zur Freigabe.",
        "titel": "Wartung und Service: Erinnerungen für Betriebe | Meyssens",
        "beschreibung": "Kundinnen und Kunden an Wartung und Service erinnern, mit Terminvorschlag. Jede Nachricht geben Sie frei. Ab CHF 1'500. Jetzt Preis anfragen.",
        "h1": "Wartung und Service: rechtzeitig erinnert",
        "lead": "Wer fällig ist, erhält eine kurze Nachricht mit einem Terminvorschlag. Sie geben jede Nachricht frei.",
        "kurzantwort": "Das Paket Wartung und Service erkennt in Ihrer Kunden- oder Anlagenliste, wer fällig ist, zum Beispiel für Service, Reifenwechsel, MFK-Vorbereitung, Heizungs- oder Boilerwartung, und bereitet eine kurze Erinnerung mit Terminvorschlag per SMS oder E-Mail vor. Dazu kommen Bitten um eine Bewertung an alle Kundinnen und Kunden und, wenn Sie es bestätigen, Nachrichten an frühere Kunden; jede Nachricht geben Sie frei, jede enthält einen Abmeldelink. Einrichtung ab CHF 1'500, Betrieb ab CHF 190 pro Monat, Testlauf 6 Wochen für CHF 900, der bei Auftrag angerechnet wird.",
        "einrichtung": "CHF 1'500", "monat": "CHF 190", "testlauf": WARTUNG_TESTLAUF,
        "schritte": [
            {"symbol": "daten", "titel": "Fällig", "zeile": "Boiler, letzte Wartung 2024", "text": "Fällige Wartungen und Services aus Ihrer Kunden- oder Anlagenliste, nach Ihren Intervallen."},
            {"symbol": "eingang", "titel": "Erinnerung", "zeile": "Zwei Terminvorschläge", "text": "Kurze Erinnerung per SMS oder E-Mail mit Terminvorschlag, als Entwurf zur Freigabe."},
            {"symbol": "freigabe", "titel": "Sie geben frei", "zeile": "Ein Klick", "text": "Sie lesen kurz und geben frei; jede Nachricht enthält einen Abmeldelink."},
            {"symbol": "gespraech", "titel": "Termin bestätigt", "zeile": "Di, 08:00", "text": "Den bestätigten Termin tragen Sie wie gewohnt ein."},
        ],
        "leistungen": [
            ("Erinnerung", "Fällige Wartungen und Services nach Datum der letzten Wartung und Ihren Intervallen, mit Terminvorschlag per SMS oder E-Mail."),
            ("Reaktivierung", "Frühere Kundinnen und Kunden erhalten eine Nachricht, aber nur, wenn Sie bestätigen, dass sie beim Kauf auf die Möglichkeit hingewiesen wurden, Werbung abzulehnen."),
            ("Bewertungsbitte", "Nach dem Termin geht die Bitte um eine Bewertung an alle Kundinnen und Kunden, nie nur an zufriedene."),
            ("Freigabe und Abmeldung", "Jede Nachricht liegt als Entwurf vor, Sie geben frei. Jede enthält einen Abmeldelink; wer sich abmeldet, erhält nichts mehr."),
        ],
        "faq": [
            {"frage": "Was kostet das Paket Wartung und Service?", "antwort": "Einrichtung ab CHF 1'500, Betrieb ab CHF 190 pro Monat, Mindestlaufzeit 3 Monate für den Monatsbetrag, danach monatlich kündbar. " + WARTUNG_TESTLAUF + " Den verbindlichen Preis nennen wir nach einem unverbindlichen Mail- oder Chat-Gespräch (20 Minuten), je nach Aufwand."},
            {"frage": "Welche Daten brauchen Sie?", "antwort": "Eine Liste mit Kunde, Kontakt, Fahrzeug oder Anlage und dem Datum der letzten Wartung, zum Beispiel als Excel- oder CSV-Export aus Ihrem Programm. Die Intervalle legen Sie fest."},
            {"frage": "Wird etwas ohne mich verschickt?", "antwort": "Nein. Jede Erinnerung, Bewertungsbitte und Nachricht an frühere Kunden liegt als Entwurf vor, Sie geben frei. Jede Nachricht enthält einen Abmeldelink."},
            {"frage": "Wen schreiben Sie an?", "antwort": "Kundinnen und Kunden, die bei Ihnen Service oder Wartung beziehen. Frühere Kunden nur, wenn Sie bestätigen, dass sie beim Kauf auf die Möglichkeit hingewiesen wurden, Werbung abzulehnen. Wer keine Nachrichten möchte, wird sofort ausgetragen."},
            {"frage": "Wer erhält die Bitte um eine Bewertung?", "antwort": "Alle Kundinnen und Kunden nach dem Termin, nie nur die zufriedenen. Auch diese Nachricht geben Sie frei."},
            {"frage": "Mein Programm erinnert schon. Brauche ich das?", "antwort": "Wenn Ihr Programm Erinnerungen bereits gut versendet, eher nicht. Das Paket lohnt sich, wenn Sie heute mit Excel, einem Rechnungsprogramm oder von Hand erinnern."},
        ],
        "thema": "Paket Wartung und Service: verbindlicher Preis",
    },
    {
        "slug": "unterlagen", "pfad": "/unterlagen-einfordern/", "name": "Unterlagen einfordern", "sitemap": True,
        "fuer": "Treuhandbüros",
        "kurz": "Fehlende Unterlagen pro Mandant erkennen, freundlich anfordern und nachfassen, bis das Dossier vollständig ist.",
        "titel": "Unterlagen einfordern: Paket für Treuhandbüros | Meyssens",
        "beschreibung": "Fehlende Belege freundlich anfordern und nachfassen, jede Nachricht geben Sie frei. Einrichtung ab CHF 1'500. Jetzt Preis anfragen.",
        "h1": "Unterlagen einfordern: vollständig vor dem Termin",
        "lead": "Für jeden Mandanten wissen Sie, was noch fehlt. Erinnerungen entstehen als Entwurf, Sie geben frei.",
        "kurzantwort": "Das Paket Unterlagen einfordern erstellt für jeden Mandanten eine Liste der Unterlagen, die für Steuererklärung oder Abschluss noch fehlen, zum Beispiel nach dem Vorjahr, und bereitet Anfragen und Erinnerungen als Entwurf vor; Sie prüfen und geben frei. Was eintrifft, wird abgehakt, und die Erinnerungen hören auf. Einrichtung ab CHF 1'500, Betrieb ab CHF 120 pro Monat, Testlauf 4 Wochen für CHF 600, der bei Auftrag angerechnet wird.",
        "einrichtung": "CHF 1'500", "monat": "CHF 120", "testlauf": UNTERLAGEN_TESTLAUF,
        "schritte": [
            {"symbol": "daten", "titel": "Fehlt", "zeile": "Lohnausweise, Kontoauszug", "text": "Der Vergleich mit dem Vorjahr oder Ihrer Checkliste zeigt, was pro Mandant noch fehlt."},
            {"symbol": "eingang", "titel": "Anfrage", "zeile": "Nachricht mit Liste", "text": "Freundliche Anfrage mit der Liste, als Entwurf zur Freigabe."},
            {"symbol": "freigabe", "titel": "Sie geben frei", "zeile": "Ein Klick", "text": "Sie lesen kurz und senden."},
            {"symbol": "zahlung", "titel": "Eingetroffen", "zeile": "2 von 2, vollständig", "text": "Eingetroffene Unterlagen werden abgehakt, die Erinnerungen hören auf."},
        ],
        "leistungen": [
            ("Liste pro Mandant", "Was für Steuererklärung oder Abschluss fehlt, aus Ihrer Vorlage oder dem Vorjahr."),
            ("Anfrage und Erinnerung", "Freundliche Nachricht mit der Liste, als Entwurf zur Freigabe; Erinnerung nach Ihren Abständen."),
            ("Übersicht", "Welche Dossiers vollständig sind und wo es hängt."),
            ("Eingang abhaken", "Eingetroffene Unterlagen werden der Liste zugeordnet, die Erinnerungen hören auf."),
        ],
        "faq": [
            {"frage": "Was kostet das Paket Unterlagen einfordern?", "antwort": "Einrichtung ab CHF 1'500, Betrieb ab CHF 120 pro Monat, Mindestlaufzeit 3 Monate für den Monatsbetrag, danach monatlich kündbar. " + UNTERLAGEN_TESTLAUF + " Den verbindlichen Preis nennen wir nach einem unverbindlichen Mail- oder Chat-Gespräch (20 Minuten), je nach Aufwand."},
            {"frage": "Wird etwas ohne mich verschickt?", "antwort": "Nein. Jede Anfrage und Erinnerung liegt als Entwurf vor, Sie geben frei."},
            {"frage": "Brauche ich ein neues Programm?", "antwort": "Nein. Wir arbeiten mit Ihrer Mandantenliste und Ihren Vorlagen. Ob eine Anbindung an Ihre Software sinnvoll ist, klären wir im Gespräch."},
            {"frage": "Wo liegen die Daten?", "antwort": "Das regeln wir vor dem Start schriftlich in einem Vertrag zur Auftragsbearbeitung, vor dem ersten Datenaustausch."},
        ],
        "thema": "Paket Unterlagen einfordern: verbindlicher Preis",
    },
    {
        "slug": "offerten", "pfad": "/offerten-nachfassen/", "name": "Offerten nachfassen", "sitemap": True,
        "fuer": "Architekturbüros; für Bau, Elektro, Schreinerei und Gartenbau im Paket Mahnwesen enthalten",
        "kurz": "Offene Offerten im Blick behalten und freundlich nachfragen, höchstens zweimal.",
        "titel": "Offerten nachfassen: Paket für Architektur | Meyssens",
        "beschreibung": "Offene Offerten nachfassen, bevor der Auftrag woanders landet. Sie geben jede Nachricht frei. Ab CHF 1'500. Jetzt Preis anfragen.",
        "h1": "Offerten nachfassen: keine Offerte bleibt liegen",
        "lead": "Sie sehen, welche Offerten noch offen sind. Nachfragen entstehen als Entwurf, Sie geben frei.",
        "kurzantwort": "Das Paket Offerten nachfassen zeigt Ihnen, welche Offerten noch ohne Antwort sind, und bereitet nach 7 und nach 14 Tagen eine kurze, persönliche Nachfrage als Entwurf vor; Sie prüfen und geben frei, und bei Antwort oder Auftrag hört das Nachfassen auf. Einrichtung ab CHF 1'500, Betrieb ab CHF 120 pro Monat, Testlauf 4 Wochen für CHF 600, der bei Auftrag angerechnet wird. Für Bau, Elektro, Schreinerei und Gartenbau ist es im Paket Mahnwesen enthalten.",
        "einrichtung": "CHF 1'500", "monat": "CHF 120", "testlauf": OFFERTEN_TESTLAUF,
        "schritte": [
            {"symbol": "daten", "titel": "Offen", "zeile": "Offerte 2027-044, 7 Tage", "text": "Offene Offerten aus Ihrer Software (zum Beispiel als Export) oder aus dem Postfach."},
            {"symbol": "eingang", "titel": "Nachfrage", "zeile": "Kurz und persönlich", "text": "Kurze Nachfrage als Entwurf zur Freigabe, höchstens zweimal."},
            {"symbol": "freigabe", "titel": "Sie geben frei", "zeile": "Ein Klick", "text": "Sie lesen kurz und senden."},
            {"symbol": "gespraech", "titel": "Antwort", "zeile": "Auftrag erteilt", "text": "Bei Antwort, Auftrag oder Absage hört das Nachfassen auf."},
        ],
        "leistungen": [
            ("Übersicht", "Offene Offerten aus Ihrer Software (zum Beispiel als Export) oder aus dem Postfach."),
            ("Nachfrage", "Nach 7 und nach 14 Tagen, höchstens zweimal, als Entwurf zur Freigabe; Abstände nach Ihrem Wunsch."),
            ("Stopp", "Bei Antwort, Auftrag oder Absage hört das Nachfassen auf."),
            ("Monatsübersicht", "Offen, angenommen, abgesagt."),
        ],
        "faq": [
            {"frage": "Was kostet das Paket Offerten nachfassen?", "antwort": "Einrichtung ab CHF 1'500, Betrieb ab CHF 120 pro Monat, Mindestlaufzeit 3 Monate für den Monatsbetrag, danach monatlich kündbar. " + OFFERTEN_TESTLAUF + " Im Paket Mahnwesen ist es enthalten."},
            {"frage": "Wirkt das nicht aufdringlich?", "antwort": "Höchstens zwei kurze Nachfragen, im Ton, den Sie festlegen. Jede Nachricht geben Sie frei."},
            {"frage": "Woher kommen die Offerten?", "antwort": "Aus Ihrer Software (zum Beispiel als Export) oder aus dem Ordner der gesendeten Offerten in Ihrem Postfach. Das klären wir im Gespräch."},
            {"frage": "Wird etwas ohne mich verschickt?", "antwort": "Nein. Jede Nachfrage liegt als Entwurf vor, Sie geben frei."},
        ],
        "thema": "Paket Offerten nachfassen: verbindlicher Preis",
    },
]

# Gemeinden (Entscheid Lionel, 05.12.2026): Festpreis nach Grösse, Rechnung bei Start, 30 Tage Rückerstattung bei
# Nichtgefallen, Laufzeit 12 Monate. Kein Gratis-Pilot mehr (bestehende Zusagen nur auf /gemeinden/, ein Satz).
GEMEINDE_STUFEN = [("bis 5'000 Einwohner", "4'900 Euro pro Jahr"), ("5'001 bis 15'000 Einwohner", "6'900 Euro pro Jahr"),
                   ("über 15'000 Einwohner", "Preis auf Anfrage")]
GEMEINDE_BEDINGUNGEN = ["Festpreis nach Grösse, Rechnung bei Start",
                        "30 Tage Rückerstattung bei Nichtgefallen",
                        "Laufzeit 12 Monate, danach automatische Verlängerung, Kündigung 3 Monate vor Ablauf"]
GEMEINDE_AUSBAU = ("Später als Ausbau möglich: Abläufe für die Verwaltung, zum Beispiel Baugesuche oder Raumreservationen. "
                   "Den Umfang besprechen wir mit Ihnen.")

# --- ENTWURF Auftragserfassung (Auftrag Lionel, 27.11.2026) -------------------------------------------------------------
# Nicht in PAKETE: keine Paketkarte, nicht auf /preise/, nicht unter «Weitere Pakete», nicht in der Sitemap, noindex.
# Zielgruppe: Grosshandel und Industrie, 20 bis 250 Mitarbeitende, rund 30 und mehr Bestellungen pro Tag.
# Keine Konkurrenznamen, Kundenzahlen, Referenzen oder Genauigkeitsprozente. Wirtschaftlichkeit: Annahmen, keine Messwerte.
# Schalter: «verlinkt» zeigt Hinweisstreifen auf /unternehmen/, /automatisierung/ und /preise/ (nur im Entwurfs-Branch an);
# «index» hebt noindex auf und nimmt Seite und Unterseiten in die Sitemap auf. Erst auf Lionels Wort auf True setzen,
# und den Branch nur zusammen mit «index»: True veröffentlichen, sonst verlinken Live-Seiten auf noindex-Seiten.
AE_SCHALTER = {"verlinkt": False, "index": True}  # 06.12.2026: bleibt online, nicht prominent beworben
AE_STAND = "2026-12-05"
AE_STREIFEN = ("Grosshandel und Industrie:", "Bestellungen aus E-Mail und PDF automatisch erfassen und nach Freigabe an Abacus (REST-Schnittstelle; die Lizenz «Abacus API» mit laufenden Kosten kaufen Sie über Ihren Vertriebspartner, die Lizenzkosten nennt Abacus, nicht wir) oder als CSV übergeben.",
               "Zur Auftragserfassung")
# Abacus-Anbindung (Auftrag Lionel, 02.12.2026): REST statt AbaConnect/SOAP. Lizenz «Abacus API» kauft der Kunde über seinen
# Vertriebspartner, der die Schnittstelle aktiviert; die Lizenzkosten nennt Abacus, nicht wir. Testlauf ohne Abacus-Lizenz.
# Kein kostenloser Pilot mehr (05.12.2026): bezahlter Testlauf CHF 1'900, bei Auftrag an die Einrichtung angerechnet.
AE_TESTLAUF_PREIS = "CHF 1'900"
AE_TESTLAUF = ("Testlauf mit 50 bis 100 Ihrer echten Bestellungen für CHF 1'900. Erteilen Sie danach den Auftrag, "
               "rechnen wir die CHF 1'900 an die Einrichtung (ab CHF 7'500) an.")
AE_ANBINDUNG = "Anbindung über die Abacus-Schnittstelle (REST)"
AE_LIZENZ = ("Für die Anbindung braucht Ihr Unternehmen die Lizenz «Abacus API». Sie kaufen sie über Ihren Abacus-Vertriebspartner, "
             "der die Schnittstelle auch aktiviert. Die Lizenz verursacht laufende Kosten; die Lizenzkosten nennt Abacus, nicht wir. Sie sind in unserem Preis nicht enthalten.")
AE_TESTLAUF_ABACUS = ("Der Testlauf läuft ohne Abacus-Lizenz: Das Ergebnis erhalten Sie als geprüfte Liste (Excel oder CSV) und vergleichen es mit Ihrer "
                      "eigenen Erfassung. Den Abacus-Anschluss richten wir erst ein, wenn Sie sich nach dem Testlauf dafür entschieden haben.")

AUFTRAGSERFASSUNG = {
    "slug": "auftragserfassung", "pfad": "/auftragserfassung/", "name": "Auftragserfassung", "entwurf": True,
    "titel": "Auftragserfassung automatisieren: E-Mail und PDF | Meyssens",
    "beschreibung": "Bestellungen aus E-Mail und PDF automatisch erfassen: geprüft, Unklares markiert, nach Freigabe an Abacus "
                    "(REST) oder CSV. Ablauf ansehen.",
    "h1": "Auftragserfassung automatisieren: Bestellungen ohne Abtippen",
    "lead": "Bestellungen kommen per E-Mail und als PDF, und jemand tippt sie Position für Position von Hand ins ERP.",
    "kurzantwort": "Die Auftragserfassung liest Bestellungen aus E-Mails und PDF, gleicht sie mit Ihren Stammdaten ab und übergibt sie nach Freigabe durch Ihr Team als Verkaufsauftrag an Abacus (REST-Schnittstelle) oder als CSV an Ihr ERP. Unklares wird markiert, nichts wird geraten. Heute ist sie ein Prototyp, erprobt mit erfundenen Bestellungen.",
    "fuer": "Für Grosshandel und Industrie mit 20 bis 250 Mitarbeitenden und rund 30 oder mehr Bestellungen pro Tag.",
    "einleitung": "Die Auftragserfassung liest Bestellungen, die per E-Mail oder als PDF eintreffen, gleicht sie mit Ihren Stammdaten ab "
                  "und übergibt sie nach Freigabe durch Ihr Team als Verkaufsauftrag an Abacus, über die Abacus-Schnittstelle (REST), oder als CSV-Datei an Ihr ERP. "
                  "Heute ist sie ein Prototyp, erprobt mit erfundenen Bestellungen; an der Abacus-Installation eines Kunden ist sie noch nicht erprobt. "
                  "Unklares wird markiert, nichts wird geraten, und ohne Freigabe durch Ihr Team geht nichts an Abacus. Ihre Kunden bestellen weiter wie bisher; einen EDI-Anschluss brauchen sie dafür nicht.",
    "schritte": [
        {"symbol": "lesen", "titel": "Gelesen", "zeile": "E-Mail mit PDF, 4 Positionen"},
        {"symbol": "pruefen", "titel": "Geprüft", "zeile": "3 klar, 1 markiert"},
        {"symbol": "freigabe", "titel": "Freigegeben", "zeile": "durch Ihr Team"},
        {"symbol": "daten", "titel": "Übergeben", "zeile": "Abacus (REST) oder CSV"},
    ],
    "ablauf": [
        {"symbol": "lesen", "titel": "Lesen",
         "text": "Bestellungen aus Ihrem Postfach werden gelesen, ob im E-Mail-Text oder als PDF-Anhang: Kunde, Lieferadresse, Artikel, Mengen und Termine."},
        {"symbol": "pruefen", "titel": "Prüfen",
         "text": "Die Angaben werden mit einem Auszug Ihrer Stammdaten abgeglichen, etwa Kunden- und Artikelnummern. Was unklar ist, wird markiert. Nichts wird geraten."},
        {"symbol": "freigabe", "titel": "Freigabe",
         "text": "Ein Mensch in Ihrem Team sieht die markierten Stellen, ergänzt sie und gibt frei. Ohne Freigabe wird nichts übergeben."},
        {"symbol": "daten", "titel": "Übergabe",
         "text": "Nach der Freigabe geht der Auftrag über die Abacus-Schnittstelle (REST) als Verkaufsauftrag an Abacus, für andere ERP als CSV-Datei. "
                 "Die Einheiten stammen aus Ihrem Artikelstamm, die Preise ermittelt Abacus selbst, und jede Bestellung wird nur einmal übergeben."},
    ],
    "vorher": ["E-Mail öffnen, PDF daneben legen", "Jede Position von Hand ins ERP tippen", "Artikelnummern und Einheiten nachschlagen",
               "Tippfehler fallen erst später auf"],
    "nachher": ["Bestellung liegt gelesen und abgeglichen vor", "Unklare Angaben sind markiert, nicht geraten",
                "Ihr Team prüft, ergänzt und gibt frei", "Erst dann geht der Auftrag an Abacus (REST) oder als CSV"],
    # Beispiel mit erfundenen Daten für die Vorschau vor der Freigabe
    "vorschau": {
        "kopf": "Bestellung B-2027-0412 · Beispiel Metallbau AG · Liefertermin 12.02.2027",
        "zeilen": [("1", "40-1180", "Sechskantschraube M8 × 40, verzinkt", "500 Stk.", ""),
                   ("2", "40-1210", "Sechskantmutter M8, verzinkt", "500 Stk.", ""),
                   ("3", "?", "«Unterlagsscheiben M10»", "200 Stk.", "Artikelnummer fehlt, zwei Artikel passen"),
                   ("4", "77-0032", "Kabelbinder 200 mm, schwarz", "10 Pkg.", "")],
        "fuss": "3 Positionen klar, 1 markiert. Übergabe erst nach Freigabe.",
    },
    "testlauf": [
        "Sie wählen 50 bis 100 echte Bestellungen aus Ihrem Alltag aus, gerne auch schwierige. Der Testlauf kostet CHF 1'900; "
        "erteilen Sie danach den Auftrag, rechnen wir den Betrag an die Einrichtung (ab CHF 7'500) an.",
        "Wir verarbeiten sie mit unserem Prototyp, den wir dafür auf Ihre Formate und einen Auszug Ihrer Stammdaten einrichten.",
        "Der Testlauf läuft ohne Abacus-Lizenz und ohne Zugriff auf Ihr Abacus. Das Ergebnis erhalten Sie als geprüfte Liste (Excel oder CSV); Ihr Team vergleicht sie mit der eigenen Erfassung.",
        "Gemessen wird gemeinsam: wie viele Positionen stimmen, wie viele markiert sind, wie viele korrigiert werden mussten und wie lange die Prüfung dauert.",
        "Eine Erkennungsquote versprechen wir vorab nicht. Mit den Zahlen aus dem Testlauf entscheiden Sie, ob Sie einen Vertrag abschliessen. "
        "Den Abacus-Anschluss richten wir erst nach Ihrer Entscheidung ein.",
    ],
    "datenschutz": [
        "Damit die Bestellungen gelesen werden können, werden die Bestelldaten an einen Anbieter von KI-Modellen übermittelt. "
        "Darin können Namen, Adressen und Konditionen Ihrer Kunden stehen.",
        "Wir bearbeiten die Daten in Ihrem Auftrag. Vor dem Testlauf schliessen wir einen Vertrag zur Auftragsbearbeitung ab. "
        "Darin steht, welcher Modellanbieter die Daten erhält, wo sie bearbeitet und wie lange sie gespeichert werden.",
        "Nichts geht ohne Freigabe an Abacus. Ihr Team prüft jede Bestellung und gibt sie frei; erst dann wird sie übergeben. Im Testlauf schreiben wir nichts in Ihr Abacus.",
    ],
    "quellen": [{"titel": "Bundesgesetz über den Datenschutz (DSG), Art. 9: Bearbeitung durch Auftragsbearbeiter (fedlex.admin.ch)",
                 "url": "https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_9"}],
    "einrichtung": "CHF 7'500",
    "stufen": [(20, 490), (40, 890), (60, 1290)],  # bis so viele Aufträge pro Tag: ab CHF pro Monat
    # Wirtschaftlichkeit: alles Annahmen (keine Messwerte, keine Kundenergebnisse); build.py rechnet daraus die Tabelle
    "rechnung": {"tage": 21, "von_hand": 4, "pruefen": 1.5, "stundensatz": 60, "verteilt": 12, "mengen": [10, 20, 30, 40, 60]},
    # Fragen aus der Keyword-Recherche 27.11.2026 (~/ms/unternehmen/seo_auftragserfassung/keywords_serp.md)
    "faq": [
        {"frage": "Wie lassen sich Bestellungen automatisch erfassen?",
         "antwort": "Die Bestellung wird aus der E-Mail oder dem PDF gelesen und mit einem Auszug Ihrer Stammdaten abgeglichen. Was nicht eindeutig ist, wird markiert. Ein Mensch in Ihrem Team prüft und gibt frei; erst dann geht der Auftrag an Ihr ERP, bei Abacus über die Abacus-Schnittstelle (REST), sonst als CSV-Datei."},
        {"frage": "Muss jeder Auftrag von einem Menschen freigegeben werden?",
         "antwort": "Ja. Ihr Team sieht die markierten Stellen, ergänzt sie und gibt frei; erst dann wird der Auftrag übergeben. Jede Bestellung erhält eine eindeutige Referenz, damit sie nicht zweimal in Abacus landet."},
        {"frage": "Wie genau werden Bestellungen gelesen?",
         "antwort": "Das versprechen wir nicht vorab. Im Testlauf (CHF 1'900, bei Auftrag an die Einrichtung angerechnet) messen wir es gemeinsam an 50 bis 100 Ihrer eigenen Bestellungen."},
        {"frage": "Verlassen unsere Bestellungen dabei das Unternehmen?",
         "antwort": "Ja. Zum Lesen werden die Bestelldaten an einen Anbieter von KI-Modellen übermittelt. Vor dem Testlauf schliessen wir einen Vertrag zur Auftragsbearbeitung ab, der Anbieter, Ort der Bearbeitung und Speicherdauer regelt."},
        {"frage": "Lassen sich Bestellungen verschiedener Kunden in unterschiedlichen Formaten verarbeiten?",
         "antwort": "Wir lesen die gängigen Formate (E-Mail, PDF). Wie gut es bei Ihren Formaten funktioniert, messen wir im Testlauf."},
        {"frage": "Ersetzt das EDI oder einen B2B-Shop?",
         "antwort": "Nein. Wo Kunden über EDI oder einen Shop bestellen, bleibt das so. Die Auftragserfassung ist für die Bestellungen, die weiterhin per E-Mail oder PDF kommen."},
        {"frage": "Wie kommt die Bestellung in Abacus?",
         "antwort": "Über die Abacus-Schnittstelle (REST): Nach der Freigabe wird der Verkaufsauftrag in Ihrer Abacus-Auftragsbearbeitung angelegt. " + AE_LIZENZ +
                   " Für andere ERP erstellen wir eine CSV-Datei."},
        {"frage": "Was kostet die automatische Auftragserfassung?",
         "antwort": "Der Testlauf kostet CHF 1'900 und läuft ohne Abacus-Lizenz; bei Auftrag rechnen wir ihn an die Einrichtung an. Einrichtung ab CHF 7'500 und Betrieb ab CHF 490 pro Monat bis 20 Aufträge pro Tag, ab CHF 890 bis 40 und ab CHF 1'290 bis 60 Aufträge pro Tag; darüber Preis auf Anfrage. Monatlich kündbar. "
                   "Nicht enthalten sind die Lizenz «Abacus API» mit ihren laufenden Kosten und der Aufwand Ihres Abacus-Vertriebspartners; die Lizenzkosten nennt Abacus, nicht wir."},
        {"frage": "Gibt es weitere Module, etwa für Reklamationen?",
         "antwort": "Geplant sind Reklamationen und Retouren (Zuordnung zum Lieferschein, Prüfung von Artikel, Menge und Frist, Gutschrift als Entwurf zur Freigabe) "
                    "und als nächstes Modul der Abgleich von Auftragsbestätigungen Ihrer Lieferanten mit der eigenen Bestellung. Diese Module bauen wir mit dem "
                    "ersten Kunden gemeinsam auf; sie sind noch kein fertiges Produkt."},
    ],
    "thema": "Auftragserfassung: Testlauf besprechen",
}

# Abschnitt «Weitere Module» auf /auftragserfassung/ (Auftrag Lionel, 27.11.2026): build.py ae_module()
# Keine Preise für die Module, keine Konkurrenten, keine Prozentzahlen. Beispieldaten erfunden (Prototyp ~/ms/unternehmen/reklamation_prototyp/).
AE_MODULE = {
    "lead": "Die Auftragserfassung ist der Anfang. Dieselben Schritte (lesen, prüfen, freigeben) lassen sich auf weitere Abläufe im Innendienst übertragen.",
    "reklamation": {
        "titel": "Reklamationen und Retouren",
        "text": "Reklamationen aus dem Postfach werden gelesen und dem richtigen Lieferschein zugeordnet. Artikel, Menge und Meldefrist werden geprüft, "
                "und eine Gutschrift oder Ersatzlieferung liegt als Entwurf bereit.",
        "regel": "Nichts wird ohne Freigabe gebucht. Ob ein Fall aus Kulanz übernommen wird, entscheidet ein Mensch in Ihrem Team.",
        "schritte": [
            {"symbol": "eingang", "titel": "Reklamation", "zeile": "E-Mail mit PDF"},
            {"symbol": "lesen", "titel": "Gelesen", "zeile": "Artikel, Menge, Wunsch"},
            {"symbol": "vorschlag", "titel": "Lieferschein", "zeile": "gefunden"},
            {"symbol": "pruefen", "titel": "Geprüft", "zeile": "Artikel, Menge, Frist"},
            {"symbol": "freigabe", "titel": "Gutschrift", "zeile": "Entwurf zur Freigabe"},
        ],
        "mail": ["Von: einkauf@beispiel-sanitaer.example", "Betreff: Lieferung LS-27-0318 beschädigt", "Anhang: Schadensprotokoll.pdf", "",
                 "Guten Tag", "Bei Ihrer Lieferung [[Frist|vom Montag]] waren [[Menge|zwei]] [[Artikel|Kartuschen Silikon transparent]] im Karton kaputt. "
                 "Das Schadensprotokoll liegt bei. Bitte schreiben Sie uns die zwei Stück gut.", "", "Freundliche Grüsse, Beispiel Sanitär AG"],
        # [[Marke|Text]]: erkannte Stelle, wird in der Animation in dieser Reihenfolge markiert
        "marken": ["Artikel", "Menge", "Frist"],
        "pruefung": [("Lieferschein", "LS-27-0318 vom 08.02.2027", "gefunden"),
                     ("Artikel", "30-1002 Silikon sanitär transparent, 310 ml", "geliefert: 24 Stk."),
                     ("Menge", "2 Stk.", "nicht mehr als geliefert"),
                     ("Grund", "Transportschaden, Schadensprotokoll liegt bei", "innert Meldefrist")],
        "entwurf": "Gutschrift-Entwurf: 2 Stk. × CHF 7.50 = CHF 15.00",
        "fuss": "Entwurf, nicht gebucht. Wartet auf Freigabe.",
        "stempel": "Entwurf, nicht gebucht",
        "stempel_frei": "Freigegeben",
        "knopf": "Freigabe durch Mensch",
        "fuss_frei": "Von einem Menschen im Team freigegeben. Erst jetzt wird gebucht.",
    },
    "lieferanten": {
        "titel": "Bestätigungen von Lieferanten",
        "text": "Als nächstes Modul: Auftragsbestätigungen Ihrer Lieferanten mit der eigenen Bestellung abgleichen und Abweichungen bei Termin, Menge und Preis melden.",
    },
    "hinweis": "Diese Module bauen wir mit dem ersten Kunden gemeinsam auf. Sie sind noch kein fertiges Produkt und werden noch nicht einzeln angeboten.",
}

# Unterseiten zur Auftragserfassung (Entwurf, 600 bis 900 Wörter): build.py entwurf_auftragserfassung()
AE_ARTIKEL = [
    {
        "slug": "bestellungen-automatisch-erfassen", "pfad": "/auftragserfassung/bestellungen-automatisch-erfassen/", "geprueft": "2026-11-27",
        "aktualisiert": "2026-12-05", "kurzantwort": "Bestellungen per E-Mail und PDF erfassen Sie automatisch, indem sie gelesen, mit einem Auszug Ihrer Stammdaten abgeglichen und unklare Angaben markiert statt geraten werden. Ein Mensch in Ihrem Team prüft die markierten Stellen und gibt frei. Erst dann geht der Auftrag an Ihr ERP, bei Abacus über die Abacus-Schnittstelle (REST), bei anderen Systemen als CSV-Datei.",
        "faq": [
            {"frage": "Müssen unsere Kunden anders bestellen als heute?", "antwort": "Nein. Ihre Kunden bestellen weiter wie bisher per E-Mail oder PDF; einen EDI-Anschluss brauchen sie dafür nicht."},
            {"frage": "Kann ein Auftrag ohne unsere Kontrolle ins ERP gelangen?", "antwort": "Nein. Ohne Freigabe durch Ihr Team wird nichts übergeben, und jede Bestellung erhält eine eindeutige Referenz, damit sie nicht zweimal im ERP landet."},
            {"frage": "Funktioniert das auch, wenn wir nicht mit Abacus arbeiten?", "antwort": "Ja. Für andere ERP, die CSV einlesen, erstellen wir nach der Freigabe eine CSV-Datei."},
            {"frage": "Wie zuverlässig werden unsere Bestellungen gelesen?", "antwort": "Eine Erkennungsquote versprechen wir vorab nicht. Im Testlauf für CHF 1'900 messen wir es gemeinsam an 50 bis 100 Ihrer echten Bestellungen; erteilen Sie danach den Auftrag, rechnen wir den Betrag an die Einrichtung (ab CHF 7'500) an."},
            {"frage": "Wie weit ist die Lösung heute?", "antwort": "Sie ist ein Prototyp, erprobt mit erfundenen Bestellungen. Für den Testlauf richten wir ihn auf Ihre Formate und einen Auszug Ihrer Stammdaten ein."},
        ],
        "kurztitel": "Bestellungen automatisch erfassen",
        "kurz": "Ablauf von der E-Mail bis zur Freigabe und die typischen Fehlerquellen.",
        "titel": "Bestellungen automatisch erfassen: Ablauf | Meyssens",
        "beschreibung": "Bestellungen per E-Mail und PDF automatisch erfassen: Ablauf in vier Schritten, typische Fehlerquellen und ein Beispiel. Jetzt lesen.",
        "h1": "Bestellungen per E-Mail und PDF automatisch erfassen",
        "lead": "Nicht jede Bestellung kommt über EDI oder einen Shop. Trifft sie als E-Mail oder PDF ein, muss jemand sie ins ERP übertragen. "
                "Hier steht, wie das automatisch geht und wo die Fehler entstehen.",
        "thema": "Bestellungen automatisch erfassen",
        "abschnitte": [
            {"id": "warum", "label": "Ausgangslage", "h2": "Warum Bestellungen per E-Mail und PDF bleiben", "absaetze": [
                "Kunden bestellen so, wie es für sie einfach ist: als Text in der E-Mail, als PDF aus ihrem eigenen ERP oder als Scan eines ausgefüllten Formulars. "
                "Jeder Kunde hat dabei seinen eigenen Aufbau, seine eigenen Artikelnummern und seine eigene Art, Mengen und Termine anzugeben.",
                "Der strukturierte Weg wäre EDI. Dafür müssen beide Seiten ein Format vereinbaren, etwa EDIFACT oder openTRANS, und sich gegenseitig eindeutig "
                "identifizieren, zum Beispiel mit einer GLN von GS1. Das lohnt sich nicht für jeden Kunden. Deshalb bleibt ein Teil der Bestellungen "
                "unstrukturiert, und jemand tippt sie Position für Position ab."]},
            {"id": "ablauf", "label": "Ablauf", "h2": "Der Ablauf in vier Schritten", "absaetze": [
                "Eine automatische Auftragserfassung ersetzt das Abtippen, nicht die Kontrolle. Sie arbeitet in vier Schritten:"],
             "liste": [
                "Lesen: Die Bestellung wird aus dem E-Mail-Text oder dem PDF-Anhang gelesen. Kunde, Lieferadresse, Bestellnummer, Positionen, Mengen, Einheiten und Termine werden in Felder übertragen.",
                "Prüfen: Die Felder werden mit einem Auszug Ihrer Stammdaten abgeglichen, also mit Kundennummern, Artikelnummern und Einheiten. Was nicht eindeutig passt, wird markiert, ebenso eine Lieferadresse, die von der Kundenadresse abweicht.",
                "Freigabe: Ein Mensch in Ihrem Team sieht die markierten Stellen, ergänzt sie und gibt frei. Ohne Freigabe wird nichts übergeben.",
                "Übergabe: Erst nach der Freigabe geht der Auftrag an Ihr ERP, bei Abacus über die Abacus-Schnittstelle (REST; dafür braucht Ihr Unternehmen die Lizenz «Abacus API» von Ihrem Vertriebspartner; sie verursacht laufende Kosten, die Lizenzkosten nennt Abacus, nicht wir), bei anderen Systemen zum Beispiel als CSV-Datei."],
             "nach_liste": [
                "Entscheidend ist der zweite Schritt. Ein Programm, das bei Unklarheiten rät, spart beim Erfassen Zeit und kostet sie später bei Lieferung, Rechnung und Gutschrift wieder."]},
            {"id": "fehlerquellen", "label": "Fehlerquellen", "h2": "Typische Fehlerquellen, von Hand und automatisch", "absaetze": [
                "Die meisten Fehler entstehen an denselben Stellen, egal ob von Hand oder automatisch erfasst wird. Darauf muss die Prüfung achten:"],
             "liste": [
                "Artikelnummern: Viele Kunden bestellen mit ihren eigenen Nummern. ERP-Systeme führen dafür eigene Felder für die Artikelnummer des Kunden, und auch openTRANS trennt die Nummer des Käufers von der des Lieferanten. Fehlt die Zuordnung, ist die Position unklar.",
                "Einheiten: «10» kann zehn Stück oder zehn Kartons bedeuten. Die bestellte Einheit muss zur Verkaufseinheit im ERP passen.",
                "Termine: «Lieferung bis Freitag» kann den gewünschten oder den spätesten Termin meinen. Der Standard eORDERS kennt dafür mehrere Datumsarten; im freien Text fehlt diese Unterscheidung.",
                "Gescannte Bestellungen: Bei Scans und Faxen hängt die Texterkennung stark von der Bildqualität ab. Schlecht lesbare Stellen müssen markiert werden, nicht geschätzt.",
                "Freitext: Hinweise wie «wie letztes Mal, aber doppelt» oder eine abweichende Lieferadresse stehen oft nur im E-Mail-Text und nicht im PDF.",
                "Doppelte Bestellungen: Wird eine Bestellung erneut gesendet, darf sie nicht zweimal im ERP landen. Die Bestellnummer des Kunden hilft beim Abgleich."]},
            {"id": "beispiel", "label": "Beispiel", "h2": "Beispiel aus unserem Prototyp", "beispiel": True, "absaetze": [
                "Die Vorschau zeigt eine Bestellung mit vier Positionen, mit erfundenen Daten. Drei Positionen passen eindeutig zu den Stammdaten. "
                "Bei der dritten steht nur «Unterlagsscheiben M10», ohne Artikelnummer, und zwei Artikel kommen in Frage. "
                "Diese Position wird markiert und nicht geraten. Die Mitarbeiterin im Verkaufsinnendienst wählt den richtigen Artikel, dann gibt sie die Bestellung frei."]},
            {"id": "einfuehrung", "label": "Einführung", "h2": "Worauf es bei der Einführung ankommt", "liste": [
                "Stammdaten: Ohne aktuellen Auszug mit Kunden, Artikeln und Einheiten gibt es keinen verlässlichen Abgleich.",
                "Regeln: Sie legen fest, was als unklar gilt, etwa fehlende Artikelnummern, ungewöhnliche Mengen oder neue Lieferadressen.",
                "Messung: Gemessen wird mit echten Bestellungen, wie viele Positionen stimmen, wie viele markiert sind und wie lange die Prüfung dauert.",
                "Datenschutz: Werden Bestelldaten an einen Anbieter von KI-Modellen übermittelt, braucht es einen Vertrag zur Auftragsbearbeitung."]},
        ],
        "quellen": [
            {"titel": "SAP Help: Customer-Material Information (Kundenmaterialnummer)", "url": "https://help.sap.com/saphelp_46c/helpdata/EN/dd/55f940545a11d1a7020000e829fd11/content.htm"},
            {"titel": "Microsoft Learn: Artikelreferenzen in Business Central", "url": "https://learn.microsoft.com/de-de/dynamics365/business-central/inventory-how-use-item-cross-refs"},
            {"titel": "Fraunhofer IAO: openTRANS", "url": "https://www.digital.iao.fraunhofer.de/de/publikationen/OpenTRANS21.html"},
            {"titel": "GS1: eORDERS, Einführung", "url": "https://www.publikationen.gs1-germany.de/Complete/eEurope_english/orders/english/introduction/introduction.htm"},
            {"titel": "GS1 Switzerland: GLN", "url": "https://www.gs1.ch/de/produkte-dienstleistungen/gln"},
            {"titel": "Tesseract OCR: Improving the quality of the output", "url": "https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html"},
        ],
    },
    {
        "slug": "abacus-auftraege-importieren", "pfad": "/auftragserfassung/abacus-auftraege-importieren/", "geprueft": "2026-12-02",
        "aktualisiert": "2026-12-05", "kurzantwort": "Aufträge importieren Sie in Abacus über dessen REST-Schnittstelle, die «Abacus API»: Jeder Verkaufsauftrag wird mit Kopf und Positionen einzeln angelegt, erst nach Freigabe durch Ihr Team. Voraussetzung ist die Lizenz «Abacus API» mit laufenden Kosten, die Sie über Ihren Abacus-Vertriebspartner kaufen; die Lizenzkosten nennt Abacus, nicht wir.",
        "faq": [
            {"frage": "Was kostet die Anbindung an Abacus insgesamt?", "antwort": "Bei uns: Einrichtung ab CHF 7'500 und Betrieb ab CHF 490 pro Monat bis 20 Aufträge pro Tag, ab CHF 890 bis 40 und ab CHF 1'290 bis 60 Aufträge pro Tag, darüber Preis auf Anfrage, monatlich kündbar. Dazu kommen die Lizenz «Abacus API» mit ihren laufenden Kosten und der Aufwand Ihres Abacus-Vertriebspartners; die Lizenzkosten nennt Abacus, nicht wir."},
            {"frage": "Läuft die Anbindung bereits bei einer Abacus-Installation?", "antwort": "Nein. Die Lösung ist heute ein Prototyp, erprobt mit erfundenen Bestellungen; die Zuordnung der Felder prüfen wir vor dem Anschluss zusammen mit Ihrem Abacus-Vertriebspartner an Ihrer Installation."},
            {"frage": "Wer richtet den Zugang zu unserem Abacus ein?", "antwort": "Ihr Abacus-Vertriebspartner aktiviert die Schnittstelle und richtet einen Service-User mit Client-ID und Client-Secret ein, mit Rechten nur für das, was die Anbindung braucht."},
            {"frage": "Kann etwas ohne unser Zutun in Abacus landen?", "antwort": "Nein. Ihr Team prüft jede Bestellung und gibt sie frei, erst dann wird sie übergeben; im Testlauf schreiben wir nichts in Ihr Abacus."},
            {"frage": "Verlassen unsere Bestelldaten dabei das Unternehmen?", "antwort": "Ja. Zum Lesen werden die Bestelldaten an einen Anbieter von KI-Modellen übermittelt; vor dem Testlauf schliessen wir einen Vertrag zur Auftragsbearbeitung ab, der Anbieter, Ort der Bearbeitung und Speicherdauer regelt."},
        ],
        "kurztitel": "Aufträge an Abacus übergeben",
        "kurz": "Anbindung über die Abacus-Schnittstelle (REST): Lizenz, Vertriebspartner, Freigabe und Schutz vor Doppelversand.",
        "titel": "Aufträge in Abacus importieren: REST-API | Meyssens",
        "beschreibung": "Verkaufsaufträge über die Abacus-Schnittstelle (REST) anlegen: Lizenz «Abacus API», Freigabe, Einheiten, Doppelversand. Jetzt lesen.",
        "h1": "Aufträge in Abacus importieren: über die REST-Schnittstelle",
        "lead": "Wer Bestellungen automatisch erfasst, muss sie am Ende in die Abacus-Auftragsbearbeitung bringen. "
                "Wir setzen dafür auf die REST-Schnittstelle von Abacus. Hier steht, wie die Anbindung funktioniert, was sie voraussetzt und worauf wir achten.",
        "thema": "Aufträge an Abacus übergeben",
        "abschnitte": [
            {"id": "rest", "label": "REST-Schnittstelle", "h2": "Der Weg: Verkaufsaufträge über die Abacus-Schnittstelle (REST)", "absaetze": [
                "Abacus bietet eine REST-Schnittstelle an, die «Abacus API». Für die Auftragsbearbeitung gibt es darin einen eigenen Bereich für Verkaufsaufträge. "
                "Darüber wird ein Auftrag mit Kopf und Positionen direkt angelegt: Kundennummer, Auftragsdatum, Liefertermin, Bestellnummer des Kunden, Artikelnummern und Mengen.",
                "Wir bauen die Anbindung über diese Schnittstelle: Jeder Auftrag wird einzeln und erst nach Ihrer Freigabe angelegt, "
                "nicht als Sammeldatei eingelesen.",
                "Der Zugriff läuft über einen Service-User mit Client-ID und Client-Secret. Ihn richtet Ihr Abacus-Vertriebspartner in Ihrer Installation ein, "
                "mit Rechten nur für das, was die Anbindung braucht."]},
            {"id": "lizenz", "label": "Lizenz", "h2": "Voraussetzung: die Lizenz «Abacus API»", "absaetze": [
                AE_LIZENZ,
                "Ohne diese Lizenz schreiben wir keinen Auftrag in Ihr Abacus. Was sie für Ihre Installation kostet und ab wann sie aktiviert werden kann, "
                "erfahren Sie von Ihrem Vertriebspartner. Diese Kosten kommen zu unserer Einrichtung und dem Monatsbetrag hinzu."]},
            {"id": "pilot", "label": "Testlauf", "h2": "Der Testlauf braucht noch keine Abacus-Lizenz", "absaetze": [
                AE_TESTLAUF_ABACUS + " " + AE_TESTLAUF,
                "So sehen Sie zuerst, wie gut die Erfassung bei Ihren Bestellungen funktioniert, bevor Kosten bei Abacus oder Ihrem Vertriebspartner entstehen."]},
            {"id": "regeln", "label": "Regeln", "h2": "Vier Regeln für die Übergabe an Abacus", "absaetze": [
                "Über die Schnittstelle entsteht sofort ein Auftrag in Ihrer Auftragsbearbeitung. Deshalb gelten für die Übergabe feste Regeln:"],
             "liste": [
                "Freigabe vor dem Senden: Ein Mensch in Ihrem Team prüft jede Bestellung und gibt sie frei. Ohne Freigabe wird nichts an Abacus gesendet.",
                "Einheiten aus dem Artikelstamm: Die Einheit jeder Position kommt aus Ihrem Artikelstamm, nie aus einer Vermutung. Passt eine bestellte Einheit, "
                "etwa «Pak» oder «Paar», zu keiner Verkaufseinheit, wird die Position markiert. Eine falsche Einheit würde die Menge um ein Vielfaches verfälschen.",
                "Schutz vor Doppelversand: Jede Bestellung erhält eine eindeutige Referenz, die mit dem Auftrag an Abacus geht. Was schon übergeben wurde, "
                "wird kein zweites Mal gesendet, auch wenn der Kunde dieselbe Bestellung erneut schickt. Fehlt die Bestellnummer, vergleichen wir Absender, "
                "Artikel und Mengen der letzten 14 Tage; bei gleichem Inhalt geht nichts an Abacus, bis Ihr Team entschieden hat.",
                "Preise aus Abacus: Wir übergeben Artikel und Mengen, keine Preise. Preise und Rabatte ermittelt Abacus selbst aus Ihren Stammdaten und Konditionen."],
             "nach_liste": ["Dazu kommen die Grenzen der Felder: Hinweise zur Bestellung werden auf die Länge gekürzt, die Abacus zulässt, und der vollständige Text bleibt bei uns nachvollziehbar."]},
            {"id": "edi", "label": "EDI", "h2": "EDI: wenn Kunden strukturiert bestellen", "absaetze": [
                "Abacus nennt für Bestellungen den elektronischen Datenaustausch mit Formaten wie EDIFACT, openTRANS und cXML. Für die Einführung braucht es unter anderem "
                "eine GLN von GS1 und die Einrichtung durch den Vertriebspartner. Das passt für Kunden, die selbst EDI senden können. "
                "Für Bestellungen, die weiterhin als E-Mail oder PDF kommen, braucht es einen Schritt davor, der sie liest und prüft."]},
            {"id": "csv", "label": "CSV", "h2": "Und was ist mit CSV?", "absaetze": [
                "Für Abacus brauchen Sie keine Importdatei: Der Auftrag geht nach der Freigabe über die Schnittstelle. "
                "Eine CSV-Datei erstellen wir für andere ERP, die CSV einlesen, und im Testlauf als geprüfte Liste zum Vergleich mit Ihrer eigenen Erfassung."]},
            {"id": "pdf", "label": "PDF", "h2": "Liest Abacus PDF-Bestellungen selbst?", "absaetze": [
                "Im Abacus-Umfeld gibt es eine Belegerkennung, vor allem für Lieferantenrechnungen. Ihre öffentliche Liste der erkannten Dokumenttypen "
                "enthält zum Beispiel die Auftragsbestätigung, aber keinen eigenen Typ für die Kundenbestellung. "
                "Ob und wie Kundenbestellungen auf diesem Weg direkt in der Auftragsbearbeitung landen, ist öffentlich nicht beschrieben: mit Ihrem Abacus-Vertriebspartner klären."]},
            {"id": "beispiel", "label": "Beispiel", "h2": "Beispiel aus unserem Prototyp", "beispiel": True, "absaetze": [
                "Die Vorschau zeigt eine Bestellung mit erfundenen Daten. Im Prototyp wird die Kundennummer der Beispiel Metallbau AG dem Auftragskopf zugeordnet, "
                "der Liefertermin dem Lieferdatum und die Bestellnummer des Kunden der Referenz; Artikelnummer und Menge gehen in die Positionen, die Einheit kommt aus dem Artikelstamm. "
                "Die dritte Position ohne Artikelnummer wird erst übergeben, wenn Ihr Team den Artikel gewählt hat.",
                "Diese Zuordnung prüfen wir vor dem Anschluss zusammen mit Ihrem Abacus-Vertriebspartner an Ihrer Installation."]},
            {"id": "partner", "label": "Checkliste", "h2": "Fragen an Ihren Abacus-Vertriebspartner", "liste": [
                "Was kostet die Lizenz «Abacus API» laufend für unsere Installation, und ab wann kann die Schnittstelle aktiviert werden?",
                "Welche Abacus-Version setzen wir ein, und ist der Bereich für Verkaufsaufträge darin verfügbar?",
                "Wer richtet den Service-User mit den nötigen Rechten ein, und welche Auftragsart verwenden wir?",
                "Wie sind Verkaufseinheiten und Kundenartikelnummern in unserem Artikelstamm hinterlegt?",
                "Steht ein Testmandant zur Verfügung, damit der Anschluss zuerst dort geprüft wird?"],
             "nach_liste": ["Die Lizenz- und Versionsfragen beantwortet verbindlich nur Ihr Abacus-Vertriebspartner; wir richten uns nach seinen Vorgaben."]},
        ],
        "quellen": [
            {"titel": "Abacus API Hub: Sales Orders (Version 2026)", "url": "https://apihub.abacus.ch/apis/2026/entity/sales-orders.api"},
            {"titel": "Abacus REST-API", "url": "https://downloads.abacus.ch/fileadmin/ablage/abaconnect/htmlfiles/docs/restapi/abacus_rest_api.html"},
            {"titel": "Abacus REST-API: Autorisierung", "url": "https://downloads.abacus.ch/fileadmin/ablage/abaconnect/htmlfiles/docs/restapi/abacus_authorization_rest_api.html"},
            {"titel": "Abacus: Electronic Data Interchange", "url": "https://www.abacus.ch/en/electronic-data-interchange"},
        ],
    },
    {
        "slug": "kosten-manuelle-auftragserfassung", "pfad": "/auftragserfassung/kosten-manuelle-auftragserfassung/", "geprueft": "2026-11-27",
        "aktualisiert": "2026-12-05", "kurzantwort": "Die manuelle Auftragserfassung kostet Sie pro Monat: Bestellungen pro Tag × Minuten pro Bestellung × Arbeitstage ÷ 60 × Arbeitskosten pro Stunde. Eine verlässliche Durchschnittszahl gibt es nicht, deshalb rechnen Sie am besten mit Ihren eigenen Werten. Dazu kommen Stunden für Korrekturen, Rückfragen, Spitzen und Einarbeitung, die in keiner Stoppuhr auftauchen.",
        "faq": [
            {"frage": "Welchen Stundensatz sollen wir einsetzen?", "antwort": "Rechnen Sie mit den Arbeitskosten pro Stunde, also Lohn mit Lohnnebenkosten und einem Anteil für Arbeitsplatz und Software."},
            {"frage": "Ab wie vielen Bestellungen lohnt sich eine Automatisierung?", "antwort": "Bei wenigen Bestellungen pro Tag reicht die Ersparnis oft nicht. Gedacht ist unsere Auftragserfassung für Grosshandel und Industrie mit rund 30 oder mehr Bestellungen pro Tag."},
            {"frage": "Was kostet die automatische Auftragserfassung im Vergleich?", "antwort": "Einrichtung ab CHF 7'500 und Betrieb ab CHF 490 pro Monat bis 20 Aufträge pro Tag, ab CHF 890 bis 40 und ab CHF 1'290 bis 60 Aufträge pro Tag, darüber Preis auf Anfrage, monatlich kündbar. Bei Abacus kommt die Lizenz «Abacus API» mit laufenden Kosten hinzu, die Sie über Ihren Vertriebspartner kaufen; die Lizenzkosten nennt Abacus, nicht wir."},
            {"frage": "Wie erfahren wir, wie viel Zeit mit Automatisierung noch bleibt?", "antwort": "Im Testlauf mit 50 bis 100 Ihrer echten Bestellungen für CHF 1'900 messen wir gemeinsam, wie viele Positionen stimmen, wie viele markiert sind und wie lange die Prüfung dauert. Erteilen Sie danach den Auftrag, rechnen wir die CHF 1'900 an die Einrichtung an."},
        ],
        "kurztitel": "Kosten der manuellen Erfassung",
        "kurz": "Rechenweg mit Ihren eigenen Zahlen, ohne Durchschnittswerte aus der Werbung.",
        "titel": "Kosten der manuellen Auftragserfassung | Meyssens",
        "beschreibung": "Was kostet die manuelle Auftragserfassung? Rechenweg mit Ihren eigenen Zahlen, versteckte Kosten und wie Sie messen. Jetzt lesen.",
        "h1": "Was kostet die manuelle Auftragserfassung wirklich?",
        "lead": "Wie viel das Abtippen von Bestellungen kostet, lässt sich nicht pauschal sagen. Mit wenigen Angaben aus Ihrem Betrieb können Sie es aber selbst ausrechnen.",
        "thema": "Kosten der Auftragserfassung",
        "abschnitte": [
            {"id": "zahlen", "label": "Ausgangslage", "h2": "Warum es keine verlässliche Durchschnittszahl gibt", "absaetze": [
                "Im Internet finden sich Angaben zu Minuten und Kosten pro Bestellung. Sie stammen meist von Anbietern, die selbst Software für die Auftragserfassung verkaufen, "
                "und sie messen Unterschiedliches: nur das Tippen, oder auch Rückfragen und Korrekturen. Eine neutrale, öffentlich zugängliche Zahl für Betriebe in der Schweiz haben wir nicht gefunden.",
                "Wir nennen deshalb keine Durchschnittswerte. Die Rechnung ist einfach genug, um sie mit Ihren eigenen Zahlen zu machen."]},
            {"id": "rechenweg", "label": "Rechenweg", "h2": "Der Rechenweg mit vier Angaben", "absaetze": [
                "Sie brauchen vier Werte aus Ihrem Betrieb:"],
             "liste": [
                "A: Bestellungen pro Arbeitstag, die per E-Mail oder PDF kommen.",
                "B: Minuten pro Bestellung, vom Öffnen der E-Mail bis zur fertigen Erfassung im ERP, mit Nachschlagen und Rückfragen.",
                "C: Arbeitstage pro Monat.",
                "D: Arbeitskosten pro Stunde, also Lohn mit Lohnnebenkosten und einem Anteil für Arbeitsplatz und Software."],
             "nach_liste": [
                "Zeit pro Monat in Stunden = A × B × C ÷ 60. Kosten pro Monat = Zeit pro Monat × D.",
                "Die Formel ist bewusst schlicht. Wichtiger als die Rechnung sind gute Werte für B und D."]},
            {"id": "versteckt", "label": "Versteckte Kosten", "h2": "Was in der Rechnung oft fehlt", "absaetze": [
                "Die Minuten für das Erfassen sind nur ein Teil. Folgende Kosten tauchen in keiner Stoppuhr auf und lassen sich als eigener Posten E in Stunden pro Monat schätzen:"],
             "liste": [
                "Korrekturen: falsche Artikel, falsche Mengen oder Einheiten führen zu Rücksendungen, Nachlieferungen und Gutschriften.",
                "Spitzen: In der Saison, bei Ferien oder Krankheit staut sich die Erfassung, und Bestellungen bleiben liegen.",
                "Einarbeitung: Neue Mitarbeitende brauchen Zeit, bis sie die Eigenheiten der Kunden und Artikel kennen.",
                "Rückfragen: Unklare Bestellungen führen zu Telefonaten und E-Mails, die oft nicht der Bestellung zugerechnet werden."],
             "nach_liste": ["Die Gesamtrechnung lautet dann: Kosten pro Monat = (A × B × C ÷ 60 + E) × D."]},
            {"id": "messen", "label": "Messen", "h2": "So messen Sie Ihre eigenen Minuten", "liste": [
                "Nehmen Sie während zwei Wochen eine Stichprobe von Bestellungen aus verschiedenen Kunden, kurze und lange.",
                "Messen Sie die Zeit vom Öffnen bis zur fertigen Erfassung, bei mehreren Personen im Team.",
                "Notieren Sie pro Bestellung die Anzahl Positionen und ob eine Rückfrage nötig war.",
                "Zählen Sie im gleichen Zeitraum die Korrekturen, die auf Erfassungsfehler zurückgehen."],
             "nach_liste": ["So erhalten Sie Werte für B und E, die zu Ihren Kunden und Artikeln passen, statt einer Zahl aus der Werbung. "
                            "Rechnen Sie lange und kurze Bestellungen getrennt, wenn sie sich stark unterscheiden; ein einzelner Mittelwert verdeckt sonst, wo die Zeit wirklich bleibt."]},
            {"id": "vergleich", "label": "Vergleich", "h2": "Vergleich mit einer Automatisierung", "absaetze": [
                "Auch mit Automatisierung bleibt Arbeit: Ihr Team prüft die markierten Stellen und gibt frei. Diese Prüfzeit F pro Bestellung ersetzt B. "
                "Die Ersparnis pro Monat ist dann A × (B − F) × C ÷ 60 × D, dazu ein Teil von E.",
                "Dem stehen die Kosten gegenüber: der Monatsbetrag und die Einrichtung, verteilt auf die Monate, in denen Sie die Lösung nutzen. "
                "Bei wenigen Bestellungen pro Tag reicht die Ersparnis oft nicht. Wie gross F bei Ihren Bestellungen ist, lässt sich nur messen, zum Beispiel in einem Testlauf mit Ihren eigenen Bestellungen."]},
            {"id": "beispiel", "label": "Beispiel", "h2": "Beispiel aus unserem Prototyp", "beispiel": True, "absaetze": [
                "Die Vorschau zeigt eine Bestellung mit vier Positionen, mit erfundenen Daten. Von Hand müssen Kunde, Liefertermin und vier Positionen übertragen "
                "und eine fehlende Artikelnummer nachgeschlagen werden. Mit der Automatisierung bleibt die markierte dritte Position zu klären, der Rest ist abgeglichen. "
                "Wie viele Minuten das in Ihrem Betrieb ausmacht, zeigt nur eine Messung mit Ihren eigenen Bestellungen."]},
        ],
        "quellen": [],
    },
]
