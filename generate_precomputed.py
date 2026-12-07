"""Rechnet die Werte der Experimente vor und schreibt precomputed.json (mit Wiederaufnahme: was schon in der Datei steht, wird nicht noch einmal gerechnet).

    python generate_precomputed.py [Prozesse]

Raster (die 6 600 Läufe der Bestätigung von Stück 6, Zufalls-Seeds 8000 bis 8049; beim Folgeschiff der Löschlauf mit Seed s, der Ladelauf mit Seed s + 1 000):
* Laden: 6 Einstellungen (3 Bauarten × 3 und 6 Fahrzeuge je Brücke) × (Kern, φ0 0,3 / 0,5 / 0,7 / 0,9 mit Kosten und kostenlos) = 54 Zellen,
* Löschen: 6 Einstellungen × (Kern, φ0 0,3 / 0,5 / 0,7 zufällig und flach eingelagert) = 42 Zellen,
* Folgeschiff: 6 Einstellungen × (Kern, φ0 0,3 und 0,5, zufällig und flach eingelagert) = 30 Zellen (die Ladeläufe haben die Seeds 9000 bis 9049),
* Empfindlichkeit (Rahmen, 6 Fahrzeuge, Laden): E1 (Ziel nur dieselbe Bay), E2 (Anfangsbestand flach), E3 (höchstens 3 Lagen), je φ0 0,5 und 0,7 = 6 Zellen.
Zusammen 132 Zellen × 50 Zufalls-Seeds = 6 600 Zellenläufe. Jeder Zellenlauf wird mit Protokoll gerechnet und vom Protokollprüfer mit den Lagersätzen geprüft (Funde stehen in der Datei). In den 24 Zellen des
Folgeschiffs mit Lager kommt je Lauf der Löschlauf davor hinzu (zusammen 7 800 Simulationen); er läuft ohne Protokoll und ist dem Lauf der Löschen-Zelle derselben Einstellung gleich, der dort geprüft wird.
"""

import itertools
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import lag_constants as C
import lag_evaluation as ev
import ts_lager as vl


def phi_name(phi: float) -> str:
    return "%02d" % round(100 * phi)


def einstellung_von(betrieb: str, name: str):
    """Zellenname → (φ0, Variante) der Seite; None für die Zellen der Empfindlichkeit."""
    for phi in C.PHI_OPTIONEN[betrieb]:
        for variante in C.VARIANTEN[betrieb]:
            if ev.fall(betrieb, phi, variante) == name:
                return phi, variante
    return None


def namen(betrieb: str) -> list:
    """Alle Zellennamen eines Betriebs in fester Reihenfolge (Kern zuerst)."""
    aus = ["kern"]
    for phi in C.PHI_OPTIONEN[betrieb]:
        for variante in C.VARIANTEN[betrieb]:
            n = ev.fall(betrieb, phi, variante)
            if phi > 0 and n not in aus:
                aus.append(n)
    return aus


EMP_LAGER = {"E1": lambda phi: vl.Lager(phi0=phi, ziel="bay"), "E2": lambda phi: vl.Lager(phi0=phi, aufbau="flach"), "E3": lambda phi: vl.Lager(phi0=phi, n_lage=3)}


def auftraege() -> list:
    """(Betrieb, Bauart, Fahrzeuge je Brücke, Zellenname)."""
    aus = []
    for betrieb in C.BETRIEBE:
        for (bauart, fz), name in itertools.product(C.EINST, namen(betrieb)):
            aus.append((betrieb, bauart, fz, name))
    for e, phi in itertools.product(C.EMPFINDLICHKEIT, C.EMP_PHI):
        aus.append((C.LADEN, C.EMP_BAUART, C.EMP_FLOTTE, "%s_%s" % (e, phi_name(phi))))
    return aus


def seeds_von(betrieb: str) -> tuple:
    return C.MESS_SEEDS_B if betrieb == C.FOLGE else C.MESS_SEEDS


