"""Läufe auswerten: Einzellauf, Kennzahlen, vorgerechnete Werte und Zahlenformate (die Urteile stehen in `lag_urteile`).

Alles ohne Streamlit, damit App, Vorrechnen und Tests dieselben Funktionen benutzen.
Der Ablauf selbst ist der Baustein Lager (`ts_lager`) auf dem Kern der Reihe; hier steht nur, was die Seite daraus macht.
"""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import lag_constants as C
import tk_anlage as an
import tk_masse as tm
import ts_lager as vl
import ts_lager_maass as vm
import ts_lager_pruefer as vp

PRECOMPUTED = Path(__file__).resolve().parent / "precomputed.json"

# Felder der vorgerechneten Werte: Name → (Quelle in `ts_lager_maass.kennzahlen`, Nachkommastellen beim Speichern; None = ungerundet)
FELDER = {
    "ganz": ("ganz", None),                          # Umschlag „ganz“: Container je Brücke und Stunde, bis die letzte Brücke fertig ist
    "g": ("g_ganz", 6),                              # Brückengrenze: dasselbe Maß, wenn keine Brücke je wartet
    "umst_je_auftrag": ("umst_je_auftrag", None),    # Umstapelungen je Ladeauftrag
    "umst_gesamt": ("umst_gesamt", None),
    "umst_max": ("umst_max", None),
    "umst_anteil_ohne": ("umst_anteil_ohne", 6),     # Anteil der Ladeaufträge ohne Umstapelung
    "kran_auftrag_s": ("kran_auftrag_s", 4),         # mittlere Kranzeit je Auftrag (Sekunden)
    "umst_s_je_auftrag": ("umst_s_je_auftrag", 4),   # Umstapelzeit je Ladeauftrag, die der Kran wirklich braucht (bei „kostenlos“ 0)
    "umst_s_je_umstapelung": ("umst_s_je_umstapelung", 4),   # Zeit je Umstapelung nach den Formeln des Kerns
    "umst_anteil_kranzeit": ("umst_anteil_kranzeit", 6),     # Anteil der Umstapelzeit an der Kranzeit
    "teil2_s": ("teil2_s", 4),                       # Löschen: Teil 2 der Kranarbeit (Zone → Stapel, absetzen)
    "ausl_kran": ("ausl_kran", 6),                   # Auslastung des Stapelkrans bis zum Schiffsende (Mittel der Blöcke)
    "phi_anfang": ("phi_anfang", 6),                 # Füllgrad am Anfang
    "phi_fenster_von": ("phi_fenster_von", 6),       # und am Anfang, in der Mitte und am Ende des Messfensters
    "phi_fenster_mitte": ("phi_fenster_mitte", 6),
    "phi_fenster_bis": ("phi_fenster_bis", 6),
    "phi_ende": ("phi_ende", 6),
    "erw_umst_anfang": ("erw_umst_anfang", 6),       # exakter Erwartungswert der Umstapelungen je Auftrag aus dem Anfangszustand
    "erw_umst_ende": ("erw_umst_ende", 6),
}
ZUSATZ = ("loesch_erw_umst", "loesch_phi", "loesch_dauer_h")                 # nur beim Folgeschiff: das erste Schiff
ALLE_FELDER = (*FELDER, *ZUSATZ, "dauer_h", "funde", "status")
STATUS_OK, STATUS_VERKLEMMT, STATUS_FEHLER = 0, 1, 2
UNGERUNDET = ("ganz", "dauer_h", "umst_je_auftrag", "umst_gesamt", "umst_max", "loesch_erw_umst", "loesch_phi", "loesch_dauer_h")


def anlage(bauart: str, fahrzeuge: int, betrieb: str) -> an.Anlage:
    """`fahrzeuge` zählt je Brücke; die Anlage bekommt die Summe über die drei Brücken als gemeinsamen Pool (alle übrigen Werte sind die Standardwerte des Kerns)."""
    return an.Anlage(variante=bauart, betrieb=C.LAUF_BETRIEB[betrieb], n_fahrzeuge=C.N_BRUECKEN * fahrzeuge)


def lager(betrieb: str, phi0: float, variante: str, **zusatz):
    """Das Lager einer Einstellung; φ0 = 0 ist der Kern (None). Laden: `variante` ist „kostet“ oder „kostenlos“; Löschen und Folgeschiff (erstes Schiff): „zufaellig“ oder „flach“."""
    if phi0 == 0:
        return None
    if betrieb == C.LADEN:
        return vl.Lager(phi0=phi0, kostenlos=variante == "kostenlos", **zusatz)
    return vl.Lager(phi0=phi0, einlagern=variante, **zusatz)


