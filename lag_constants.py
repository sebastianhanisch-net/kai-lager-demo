"""Konstanten: Reglerwerte, feste Anlage, Raster der vorgerechneten Werte, Messung und Presets."""

import tk_anlage as an

# Feste Anlage (nur für sie gilt die Messung)
N_BRUECKEN, N_BLOECKE, N_CONTAINER = 3, 6, 500
PLAETZE, FENSTER = 4, 4                                # Übergabeplätze je Block, Auftragsfenster (fest)
N_STAPEL, N_LAGE = an.N_BAY * an.N_REIHE, an.N_LAGE      # 400 Stapel je Block, höchstens 4 Lagen
N_PLAETZE_GESAMT = N_BLOECKE * N_STAPEL * N_LAGE       # 9 600 Plätze

# Betrieb: Laden, Löschen oder das Folgeschiff (Löschen, dann Laden aus dem hinterlassenen Lager)
LADEN, LOESCHEN, FOLGE = an.LADEN, an.LOESCHEN, "folge"
BETRIEBE = (LADEN, LOESCHEN, FOLGE)
BETRIEB_NAME = {LADEN: "Laden", LOESCHEN: "Löschen", FOLGE: "Folgeschiff (Löschen, dann Laden)"}
BETRIEB_KURZ = {LADEN: "Laden", LOESCHEN: "Löschen", FOLGE: "Folgeschiff"}
# Der Betrieb der Anlage im Lauf, auf den sich die Maße beziehen (beim Folgeschiff: das zweite Schiff, das lädt)
LAUF_BETRIEB = {LADEN: an.LADEN, LOESCHEN: an.LOESCHEN, FOLGE: an.LADEN}
LADE_VERSATZ = 1000                                    # Folgeschiff: Löschlauf mit Seed s, Ladelauf mit Seed s + 1000

BAUARTEN = (an.RAHMEN, an.ATT, an.STRADDLE)
BAUART_NAME = {an.RAHMEN: "ATT mit Übergaberahmen", an.ATT: "ATT ohne Rahmen", an.STRADDLE: "Straddle Carrier"}
BAUART_KURZ = {an.RAHMEN: "Rahmen", an.ATT: "ATT", an.STRADDLE: "Straddle"}
BAUART_FARBE = {an.RAHMEN: "#1f6feb", an.ATT: "#c4652f", an.STRADDLE: "#2da44e"}
FLOTTEN = (3, 6)                                       # Fahrzeuge je Brücke (nur die gemessenen)
EINST = [(bt, fz) for bt in BAUARTEN for fz in FLOTTEN]    # die sechs Einstellungen der Anlage

# Anfangsfüllgrad φ0 (Anteil der belegten Plätze) je Betrieb; 0 bedeutet: kein Lager, der Lauf ist der des Kerns
PHI_OPTIONEN = {LADEN: (0.0, 0.3, 0.5, 0.7, 0.9), LOESCHEN: (0.0, 0.3, 0.5, 0.7), FOLGE: (0.3, 0.5)}
PHI_LADEN, PHI_LOESCHEN, PHI_FOLGE = PHI_OPTIONEN[LADEN][1:], PHI_OPTIONEN[LOESCHEN][1:], PHI_OPTIONEN[FOLGE]
PHI_STANDARD = {LADEN: 0.5, LOESCHEN: 0.3, FOLGE: 0.5}
# Variante: beim Laden Umstapeln mit Kosten oder kostenlos (nur Gedankenexperiment), beim Löschen (und beim ersten Schiff des Folgeschiffs) zufällig oder flach einlagern
VARIANTEN = {LADEN: ("kostet", "kostenlos"), LOESCHEN: ("zufaellig", "flach"), FOLGE: ("zufaellig", "flach")}
VARIANTE_NAME = {"kostet": "Umstapeln kostet Zeit", "kostenlos": "Umstapeln kostenlos (Gedankenexperiment)", "zufaellig": "zufällig einlagern", "flach": "flach einlagern (auf die niedrigsten Stapel)"}
VARIANTE_KURZ = {"kostet": "mit Kosten", "kostenlos": "kostenlos", "zufaellig": "zufällig", "flach": "flach"}
VARIANTE_STANDARD = {LADEN: "kostet", LOESCHEN: "zufaellig", FOLGE: "zufaellig"}
GEGENSTUECK = {"kostet": "kostenlos", "kostenlos": "kostet", "zufaellig": "flach", "flach": "zufaellig"}
VERGLEICHE = ("kern", "gegen")                         # B: der Kern ohne Lager, oder dieselbe Einstellung mit der anderen Variante
VERGLEICH_NAME = {"kern": "Kern ohne Lager", "gegen": "andere Variante (gleicher Füllgrad)"}