def einen_lauf(betrieb: str, bauart: str, fz: int, name: str, seed: int):
    """Ein Lauf der Zelle (mit Protokollprüfer); beim Folgeschiff ist `seed` der Seed des Ladelaufs (Löschseed = seed − 1 000)."""
    if name[0] == "E" and "_" in name:
        e, phi = name.split("_")
        return ev.einzellauf(ev.anlage(bauart, fz, C.LADEN), EMP_LAGER[e](int(phi) / 100), seed, pruefen=True)
    phi, variante = (0.0, C.VARIANTE_STANDARD[betrieb]) if name == "kern" else einstellung_von(betrieb, name)
    if betrieb == C.FOLGE and phi > 0:
        return ev.lauf(betrieb, bauart, fz, phi, variante, seed - C.LADE_VERSATZ, pruefen=True)
    if betrieb == C.FOLGE:
        return ev.einzellauf(ev.anlage(bauart, fz, C.FOLGE), None, seed, pruefen=True)
    return ev.lauf(betrieb, bauart, fz, phi, variante, seed, pruefen=True)


def rechne(auftrag, seeds=None) -> dict:
    """Alle Zufalls-Seeds einer Zelle (`seeds`: nur diese, für Stichproben)."""
    betrieb, bauart, fz, name = auftrag
    aus = {f: [] for f in ev.ALLE_FELDER}
    fehler = []
    for seed in (seeds_von(betrieb) if seeds is None else seeds):
        try:
            lauf = einen_lauf(betrieb, bauart, fz, name, seed)
        except Exception as e:                         # ein Fehler ist ein Befund, kein Messwert
            fehler.append("%d: %r" % (seed, e))
            lauf = None
        if lauf is None:
            werte = {f: None for f in ev.ALLE_FELDER}
            werte["status"] = ev.STATUS_FEHLER
        elif lauf.verklemmt:
            werte = {f: None for f in ev.ALLE_FELDER}
            werte.update(status=ev.STATUS_VERKLEMMT, funde=lauf.funde, dauer_h=lauf.stand_ms / 3_600_000)
        else:
            werte = {f: lauf.werte.get(f) for f in ev.ALLE_FELDER}
        for f in ev.ALLE_FELDER:
            aus[f].append(werte[f])
    stellen = {f: s for f, (_, s) in ev.FELDER.items()}
    stellen.update({f: None for f in ev.ZUSATZ}, dauer_h=None, funde=None, status=None)
    zelle = {f: [None if x is None else (x if stellen[f] is None else round(x, stellen[f])) for x in aus[f]] for f in ev.ALLE_FELDER}
    zelle["fehler"] = fehler
    return zelle


def main(prozesse: int):
    daten = {"seeds": list(C.MESS_SEEDS), "seeds_b": list(C.MESS_SEEDS_B), "zellen": {}}
    if ev.PRECOMPUTED.exists():
        daten = ev.lade_precomputed()
    alle = [a for a in auftraege() if ev.schluessel_fall(*a) not in daten["zellen"]]
    print("%d Zellen zu rechnen" % len(alle), flush=True)
    t0 = time.perf_counter()

    def speichern():
        daten["zellen"] = {k: daten["zellen"][k] for k in sorted(daten["zellen"])}
        ev.PRECOMPUTED.write_bytes((json.dumps(daten, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8"))

    with ProcessPoolExecutor(max_workers=prozesse) as pool:
        for i, (auftrag, ergebnis) in enumerate(zip(alle, pool.map(rechne, alle)), 1):
            daten["zellen"][ev.schluessel_fall(*auftrag)] = ergebnis
            if i % 10 == 0:
                speichern()
                print("%d von %d Zellen, %.0f s" % (i, len(alle), time.perf_counter() - t0), flush=True)
    speichern()
    print("fertig: %d Läufe, %.0f s" % (len(alle) * len(C.MESS_SEEDS), time.perf_counter() - t0), flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 12)