def fall(betrieb: str, phi0: float, variante: str) -> str:
    """Name der Zelle in den vorgerechneten Werten (wie in der Bestätigung: kern, L30 …, K30 …, Z30 …, F30 …, BZ30 …)."""
    if phi0 == 0:
        return "kern"
    prozent = "%02d" % round(100 * phi0)
    if betrieb == C.FOLGE:
        return "B" + ("Z" if variante == "zufaellig" else "F") + prozent
    if betrieb == C.LADEN:
        return ("L" if variante == "kostet" else "K") + prozent
    return ("Z" if variante == "zufaellig" else "F") + prozent


def normiert(betrieb: str, phi0: float, variante: str) -> tuple:
    """Beim Kern (φ0 = 0) hat die Variante keine Wirkung: sie steht auf dem Standard, damit gleiche Läufe gleich heißen."""
    if phi0 == 0:
        return (betrieb, 0.0, C.VARIANTE_STANDARD[betrieb])
    return (betrieb, phi0, variante)


# ------------------------------------------------------------------ Kennzahlen eines Laufs

def felder_aus(z: dict, erg) -> dict:
    """Die Felder eines beendeten Laufs aus den Kennzahlen des Bausteins (`ts_lager_maass.kennzahlen`)."""
    aus = {name: z.get(quelle) for name, (quelle, _) in FELDER.items()}
    aus.update(dauer_h=erg.ende / 3_600_000, status=STATUS_OK)
    return aus


@dataclass
class Einzellauf:
    anlage: object
    seed: int
    verklemmt: bool
    werte: dict | None              # ALLE_FELDER (Funde stehen in `funde`); bei einem verklemmten Lauf None
    kopf: dict
    saetze: list
    stand_ms: int = 0               # Zeitpunkt des letzten Ereignisses
    funde: int = 0
    hoehe_anfang: list | None = None    # je Block die 400 Stapelhöhen am Anfang und am Ende (None: kein Lager)
    hoehe_ende: list | None = None
    szene: object = None
    erstes_schiff: dict | None = None   # Folgeschiff: Kennzahlen des Löschlaufs davor


def einzellauf(a: an.Anlage, lg, seed: int, pruefen: bool = False) -> Einzellauf:
    """Ein Lauf mit Protokoll. `lg`: das Lager oder None (Kern). `pruefen`: den Protokollprüfer mit den Lagersätzen darüberlaufen lassen (zählt die Funde)."""
    erg, t = vl.laufe(a, seed, lg, protokoll=True)
    funde = len(vp.pruefe(erg.kopf, erg.saetze)) if pruefen else 0
    if erg.verklemmt:
        return Einzellauf(a, seed, True, None, erg.kopf, erg.saetze, erg.ende, funde=funde)
    z = vm.kennzahlen(t, erg)
    werte = felder_aus(z, erg)
    werte["funde"] = funde
    anfang = [list(b) for b in t.anfang] if lg is not None else None
    ende = [list(b) for b in t.hoehe] if lg is not None else None
    return Einzellauf(a, seed, False, werte, erg.kopf, erg.saetze, erg.ende, funde=funde, hoehe_anfang=anfang, hoehe_ende=ende)


def folgelauf(bauart: str, fahrzeuge: int, lg_loeschen, seed: int, pruefen: bool = False) -> Einzellauf:
    """Das Folgeschiff: Löschlauf mit `seed` (Lager `lg_loeschen`), dann der Ladelauf mit `seed + LADE_VERSATZ` aus dem hinterlassenen Lager. Das Ergebnis ist der Ladelauf;
    `erstes_schiff` hält Kennzahlen des Löschlaufs. Verklemmt der Löschlauf, ist das Ergebnis ein verklemmter Lauf."""
    erg1, t1 = vl.laufe(anlage(bauart, fahrzeuge, C.LOESCHEN), seed, lg_loeschen)
    if erg1.verklemmt:
        return Einzellauf(anlage(bauart, fahrzeuge, C.FOLGE), seed, True, None, {}, [], erg1.ende)
    zustand = tuple(tuple(b) for b in t1.hoehe)
    lauf = einzellauf(anlage(bauart, fahrzeuge, C.FOLGE), vl.Lager(anfang=zustand), seed + C.LADE_VERSATZ, pruefen)
    lauf.erstes_schiff = {"erw_umst": vl.erwartete_umstapelungen(t1.hoehe), "phi": t1.n_belegt / C.N_PLAETZE_GESAMT, "dauer_h": erg1.ende / 3_600_000, "hoehe_ende": [list(b) for b in t1.hoehe]}
    if lauf.werte is not None:
        lauf.werte.update(loesch_erw_umst=lauf.erstes_schiff["erw_umst"], loesch_phi=lauf.erstes_schiff["phi"], loesch_dauer_h=lauf.erstes_schiff["dauer_h"])
    return lauf


