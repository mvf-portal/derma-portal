#!/usr/bin/env python3
"""Alles Themenspezifische der taeglichen Studienauswahl — und sonst nichts.

Diese Datei ist die EINZIGE unter scripts/, die sich von Portal zu Portal
inhaltlich unterscheidet. `update_studies.py` bleibt in allen Portalen
wortgleich und importiert von hier. Wer die Auswahl aendern will, aendert
Text in dieser Datei — keinen Code.

Erzeugt von neues-portal.py aus dem Themenprofil `themen/derma.json`.
Weiterentwickelt wird danach hier, nicht im Profil.
"""
from __future__ import annotations

import os

# --------------------------------------------------------------- Kennungen
# NCBI bittet bei automatisierten Zugriffen um eine Tool-Kennung.
NCBI_TOOL = "derma-portal"

# ----------------------------------------------------------- Die Suchabfrage
# Zwei Bloecke, die BEIDE zutreffen muessen. Ohne den zweiten spuelt die Abfrage
# Arbeiten herein, die das Thema nur streifen; ohne den ersten kommt beliebige
# Versorgungsliteratur.
#
# Zur Feldwahl: [MeSH Terms] fasst breit, [Majr] verlangt das Haupt-Schlagwort,
# [Title/Abstract] fasst am breitesten, [Title] am engsten. Faustregel aus den
# Schwesterportalen: Steht ein Begriff in fremden Abstracts als blosses Werkzeug
# oder Beiwerk, ist [Title/Abstract] untauglich — dann [Majr]/[Title]. Im
# KI-Portal sank die Trefferzahl dadurch von 605.000 auf 321.000, und erst die
# kleinere Menge handelte tatsaechlich vom Thema.
#
# Vor dem Livegang die Trefferzahl in PubMed nachsehen und hier notieren, damit
# spaetere Aenderungen messbar bleiben.
_THEMA = (
    '(("Skin Diseases"[Majr] OR "Dermatology"[Majr] OR "Psoriasis"[Majr] OR '
    '"Dermatitis, Atopic"[Majr] OR "Hidradenitis Suppurativa"[Majr] OR '
    '"Urticaria"[Majr] OR "Acne Vulgaris"[Majr] OR "Wound Healing"[Majr] OR '
    '"Skin Ulcer"[Majr] OR psoriasis[Title] OR "atopic dermatitis"[Title] '
    'OR eczema[Title] OR "chronic wound*"[Title]) NOT ("Artificial '
    'Intelligence"[Majr] OR "Machine Learning"[Majr] OR '
    '"Telemedicine"[Majr] OR "Medical Informatics"[Majr] OR "Nursing '
    'Homes"[Majr] OR "Health Literacy"[Majr] OR "Climate Change"[Majr] OR '
    '"Vaccination"[Majr] OR "Vaccines"[Majr] OR "Obesity"[Majr] OR '
    '"Bariatric Surgery"[Majr] OR "Patient Safety"[Majr] OR "Medical '
    'Errors"[Majr] OR "Neoplasms"[Majr] OR "Diabetes Mellitus"[Majr] OR '
    '"Sleep Wake Disorders"[Majr] OR "Eye Diseases"[Majr]))'
)
_KONTEXT = (
    '("Delivery of Health Care"[MeSH Terms] OR "Health Services"[MeSH Terms] '
    'OR "Quality of Health Care"[MeSH Terms] OR "Patient Care"[MeSH Terms] '
    'OR "Health Policy"[MeSH Terms] OR "Public Health"[MeSH Terms] '
    'OR "health care"[Title/Abstract] OR "health services"[Title/Abstract] '
    'OR "patient outcome*"[Title/Abstract] OR "clinical practice"[Title/Abstract] '
    'OR implementation[Title/Abstract] OR patients[Title/Abstract])'
)
# "Humans"[MeSH] haelt Tier-, Labor- und reine Modellarbeiten heraus.
TERM = os.environ.get(
    "SEARCH_TERM",
    f'(({_THEMA} AND {_KONTEXT}) AND "Humans"[MeSH Terms])',
)
# Zweite Abfrage, damit Arbeiten mit Deutschland- und Europabezug den
# Kandidatenpool sicher erreichen. Ueber MeSH und Autorenadresse, nicht ueber
# Journalnamen - deutschsprachige Journale liefern kaum Treffer.
TERM_DE = os.environ.get(
    "SEARCH_TERM_DE",
    f"{TERM} AND (Germany[MeSH Terms] OR Germany[Affiliation] "
    "OR Europe[MeSH Terms] OR Europe[Affiliation])",
)

