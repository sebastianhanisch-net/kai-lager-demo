"""Vorgerechnete Werte: vollständig, in sich stimmig, und eine Auswahl wird neu gerechnet."""

import math

import pytest

import generate_precomputed as gen
import lag_constants as C
import lag_evaluation as ev


def test_raster_ist_vollstaendig(vorgerechnet):
    erwartet = {ev.schluessel_fall(*a) for a in gen.auftraege()}
    assert len(erwartet) == len(gen.auftraege()) == 132
    assert set(vorgerechnet["zellen"]) == erwartet
    assert vorgerechnet["seeds"] == list(C.MESS_SEEDS) and len(C.MESS_SEEDS) == 50
    assert vorgerechnet["seeds_b"] == list(C.MESS_SEEDS_B) and (C.MESS_SEEDS[0], C.MESS_SEEDS[-1], C.MESS_SEEDS_B[0], C.MESS_SEEDS_B[-1]) == (8000, 8049, 9000, 9049)
    assert len(erwartet) * len(C.MESS_SEEDS) == 6_600
    je_betrieb = {b: sum(a[0] == b for a in gen.auftraege()) for b in C.BETRIEBE}
    assert je_betrieb == {"laden": 54 + 6, "loeschen": 42, "folge": 30}                       # Laden einschließlich der sechs Zellen der Empfindlichkeit


def test_jede_einstellung_der_seite_hat_eine_zelle(vorgerechnet):
    """Jede Auswahl, die die Seitenleiste erlaubt (Betrieb × Bauart × Fahrzeuge × φ0 × Variante), ist vorgerechnet."""
    for betrieb in C.BETRIEBE:
        for bauart, fz in C.EINST:
            for phi in C.PHI_OPTIONEN[betrieb]:
                for variante in C.VARIANTEN[betrieb]:
                    assert ev.vorhanden(vorgerechnet, betrieb, bauart, fz, phi, variante), (betrieb, bauart, fz, phi, variante)


def test_felder_und_plausibilitaet(vorgerechnet):
    for name, z in vorgerechnet["zellen"].items():
        assert set(z) == set(ev.ALLE_FELDER) | {"fehler"}, name
        assert all(len(z[f]) == 50 for f in ev.ALLE_FELDER), name
        assert z["fehler"] == [], name
        assert all(s == ev.STATUS_OK for s in z["status"]), name                       # kein Lauf verklemmt, keiner mit Fehler
        assert all(f == 0 for f in z["funde"]), name                                   # der Protokollprüfer findet nichts
        assert all(0 < x < C.LAUFLAENGE_H for x in z["dauer_h"]), name                 # unter der Schranke der Lauflänge
        assert all(0 < x < 100 for x in z["ganz"]), name
        betrieb, bauart, fz, fall = name.split("|")
        if fall == "kern":
            assert all(x is None for x in z["umst_je_auftrag"]) and all(x is None for x in z["ausl_kran"]), name      # ohne Lager keine Lagerzahlen
            continue
        assert all(0 < x <= 1 for x in z["ausl_kran"]), name
        assert all(0 < x < 1 for x in z["phi_anfang"]) and all(x > 0 for x in z["erw_umst_anfang"]), name
        if betrieb == "loeschen":
            assert all(x is None for x in z["umst_je_auftrag"]) and all(x > 0 for x in z["teil2_s"]), name           # beim Löschen wird nie umgestapelt
        else:
            assert all(x >= 0 for x in z["umst_je_auftrag"]) and all(x > 0 for x in z["umst_s_je_umstapelung"]), name
            assert all(x >= 0 for x in z["umst_max"]) and all(g == round(g) for g in z["umst_gesamt"]), name
            if fall.startswith("K"):
                assert all(x == 0 for x in z["umst_s_je_auftrag"]) and all(x == 0 for x in z["umst_anteil_kranzeit"]), name   # kostenlos: keine Kranzeit fürs Umstapeln
            else:
                assert all(x > 0 for x in z["umst_s_je_auftrag"]) and all(0 < x < 1 for x in z["umst_anteil_kranzeit"]), name
        if betrieb == "folge":
            assert all(x is not None for x in z["loesch_phi"]) == (fall != "kern") and all((x is None) == (fall == "kern") for x in z["loesch_dauer_h"]), name


