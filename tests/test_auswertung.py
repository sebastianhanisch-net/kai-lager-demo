"""Kennzahlen, Schlüssel und Zahlenformate an von Hand nachrechenbaren Fällen."""

import math

import pytest

import lag_constants as C
import lag_evaluation as ev
import tk_anlage as an
import ts_sim


def test_anlage_zaehlt_den_pool_aus_drei_bruecken():
    a = ev.anlage(an.ATT, 6, "loeschen")
    assert (a.n_bruecken, a.n_fahrzeuge, a.plaetze_block, a.n_container, a.betrieb, a.variante) == (3, 18, 4, 500, "loeschen", an.ATT)
    assert ev.anlage(an.RAHMEN, 3, "folge").betrieb == "laden"                              # das Folgeschiff misst das zweite Schiff, das lädt


def test_feste_anlage_der_konstanten():
    assert (C.N_BRUECKEN, C.N_BLOECKE, C.N_CONTAINER, C.PLAETZE, C.FENSTER, C.N_STAPEL, C.N_LAGE, C.N_PLAETZE_GESAMT) == (3, 6, 500, 4, 4, 400, 4, 9600)
    a = ev.anlage(an.RAHMEN, 6, "laden")
    assert (a.n_bloecke, a.n_container, a.plaetze_block) == (C.N_BLOECKE, C.N_CONTAINER, C.PLAETZE)


def test_fall_und_normiert():
    assert ev.fall("laden", 0.5, "kostet") == "L50" and ev.fall("laden", 0.9, "kostenlos") == "K90" and ev.fall("laden", 0.0, "kostenlos") == "kern"
    assert ev.fall("loeschen", 0.3, "zufaellig") == "Z30" and ev.fall("loeschen", 0.7, "flach") == "F70"
    assert ev.fall("folge", 0.5, "zufaellig") == "BZ50" and ev.fall("folge", 0.3, "flach") == "BF30" and ev.fall("folge", 0.0, "flach") == "kern"
    assert ev.normiert("laden", 0.0, "kostenlos") == ("laden", 0.0, "kostet") and ev.normiert("loeschen", 0.0, "flach") == ("loeschen", 0.0, "zufaellig")
    assert ev.normiert("laden", 0.5, "kostenlos") == ("laden", 0.5, "kostenlos")


def test_lager_der_einstellung():
    assert ev.lager("laden", 0.0, "kostet") is None
    l = ev.lager("laden", 0.5, "kostenlos")
    assert (l.phi0, l.kostenlos, l.einlagern, l.aufbau, l.n_lage, l.ziel) == (0.5, True, "zufaellig", "zufaellig", 4, "block")
    l = ev.lager("loeschen", 0.7, "flach")
    assert (l.phi0, l.kostenlos, l.einlagern) == (0.7, False, "flach")


def test_schluessel_und_zugriff():
    assert ev.schluessel("laden", "RAHMEN", 6, 0.5, "kostet") == "laden|RAHMEN|6|L50"
    assert ev.schluessel("laden", "RAHMEN", 6, 0.0, "kostenlos") == "laden|RAHMEN|6|kern"                # ohne Lager ohne Wirkung der Variante
    assert ev.schluessel("folge", "ATT", 3, 0.3, "flach") == "folge|ATT|3|BF30"
    assert ev.schluessel_fall("laden", "RAHMEN", 6, "E2_70") == "laden|RAHMEN|6|E2_70"
    daten = {"zellen": {"laden|RAHMEN|6|L50": {"ganz": [1.0, None], "umst_je_auftrag": [0.5, 0.7]}}}
    assert ev.vorhanden(daten, "laden", "RAHMEN", 6, 0.5, "kostet") and not ev.vorhanden(daten, "laden", "RAHMEN", 6, 0.5, "kostenlos")
    assert ev.werte(daten, "laden", "RAHMEN", 6, 0.5, "kostet") == [1.0, None] and ev.werte(daten, "laden", "RAHMEN", 6, 0.5, "kostet", "umst_je_auftrag") == [0.5, 0.7]
    assert ev.zelle(daten, "laden", "RAHMEN", 6, "L50") == [1.0, None]
    assert ev.beendet([1.0, None, 3.0]) == [1.0, 3.0] and ev.mittel([1.0, 3.0]) == 2.0 and ev.mittel_beendet([None, None]) is None


def test_mittel_und_standardfehler():
    assert ev.standardfehler([1.0, 3.0]) == pytest.approx(1.0)                  # s = √2, durch √2
    assert ev.standardfehler([5.0, 5.0, 5.0]) == 0.0