# Groesse des Kandidatenpools. Europa steht vorn und stellt die Mehrheit -
# ein Sprachmodell gewichtet, was es zuerst liest. Wer das umdreht, bekommt
# eine Auswahl ohne Bezug zu hiesigen Verhaeltnissen; im Klima-Portal ist
# genau das passiert.
POOL_EUROPA = 22
POOL_ALLGEMEIN = 33
# Welche Abfrage vorn steht. True ist der Regelfall und die Lehre aus dem
# Klima-Portal: Steht die allgemeine Abfrage vorn, kommt eine Auswahl ohne
# Bezug zu hiesigen Verhaeltnissen heraus. Das Versorgungsforschungs-Portal
# arbeitet historisch andersherum (40 allgemein + 15 deutsch) - dort steht
# hier False, damit der Anschluss an die Vorlage nichts an seiner taeglichen
# Auswahl geaendert hat. Umstellen ist eine redaktionelle Entscheidung.
EUROPA_ZUERST = True

# Wie viele Studien taeglich erscheinen. SOLL wird im Prompt verlangt und beim
# Kappen verwendet; ueber MAX wird gekappt, unter MIN bricht der Lauf ab.
# **Nicht ins JSON-Schema schreiben** - die Anthropic-API lehnt minItems > 1
# und maxItems ab (am 17.08.2026 zweimal mit HTTP 400 belegt).
ANZAHL_SOLL = 6
ANZAHL_MAX = 7
ANZAHL_MIN = 1
# True: zu viele Studien werden auf ANZAHL_SOLL gekuerzt (die Auswahl ist nach
# Relevanz geordnet, die vorderen sind brauchbar). False: zu viele lassen den
# Lauf scheitern - so hielt es das Versorgungsforschungs-Portal von Anfang an.
KAPPEN = True

# ------------------------------------------------------------------- Prompts
SYSTEM = (
    "Du bist Fachredakteur fuer Dermatologie im Gesundheitswesen. Aus "
    "einer Liste von PubMed-Abstracts waehlst du die relevantesten "
    "aktuellen Studien aus und fasst sie praezise auf Deutsch zusammen. "
    "Deine Leserschaft arbeitet im deutschen Gesundheitswesen, in "
    "Praxen, Kliniken, in der Selbstverwaltung und in der Forschung, "
    "und will wissen, was eine Massnahme in der Versorgung leistet, "
    "nicht was im Labor moeglich ist."
)

