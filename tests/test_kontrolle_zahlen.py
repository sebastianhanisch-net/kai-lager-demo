"""Kontrolle gegen die Rohdaten der Bestätigungsmessung (derselbe Baustein, dieselben Zufalls-Seeds 8000 bis 8049, vor dem Bau der Demo gerechnet).

Die Demo hat die 6 600 Läufe der Bestätigung ein zweites Mal gerechnet (`generate_precomputed.py`, mit `ts_lager` statt des Messbausteins `vm_lager`). Hier werden die Rohdaten Lauf für
Lauf mit den vorgerechneten Werten verglichen (Umschlag, Dauer, Umstapelungen auf 1e-9) und die Aussagen F1 bis F6 aus den Rohdaten mit eigenem Code neu berechnet
(ohne `lag_urteile`); jeder Unterschied über 1e-9 ist ein Fehler im Bau.
Die Rohdaten liegen außerhalb dieses Ordners (`terminalsimulation-planung/stueck6/ergebnisse/`); fehlen sie, wird übersprungen."""

import json
import math
from pathlib import Path

import pytest

import lag_constants as C
import lag_evaluation as ev
import lag_urteile as u

ROH = Path(__file__).resolve().parents[2] / "terminalsimulation-planung" / "stueck6" / "ergebnisse" / "roh_bestaetigung.json"
pytestmark = pytest.mark.skipif(not ROH.exists(), reason="roh_bestaetigung.json liegt nicht neben dem Demo-Ordner")
TOL = 1e-9
EINST = [(bt, fz) for bt in ("RAHMEN", "ATT", "STRADDLE") for fz in (3, 6)]