# Messung
MESS_SEEDS = tuple(range(8000, 8050))                  # Laden, Löschen, Empfindlichkeit; beim Folgeschiff die Löschläufe
MESS_SEEDS_B = tuple(range(9000, 9050))                # Folgeschiff: die Ladeläufe (Löschseed + 1 000)
SEED_MAX, DEFAULT_SEED = 999999, 201
DEUTLICH_PROZENT, DEUTLICH_SE = 2.0, 2.0               # „deutlich“ (F1): Differenz mindestens 2 % von U0 und mindestens 2 Standardfehler
LAUFLAENGE_H = 100                                     # Schranke der Lauflänge (F6)
SZENE_AB_H = 4                                         # die Draufsicht beginnt zu diesem Zeitpunkt
SZENE_DAUER_S = 600                                    # und zeigt diese Zeitspanne
FARBE_KERN = "#7f7f7f"

# Empfindlichkeit: je eine Änderung gegen den Standard, nur Rahmen, 6 Fahrzeuge, Laden
EMP_BAUART, EMP_FLOTTE = an.RAHMEN, 6
EMP_PHI = (0.5, 0.7)
EMP_NAME = {"": "Standard (Ziel nächster freier Stapel im Block, zufällig aufgebaut, bis 4 Lagen)",
            "E1": "E1: Umstapelziel nur dieselbe Bay", "E2": "E2: Anfangsbestand flach aufgebaut", "E3": "E3: höchstens 3 Lagen (bei gleichem φ0 weniger Container)"}
EMPFINDLICHKEIT = ("E1", "E2", "E3")

# Presets: Werte wie die Regler; fehlende Regler bedeuten Standard (die Hilfetexte nennen keine Zahlen)
PRESETS = {
    "Leeres gegen volles Lager": {"phi0": 0.9},
    "Kostenlos umstapeln": {"vergleich": "gegen"},
    "Löschen: flach gegen zufällig": {"betrieb": LOESCHEN, "bauart": an.ATT, "fahrzeuge": 3, "phi0": 0.5, "variante": "zufaellig", "vergleich": "gegen"},
    "Folgeschiff": {"betrieb": FOLGE, "phi0": 0.5, "variante": "zufaellig", "vergleich": "gegen"},
}
PRESET_HELP = {
    "Leeres gegen volles Lager": "Laden mit ATT und Übergaberahmen, 6 Fahrzeuge je Brücke: ein zu 90 % gefülltes Lager (A) gegen den Kern ohne Lager (B), in dem jeder Container frei zugänglich liegt (nichts liegt über ihm); derselbe Zufalls-Seed.",
    "Kostenlos umstapeln": "Wie der Standard, aber B ist dasselbe Lager mit kostenlosem Umstapeln (Gedankenexperiment): Es zeigt, wie viel vom Verlust am Umstapeln hängt.",
    "Löschen: flach gegen zufällig": "Das Schiff wird gelöscht, das Lager ist halb voll; A lagert zufällig ein, B auf die niedrigsten Stapel (ATT ohne Rahmen, 3 Fahrzeuge je Brücke).",
    "Folgeschiff": "Ein Schiff wird gelöscht, danach lädt ein zweites aus dem hinterlassenen Lager. A: das erste Schiff lagerte zufällig ein, B: flach.",
}

# Überschlag vor der Messung (Stück 6, Auftrag der Vormessung): Auslastung des Stapelkrans in Prozent je Anfangsfüllgrad, wenn der Umschlag unverändert bliebe
UEBERSCHLAG_AUSLASTUNG = {0.3: 81, 0.5: 87, 0.7: 93}

# Nebenmessungen: nicht in precomputed.json und nicht im Test (nach der Aussagenprüfung vom 2026-12-07 mit `ts_lager` nachgerechnet, ATT mit Übergaberahmen, 6 Fahrzeuge je Brücke, Laden mit Kosten)
NEBEN_E1_GLEICHE_BAY = {0.5: 95, 0.7: 80}              # Prozent der Umstapelungen in Standardläufen (Zufalls-Seeds 8000 bis 8004), deren Standardziel schon in derselben Bay liegt
NEBEN_E3 = {"standard": 25.7, "e3": 20.8, "gleich": 23.9, "anteil": 63}   # φ0 0,5, Zufalls-Seeds 8000 bis 8049: Verlust in Prozent (Standard, E3, E3 mit 4 800 Containern) und Prozent des E3-Effekts, die an der Containerzahl hängen
NEBEN_OHNE_FENSTER = {"verklemmt": {("RAHMEN", 3): 0, ("RAHMEN", 6): 10, ("ATT", 3): 1, ("ATT", 6): 10, ("STRADDLE", 3): 10, ("STRADDLE", 6): 10}, "laeufe": 10}   # Kern, Laden, ohne Fenster, Zufalls-Seeds 8000 bis 8009