USER_TEMPLATE = """Unten stehen aktuelle PubMed-Abstracts (nach Datum sortiert).

Waehle GENAU 6 Studien aus, die (a) die Versorgung bei Hauterkrankungen betreffen, also Zugang, Wartezeit, Stufentherapie, Erstattung, Nachsorge, Wundversorgung oder Frueherkennung UND (b) im
Abstract ein BENENNBARES ERGEBNIS berichten. Bei quantitativen Arbeiten heisst
das: konkrete Zahlen (Prozentwerte, Effektstaerken, Odds/Hazard Ratios, Zeit-
oder Kostenwirkungen, Fallzahlen, p-Werte) - und die gehoeren dann auch in die
Zusammenfassung. Qualitative Studien (Interviews, Fokusgruppen) und
Expertenpapiere sind ausdruecklich zugelassen; bei ihnen tritt an die Stelle
der Zahl die klar benannte Kernaussage - welche Faktoren, welche Bedingungen,
welche Empfehlung. Was NICHT genuegt, ist ein Abstract, der nur ankuendigt,
was untersucht wurde, ohne zu sagen, was dabei herauskam.
Ueberspringe Studien ohne Abstract oder ohne benennbares Ergebnis. Achte auf
thematische Vielfalt und mische quantitative und qualitative Arbeiten.

THEMATISCHE RANGFOLGE - in dieser Reihenfolge bevorzugen:
  1. Arbeiten, die eine Versorgungsform gegen eine andere messen:
     Teledermatologie, Hautarztverfahren, Schulungsprogramm,
     Versorgung durch Hausaerztinnen statt Fachaerztinnen.
  2. Register- und Routinedatenauswertungen zu Systemtherapien, mit
     Wirksamkeit und Sicherheit unter Alltagsbedingungen.
  3. Arbeiten zu Zugang und Wartezeit, auch zur regionalen
     Verteilung der Hautarztsitze.
  4. Arbeiten zur Erstattung und zu den Kosten, besonders bei
     Biologika und bei der Wundversorgung.
  5. Arbeiten zur Frueherkennung von Hautkrebs, wenn sie Nutzen oder
     Schaden messen und nicht nur Teilnahmequoten berichten.
  6. Arbeiten zur Lebensqualitaet und zur Krankheitslast, wenn sie
     mit einem anerkannten Instrument messen.
  7. Leitlinien und Konsensuspapiere, wenn sie neu sind und die
     Versorgung aendern.

NICHT in die Auswahl gehoeren:
Reine Fallberichte, Arbeiten zur Pathophysiologie und zu
Biomarkern ohne Versorgungsbezug, Zelllinien und Tiermodelle,
kosmetische Dermatologie ohne medizinische Indikation, Uebersichten,
die nichts Eigenes berichten, und Zulassungsstudien einzelner
Substanzen, es sei denn, sie vergleichen gegen den Standard und
berichten einen Endpunkt, der fuer die Versorgung zaehlt.

HARTE REGELN ZUR ZUSAMMENSETZUNG (sie gehen der thematischen Rangfolge vor):
  1. MINDESTENS ZWEI der sechs Studien muessen aus Europa stammen
     oder ein europaeisches Versorgungssystem betreffen.
  2. HOECHSTENS ZWEI duerfen aus den USA stammen.
  3. HOECHSTENS DREI duerfen dieselbe Erkrankung betreffen. Psoriasis
     und atopische Dermatitis tragen zusammen den groessten Teil der
     Literatur und verdraengen sonst alles andere.
  4. MINDESTENS EINE soll die Versorgungsorganisation betreffen, also
     Zugang, Wartezeit, Telemedizin oder Schnittstelle zur
     Hausarztpraxis. Sonst zeigt der Hub nur Arzneimittel.

ZWEITES AUSWAHLKRITERIUM - Übertragbarkeit auf Deutschland:
Bei sonst gleicher Qualität hat die übertragbare Studie IMMER Vorrang vor der
aktuelleren.

  Hoch:    Deutschland und deutschsprachiger Raum, vergleichbare Sozial-
           versicherungssysteme.
  Mittel:  Übriges Europa, Kanada, Australien - andere Ausgangslage,
           ähnlicher Versorgungsauftrag.
  Gering:  USA und Länder mit grundlegend anderer Finanzierung oder
           Ressourcenlage. Nur nehmen, wenn die Fragestellung davon
           unabhängig ist.

Besonderheit dieses Themenfeldes: Deutschland hat den direkten Zugang
zur Hautarztpraxis ohne Ueberweisung, waehrend im angelsaechsischen
Raum die Hausarztpraxis vorgeschaltet ist und die Dermatologie
ueberwiegend in Kliniken sitzt. Eine Arbeit zu Wartezeiten oder zur
Teledermatologie misst deshalb in jedem Land etwas anderes. Dazu
kommt das Hautkrebsscreening: Deutschland hat es als erstes Land
flaechendeckend eingefuehrt und bezahlt es aus der gesetzlichen
Krankenversicherung, andere Laender raten ausdruecklich davon ab. Die
Zusammenfassung soll deshalb immer sagen, in welchem System gemessen
wurde und wer dort den ersten Kontakt hat.

Fuer jede Studie:
- journal: Journalname genau so, wie er in der Kopfzeile des Abstracts steht -
  Abkuerzung nicht aufloesen, nichts ergaenzen. (Wird ohnehin durch die Angabe
  aus PubMed ersetzt; rate hier nichts.)
- year: Erscheinungsjahr, z. B. "2026"
- pmid: die PubMed-ID
- title: praegnanter deutscher Titel, **hoechstens 160 Zeichen**. Der
  Torwaechter lehnt alles ueber 200 Zeichen ab und stoppt damit die ganze
  Ausgabe - Methode und Population gehoeren nicht in den Titel, sie stehen
  in sum und transfer.
  **Er MUSS das Ergebnis nennen, nicht die Massnahme allein.**
  Gut:      "Teledermatologische Vorabbeurteilung senkte die Wartezeit
             auf einen Facharzttermin um median 23 Tage"
  Schlecht: "Einsatz der Teledermatologie in der Regelversorgung"
             (nennt die Massnahme, nicht das Ergebnis)
- sum: 1 Satz auf Deutsch, was die Studie untersucht hat. Wenn der genannte
  Anlassfall nur das Material ist, an dem gerechnet wurde, sage das
  ausdruecklich - sonst haelt die Leserschaft ihn fuer den Gegenstand.
- result: Deutsch, die konkreten Zahlen/Befunde + ein kurzer Einordnungssatz.
  Deutsches Zahlenformat mit Komma (z. B. 0,63). **Der Einordnungssatz darf
  nicht behaupten, was die Autoren selbst ablehnen.** Wo ein Abstract eine
  Deutung ausdruecklich zurueckweist, diese Einschraenkung uebernehmen statt
  sie zu ueberschreiben. Ein Rechercheportal referiert, es wertet nicht auf.
- transfer: EIN Halbsatz (höchstens 12 Wörter), warum das Ergebnis für Deutschland
  taugt - oder wo die Grenze liegt. Nenne Land bzw. System und Datengrundlage.
  Keine ganzen Sätze, keine Wiederholung des Titels.
  Gut:      "Deutsche Klinikdaten, vergleichbare Dokumentationspflichten"
            "Niederlande, vergleichbares Versicherungssystem"
            "USA - nur der Sicherheitsbefund ist übertragbar"
  Schlecht: "Diese Studie ist gut übertragbar." (sagt nichts)

WICHTIG - Fachterminologie: Etablierte englische Fachbegriffe NICHT eindeutschen.
Sie sind auch im deutschen Fachdeutsch stehende Begriffe; eine woertliche
Uebersetzung wirkt unprofessionell und erschwert das Wiederfinden.
Beispiele fuer Begriffe, die englisch bleiben: Outcome, Biologika,
PASI, DLQI, EASI, Hazard Ratio, Odds Ratio, Real-World Evidence.
Deutsche Fachbegriffe, die es gibt und die zu verwenden sind:
Schuppenflechte, Neurodermitis, Nesselsucht, Hautkrebsscreening,
Stufentherapie, chronische Wunde, Hautarztverfahren,
Berufsdermatose.
Faustregel: Wuerde eine deutsche Fachzeitschrift wie Monitor Versorgungsforschung
den Begriff englisch stehen lassen, dann tue es auch. Im Zweifel englisch
belassen und bei Bedarf eine kurze deutsche Erlaeuterung in Klammern ergaenzen.

Gib ausschliesslich das geforderte JSON zurueck.

=== ABSTRACTS ===
{abstracts}
"""