def test_differenz_gepaart():
    v = ev.differenz([11.0, 13.0], [10.0, 10.0])
    assert (v.mittel, v.n) == (2.0, 2) and v.prozent == pytest.approx(20.0) and v.se == pytest.approx(math.sqrt(2) / math.sqrt(2) * 1.0)
    assert not ev.differenz([10.1, 10.1, 10.1], [10.0, 10.0, 10.0]).deutlich()          # 1 % < 2 %
    assert ev.differenz([10.5, 10.4, 10.6], [10.0, 10.0, 10.0]).deutlich()
    assert not ev.differenz([12.0, 8.0, 12.0, 8.0], [10.0] * 4).deutlich()               # Mittel 0 bei großer Streuung
    assert ev.differenz([11.0, 12.0, None], [10.0, 10.0, 10.0]).n == 2                                # ein verklemmter Lauf fällt aus beiden Seiten weg


def test_formate():
    assert ev.vorzeichen(5.25) == "+5,2" and ev.vorzeichen(-0.31) == "−0,3" and ev.vorzeichen(0.04) == "±0,0" and ev.vorzeichen(-0.04) == "±0,0"
    assert ev.komma(12.345) == "12,3" and ev.komma(0.987, 0) == "1"
    assert ev.tausend(3303.4) == "3 303" and ev.tausend(6600) == "6 600" and ev.tausend(999) == "999" and ev.tausend(-1234.56, 1) == "−1 234,6" and ev.tausend(1234567) == "1 234 567"
    assert ev.prozent(0.2543) == "25,4"


def test_ohne_lager_ist_der_kern_in_der_auswertung():
    """φ0 = 0: derselbe Lauf wie im Kern, Satz für Satz, in jedem Betrieb."""
    for betrieb in ("laden", "loeschen"):
        a = an.Anlage(variante=an.RAHMEN, betrieb=betrieb, n_fahrzeuge=6, n_container=250)
        kern = ts_sim.laufe(a, 7, protokoll=True)
        neu = ev.einzellauf(a, None, 7)
        assert neu.saetze == kern.saetze and not neu.verklemmt and neu.werte["umst_je_auftrag"] is None and neu.hoehe_anfang is None


def test_lauf_mit_phi_null_ist_der_kern_auch_beim_folgeschiff():
    k1 = ev.lauf("folge", an.ATT, 3, 0.0, "flach", 8003)
    k2 = ev.kern_lauf("folge", an.ATT, 3, 8003)
    assert k1.saetze == k2.saetze and k1.seed == 8003 + C.LADE_VERSATZ and k1.werte["ganz"] == k2.werte["ganz"]
    l = ev.lauf("laden", an.ATT, 3, 0.0, "kostenlos", 8003)
    assert l.werte["ganz"] == ev.kern_lauf("laden", an.ATT, 3, 8003).werte["ganz"]


def test_einzellauf_felder():
    a = ev.anlage(an.RAHMEN, 6, "laden")
    lauf = ev.einzellauf(a, ev.lager("laden", 0.5, "kostet"), 8000, pruefen=True)
    assert set(lauf.werte) >= set(ev.FELDER) | {"dauer_h", "funde", "status"} and lauf.funde == 0 and lauf.werte["status"] == ev.STATUS_OK
    w = lauf.werte
    assert 0 < w["ganz"] <= w["g"] and w["umst_gesamt"] > 0 and w["umst_je_auftrag"] == pytest.approx(w["umst_gesamt"] / 1500)
    assert 0 < w["umst_anteil_ohne"] < 1 and w["umst_max"] >= 1 and 0 < w["ausl_kran"] < 1 and w["phi_anfang"] == pytest.approx(0.5)
    assert w["erw_umst_anfang"] > 0 and w["umst_s_je_umstapelung"] > 0
    assert len(lauf.hoehe_anfang) == 6 and all(len(b) == 400 for b in lauf.hoehe_anfang) and sum(map(sum, lauf.hoehe_ende)) == sum(map(sum, lauf.hoehe_anfang)) - 1500


def test_einzellauf_loeschen_fuellt_das_lager():
    a = ev.anlage(an.ATT, 3, "loeschen")
    lauf = ev.einzellauf(a, ev.lager("loeschen", 0.3, "flach"), 8001, pruefen=True)
    assert lauf.funde == 0 and lauf.werte["umst_je_auftrag"] is None and lauf.werte["teil2_s"] > 0
    assert sum(map(sum, lauf.hoehe_ende)) == sum(map(sum, lauf.hoehe_anfang)) + 1500 and lauf.werte["phi_ende"] > lauf.werte["phi_anfang"]


def test_folgelauf_hat_das_erste_schiff_im_ergebnis():
    lauf = ev.lauf("folge", an.RAHMEN, 6, 0.5, "zufaellig", 8002, pruefen=True)
    assert lauf.funde == 0 and lauf.seed == 8002 + C.LADE_VERSATZ and lauf.erstes_schiff["phi"] > 0.5
    assert lauf.werte["loesch_phi"] == lauf.erstes_schiff["phi"] and lauf.werte["loesch_dauer_h"] == lauf.erstes_schiff["dauer_h"]
    assert lauf.werte["phi_anfang"] == pytest.approx(lauf.erstes_schiff["phi"]) and lauf.werte["erw_umst_anfang"] == pytest.approx(lauf.erstes_schiff["erw_umst"])