@pytest.fixture(scope="module")
def roh():
    return json.loads(ROH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def index(roh):
    """(Gruppe, Betrieb, Bauart, Fahrzeuge, Name) → {Seed: Lauf}."""
    aus = {}
    for x in roh:
        gruppe, betrieb, bauart, fz, name, seed = x["fall"]
        aus.setdefault((gruppe, betrieb, bauart, fz, name), {})[seed] = x
    return aus


def _roh_schluessel(betrieb, bauart, fz, name):
    """Zelle der Demo → Zelle der Rohdaten (die Bestätigung hat Gruppe A: Laden und Löschen, B: Folgeschiff, E: Empfindlichkeit)."""
    if "_" in name:
        return ("E", "laden", bauart, fz, name)
    if betrieb == "folge":
        return ("B", "laden", bauart, fz, name)
    return ("A", betrieb, bauart, fz, name)


def test_jeder_lauf_gleich(roh, index, vorgerechnet):
    """Umschlag, Dauer und Umstapelungen auf 1e-9, die Brückengrenze auf ihre Rundung; Status und Funde."""
    zahl = 0
    for key, z in vorgerechnet["zellen"].items():
        betrieb, bauart, fz, name = key.split("|")
        seeds = vorgerechnet["seeds_b"] if betrieb == "folge" else vorgerechnet["seeds"]
        zeilen = index[_roh_schluessel(betrieb, bauart, int(fz), name)]
        assert sorted(zeilen) == list(seeds), key
        for i, seed in enumerate(seeds):
            x = zeilen[seed]
            assert not x["verklemmt"] and z["status"][i] == ev.STATUS_OK and z["funde"][i] == x["funde"] == 0, (key, seed)
            assert abs(z["ganz"][i] - x["ganz"]) <= TOL, (key, seed)
            assert abs(z["dauer_h"][i] - x["dauer_h"]) <= TOL, (key, seed)
            assert abs(z["g"][i] - x["g_ganz"]) <= 1e-6, (key, seed)
            if "umst_je_auftrag" in x:
                assert abs(z["umst_je_auftrag"][i] - x["umst_je_auftrag"]) <= TOL and z["umst_gesamt"][i] == x["umst_gesamt"], (key, seed)
                assert abs(z["ausl_kran"][i] - x["ausl_kran"]) <= 1e-6 and abs(z["erw_umst_anfang"][i] - x["erw_umst_anfang"]) <= 1e-6, (key, seed)
            else:
                assert z["umst_je_auftrag"][i] is None, (key, seed)
            zahl += 1
    assert zahl == 6_600 == len(roh)


def _mittel(xs):
    return sum(xs) / len(xs)


def _w(index, gruppe, betrieb, e, name, feld="ganz"):
    zeilen = index[(gruppe, betrieb, e[0], e[1], name)]
    return [zeilen[s][feld] for s in sorted(zeilen)]


def _se(xs):
    m = _mittel(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) / math.sqrt(len(xs))


def test_f1_bis_f6_aus_den_rohdaten(roh, index, vorgerechnet):
    """Die Aussagen mit eigenem Code aus den Rohdaten, gegen die Rechnungen der Seite und gegen die Zahlen der Bestätigung (`stueck6/auswertung_ausgabe_bestaetigung.txt`)."""
    laden = lambda e, name, feld="ganz": _w(index, "A", "laden", e, name, feld)       # noqa: E731
    loeschen = lambda e, name, feld="ganz": _w(index, "A", "loeschen", e, name, feld)  # noqa: E731
    # F1: φ0 0,5 mit Kosten gegen den Kern, gepaart: Differenz mindestens 2 % von U(Kern) und mindestens 2 Standardfehler
    f1 = u.f1(vorgerechnet)
    ok1 = 0
    for e, x in zip(EINST, f1, strict=True):
        a, b = laden(e, "kern"), laden(e, "L50")
        d = [p - q for p, q in zip(a, b, strict=True)]
        md = _mittel(d)
        assert abs(x["diff"] - md) <= TOL and abs(x["se"] - _se(d)) <= TOL and abs(x["prozent"] - 100 * md / _mittel(a)) <= 1e-7
        assert abs(x["verlust"] - _mittel([100 * (1 - q / p) for p, q in zip(a, b, strict=True)])) <= 1e-7
        assert x["deutlich"] == (md >= 0.02 * _mittel(a) and md >= 2 * _se(d))
        ok1 += x["deutlich"]
    assert ok1 == 6
    # F2: Verlust bei φ0 0,9 minus bei φ0 0,3, gepaart je Zufalls-Seed; Mittel über sechs mindestens 2 Pp, in mindestens 5 von 6 mindestens 1 Pp
    je = []
    for e in EINST:
        a, v3, v9 = laden(e, "kern"), laden(e, "L30"), laden(e, "L90")
        je.append(_mittel([100 * (1 - q / p) - 100 * (1 - r / p) for p, q, r in zip(a, v3, v9, strict=True)]) * -1)
    f2 = u.f2(vorgerechnet)
    assert all(abs(p - q) <= 1e-7 for p, q in zip(je, f2["je"], strict=True)) and abs(_mittel(je) - f2["mittel"]) <= 1e-7
    assert round(_mittel(je), 2) == 14.25 and sum(x >= 1.0 for x in je) == 6
    # F3: [U(kostenlos) − U(Kosten)] / [U(Kern) − U(Kosten)] mindestens 75 %, wo der Verlust mindestens 2 % ist
    f3 = u.f3(vorgerechnet)
    ok3 = 0
    for e, x in zip(EINST, f3, strict=True):
        uk, ul, uc = (_mittel(laden(e, n)) for n in ("kern", "L50", "K50"))
        anteil = (uc - ul) / (uk - ul)
        assert abs(x["anteil"] - anteil) <= 1e-9 and x["gilt"] == (100 * (1 - ul / uk) >= 2.0)
        ok3 += x["gilt"] and anteil >= 0.75
    assert ok3 == sum(x["ok"] for x in f3) == 6
    # F4: Löschen, zufällige Einlagerung: Mittel gegen Mittel bei φ0 0,3 / 0,5 / 0,7 jeweils unter 2 % vom Kern
    f4 = u.f4(vorgerechnet)
    ok4, ausnahme = 0, []
    for e, x in zip(EINST, f4, strict=True):
        u0 = _mittel(loeschen(e, "kern"))
        abw = [100 * (_mittel(loeschen(e, "Z%02d" % p)) / u0 - 1) for p in (30, 50, 70)]
        assert all(abs(p - q) <= 1e-7 for p, q in zip(abw, x["abw"], strict=True))
        ok4 += all(abs(a) < 2.0 for a in abw)
        if not all(abs(a) < 2.0 for a in abw):
            ausnahme.append((e, round(abw[2], 2)))
    assert ok4 == 5 and ausnahme == [(("ATT", 3), 2.1)]
    # F5(a): Folgeschiff φ0 0,5: U(nach flach) − U(nach zufällig) in Pp von U0 (Kern des Ladelaufs), mindestens 1 Pp, in mindestens 4 von 6
    f5a = u.f5a(vorgerechnet)
    ok5a = 0
    for e, x in zip(EINST, f5a, strict=True):
        u0, z, f = (_w(index, "B", "laden", e, n) for n in ("kern", "BZ50", "BF50"))
        pp = _mittel([100 * (b - a) / c for a, b, c in zip(z, f, u0, strict=True)])
        assert abs(x["pp50"] - pp) <= 1e-7
        ok5a += pp >= 1.0
    assert ok5a == 6
    # F5(b): Löschen, „flach“ kostet gegen „zufällig“ (φ0 0,5) höchstens 1 Pp (Bezug: Kern des Löschens), in mindestens 4 von 6
    f5b = u.f5b(vorgerechnet)
    ok5b = 0
    for e, x in zip(EINST, f5b, strict=True):
        u0, z, f = (loeschen(e, n) for n in ("kern", "Z50", "F50"))
        pp = _mittel([100 * (a - b) / c for a, b, c in zip(z, f, u0, strict=True)])
        assert abs(x["pp50"] - pp) <= 1e-7
        ok5b += pp <= 1.0
    assert ok5b == 2 and sum(x["ok"] for x in f5b) == 2
    # F6: kein Lauf verklemmt, keiner mit Fund, keiner über 100 h; der längste dauert 30,3 h
    f6 = u.f6(vorgerechnet)
    assert f6["laeufe"] == len(roh) == 6_600 and f6["verklemmt"] == sum(x["verklemmt"] for x in roh) == 0
    assert f6["funde"] == sum(x["funde"] for x in roh) == 0 and f6["ueber"] == sum(x["dauer_h"] >= C.LAUFLAENGE_H for x in roh) == 0
    assert abs(f6["laengster"] - max(x["dauer_h"] for x in roh)) <= TOL and round(f6["laengster"], 1) == 30.3
    erf = u.erfuellt(vorgerechnet)
    assert erf == {"F1": True, "F2": True, "F3": True, "F4": True, "F5a": True, "F5b": False, "F6": True}


def test_verluste_der_bestaetigung(index, vorgerechnet):
    """Die Verluste je φ0 (Mittel der sechs Einstellungen) wie in der Bestätigung: rund 19 / 26 / 30 / 33 %."""
    aus = {}
    for p in (30, 50, 70, 90):
        v = []
        for e in EINST:
            a, b = _w(index, "A", "laden", e, "kern"), _w(index, "A", "laden", e, "L%02d" % p)
            v.append(_mittel([100 * (1 - q / r) for r, q in zip(a, b, strict=True)]))
        aus[p] = _mittel(v)
    assert [round(aus[p]) for p in (30, 50, 70, 90)] == [19, 26, 30, 33]
    assert all(abs(aus[round(100 * phi)] - x) <= 1e-7 for phi, x in u.f2(vorgerechnet)["verlust"].items())