def lauf(betrieb: str, bauart: str, fahrzeuge: int, phi0: float, variante: str, seed: int, pruefen: bool = False) -> Einzellauf:
    """Ein Lauf einer Einstellung der Seite (alle drei Betriebe). φ0 = 0 ist der Kern; beim Folgeschiff ist es der Ladelauf mit `seed + LADE_VERSATZ` ohne Lager davor."""
    betrieb, phi0, variante = normiert(betrieb, phi0, variante)
    if betrieb == C.FOLGE:
        if phi0 == 0:
            return einzellauf(anlage(bauart, fahrzeuge, C.FOLGE), None, seed + C.LADE_VERSATZ, pruefen)
        return folgelauf(bauart, fahrzeuge, lager(C.LOESCHEN, phi0, variante), seed, pruefen)
    return einzellauf(anlage(bauart, fahrzeuge, betrieb), lager(betrieb, phi0, variante), seed, pruefen)


def kern_lauf(betrieb: str, bauart: str, fahrzeuge: int, seed: int) -> Einzellauf:
    """Der Bezugslauf ohne Lager mit demselben Zufall (beim Folgeschiff der Ladelauf mit Seed + LADE_VERSATZ)."""
    return lauf(betrieb, bauart, fahrzeuge, 0.0, C.VARIANTE_STANDARD[betrieb], seed)


# ------------------------------------------------------------------ vorgerechnete Werte

def schluessel(betrieb: str, bauart: str, fahrzeuge: int, phi0: float, variante: str) -> str:
    betrieb, phi0, variante = normiert(betrieb, phi0, variante)
    return "%s|%s|%d|%s" % (betrieb, bauart, fahrzeuge, fall(betrieb, phi0, variante))


def schluessel_fall(betrieb: str, bauart: str, fahrzeuge: int, name: str) -> str:
    return "%s|%s|%d|%s" % (betrieb, bauart, fahrzeuge, name)


def lade_precomputed(pfad: Path = PRECOMPUTED) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def vorhanden(daten: dict, *args) -> bool:
    return schluessel(*args) in daten["zellen"]


def werte(daten: dict, betrieb: str, bauart: str, fahrzeuge: int, phi0: float, variante: str, feld: str = "ganz") -> list:
    """Werte aller Zufalls-Seeds; verklemmte oder fehlgeschlagene Läufe stehen als None."""
    return daten["zellen"][schluessel(betrieb, bauart, fahrzeuge, phi0, variante)][feld]


def zelle(daten: dict, betrieb: str, bauart: str, fahrzeuge: int, name: str, feld: str = "ganz") -> list:
    return daten["zellen"][schluessel_fall(betrieb, bauart, fahrzeuge, name)][feld]


def beendet(w: list) -> list:
    return [x for x in w if x is not None]


def mittel(w) -> float:
    return sum(w) / len(w)


def mittel_beendet(w: list) -> float | None:
    b = beendet(w)
    return mittel(b) if b else None


def standardfehler(w) -> float:
    m = mittel(w)
    return math.sqrt(sum((x - m) ** 2 for x in w) / (len(w) - 1)) / math.sqrt(len(w))


@dataclass(frozen=True)
class Differenz:
    """Gepaarte Differenz a − b über die Zufalls-Seeds."""
    mittel: float
    se: float
    prozent: float          # mittel in Prozent des Mittels von `basis`
    n: int

    def deutlich(self, anteil_prozent: float = C.DEUTLICH_PROZENT, se: float = C.DEUTLICH_SE) -> bool:
        return self.prozent >= anteil_prozent and self.mittel >= se * self.se


def differenz(a: list, b: list, basis: list | None = None) -> Differenz:
    paare = [(x, y) for x, y in zip(a, b, strict=True) if x is not None and y is not None]
    d = [x - y for x, y in paare]
    ref = mittel([y for _, y in paare]) if basis is None else mittel(beendet(basis))
    return Differenz(mittel(d), standardfehler(d), 100 * mittel(d) / ref, len(d))


# ------------------------------------------------------------------ Darstellung von Zahlen

def komma(x: float, stellen: int = 1) -> str:
    return ("%.*f" % (stellen, x)).replace(".", ",")


def vorzeichen(x: float, stellen: int = 1) -> str:
    """Mit Vorzeichen und echtem Minus; was gerundet null ist, als ±0."""
    text = komma(abs(x), stellen)
    if float(text.replace(",", ".")) == 0:
        return "±" + text
    return ("+" if x > 0 else "−") + text


def tausend(x: float, stellen: int = 0) -> str:
    """Zahl mit Leerzeichen als Tausendertrenner (wie im Rest der Reihe: „7 020“) und Komma."""
    ganz, _, rest = komma(abs(x), stellen).partition(",")
    teile = []
    while len(ganz) > 3:
        teile.insert(0, ganz[-3:])
        ganz = ganz[:-3]
    teile.insert(0, ganz)
    return ("−" if x < 0 else "") + " ".join(teile) + ("," + rest if rest else "")


def prozent(x: float, stellen: int = 1) -> str:
    """Anteil 0 … 1 als Prozent mit Komma (ohne Zeichen)."""
    return komma(100 * x, stellen)