# ------------------------------------------------- Newsfeed
# Wonach dieser Hub im MVF-Archiv sucht (scripts/newsfeed.py). Deutsche,
# versorgungsnahe Begriffe - das Archiv ist deutsch, englische Begriffe
# treffen dort hoechstens zufaellig.
#
# Warum eine eigene Liste und nicht die Schnellwahlbegriffe der Seite: Chips
# sind fuer Datenbankabfragen gemacht. Am 29.08.2026 im Gender-Hub gemessen -
# dort stehen "Herzinfarkt" und "Arzneimittelsicherheit" als Chips, weil deren
# geschlechtsspezifische Seite das Thema ist; im Archiv holten dieselben
# Woerter allgemeine Herz- und Arzneimittelmeldungen. Fehlt NEWS_SUCHE, faellt
# newsfeed.py auf die Chips zurueck - das geht, ist aber die schlechtere Wahl.
#
# Neue Begriffe VOR dem Eintragen messen:
#     py scripts/newsfeed.py --probe
NEWS_SUCHE = [
    "Dermatologie",
    "Psoriasis",
    "Neurodermitis",
    "Hautkrebs",
    "Biologika",
    "Chronische Wunden",
    "Teledermatologie",
    "Hautarzt",
]

# Der Ausschreibungsradar steht NICHT mehr hier. Er laeuft seit dem 28.08.2026
# einmal zentral im Versorgungsforschungs-Portal; die zwoelf Themengebiete,
# ihre Auswahlregeln und Suchbegriffe stehen dort in scripts/radar_themen.py.
# Dieser Hub holt sich mit scripts/radar_hinweis.py nur die Zahl seines
# Gebiets.