def test_anfangsfuellgrad_stimmt_mit_dem_namen(vorgerechnet):
    """φ0 ist der Anteil der belegten Plätze zu Beginn: round(φ0 · 400 · Lagen) von 400 · Lagen Plätzen je Block, gleich für alle sechs Blöcke (Laden, Löschen und die Empfindlichkeit)."""
    for name, z in vorgerechnet["zellen"].items():
        betrieb, bauart, fz, fall = name.split("|")
        if fall == "kern" or betrieb == "folge":
            continue
        prozent = int(fall[-2:])
        soll = round(prozent / 100 * C.N_STAPEL * C.N_LAGE) / (C.N_STAPEL * C.N_LAGE)
        if fall.startswith("E3"):
            soll = round(prozent / 100 * C.N_STAPEL * 3) / (C.N_STAPEL * 3)                 # höchstens 3 Lagen: φ0 ist der Anteil der 1 200 Plätze
        assert all(x == pytest.approx(soll, abs=1e-6) for x in z["phi_anfang"]), name


def test_brueckengrenze_ist_obergrenze(vorgerechnet):
    """Kein Lauf ist schneller als die Brückengrenze desselben Zufalls-Seeds."""
    for name, z in vorgerechnet["zellen"].items():
        assert all(x <= g + 1e-5 for x, g in zip(z["ganz"], z["g"], strict=True)), name


def test_grenze_haengt_nicht_am_lager(vorgerechnet):
    """G folgt allein aus den gezogenen Dauern der Brücke: gleich für alle Fälle einer Anlage (Betrieb, Bauart, Fahrzeuge)."""
    je = {}
    for name, z in vorgerechnet["zellen"].items():
        betrieb, bauart, fz, fall = name.split("|")
        je.setdefault((betrieb, bauart, fz), []).append((fall, z["g"]))
    for schluessel, listen in je.items():
        assert all(g == listen[0][1] for _, g in listen), schluessel


def test_kern_von_laden_und_folgeschiff_haben_andere_seeds(vorgerechnet):
    """Der Kern des Folgeschiffs ist ein Ladelauf mit den Seeds 9000 bis 9049, der Kern des Ladens hat die Seeds 8000 bis 8049: Die Werte sind andere."""
    laden = vorgerechnet["zellen"]["laden|RAHMEN|6|kern"]["ganz"]
    folge = vorgerechnet["zellen"]["folge|RAHMEN|6|kern"]["ganz"]
    assert laden != folge and len(laden) == len(folge) == 50


def _pruefe(auftrag, erwartet: dict, index):
    seeds = gen.seeds_von(auftrag[0])
    neu = gen.rechne(auftrag, seeds=[seeds[i] for i in index])
    for feld in ev.ALLE_FELDER:
        for i, x in zip(index, neu[feld], strict=True):
            e = erwartet[feld][i]
            assert (x is None) == (e is None), (auftrag, feld, i)
            if x is not None:
                assert math.isclose(x, e, rel_tol=1e-9, abs_tol=2e-6), (auftrag, feld, i)


@pytest.mark.parametrize("auftrag", [
    ("laden", "RAHMEN", 6, "L50"), ("laden", "ATT", 3, "K70"), ("laden", "STRADDLE", 6, "kern"), ("loeschen", "STRADDLE", 3, "F50"), ("loeschen", "ATT", 6, "Z70"),
    ("folge", "RAHMEN", 6, "BF50"), ("folge", "ATT", 3, "BZ30"), ("folge", "STRADDLE", 3, "kern"), ("laden", "RAHMEN", 6, "E2_70"), ("laden", "RAHMEN", 6, "E3_50"),
    ("laden", "RAHMEN", 6, "E1_70"),
])
def test_stichprobe_neu_gerechnet(vorgerechnet, auftrag):
    _pruefe(auftrag, vorgerechnet["zellen"][ev.schluessel_fall(*auftrag)], (0, 49))
