"""Die Zahlen der Befunde und Grenzen in README und Seite aus den vorgerechneten Werten neu gebildet (eigener Code, ohne `lag_urteile`; was nicht dazugehört, nennt die README als „Messung dieser README, nicht im Test“).

Was hier gebildet wird, muss wörtlich in der README stehen (Zeilenumbrüche egal) und, wo die Seite dieselbe Zahl nennt, im Text der Seite (Streamlit-AppTest).
Die beiden Tabellen „Wo die Annahmen enden“ und „Was vor der Messung erwartet war“ stehen Wort für Wort auf der Seite und in der README; hier werden ihre Zeilen verglichen und ihre Zahlen neu gebildet.
"""

import itertools
import math
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import lag_constants as C

ROOT = Path(__file__).resolve().parent.parent
ERGEBNIS_S2 = ROOT.parent / "terminalsimulation-planung" / "stueck6" / "ERGEBNIS-S2.md"
BAUARTEN = ("RAHMEN", "ATT", "STRADDLE")
EINST = list(itertools.product(BAUARTEN, (3, 6)))
PHIS = (0.3, 0.5, 0.7, 0.9)


def k(x, n=1):
    return ("%.*f" % (n, x)).replace(".", ",")


def tausend(x, n=0):
    ganz, _, rest = k(abs(x), n).partition(",")
    ganz = "{:,}".format(int(ganz)).replace(",", " ")
    return ("−" if x < 0 else "") + ganz + ("," + rest if rest else "")


def pm(x, n=1):
    """Mit Vorzeichen und echtem Minus (gerundet null: ±)."""
    text = k(abs(x), n)
    if float(text.replace(",", ".")) == 0:
        return "±" + text
    return ("+" if x > 0 else "−") + text


def mittel(xs):
    return sum(xs) / len(xs)


def se(xs):
    mu = mittel(xs)
    return math.sqrt(sum((x - mu) ** 2 for x in xs) / (len(xs) - 1)) / math.sqrt(len(xs))


def bis(xs, n=1, f=k):
    lo, hi = f(min(xs), n), f(max(xs), n)
    return lo if lo == hi else "%s bis %s" % (lo, hi)


def zeile(d, betrieb, e, name, feld="ganz"):
    return d["zellen"]["%s|%s|%d|%s" % (betrieb, e[0], e[1], name)][feld]


def m(d, betrieb, e, name, feld="ganz"):
    return mittel(zeile(d, betrieb, e, name, feld))


def p(phi):
    return "%02d" % round(100 * phi)


def verlust(d, e, name, betrieb="laden"):
    """Mittel der Verluste je Zufalls-Seed gegen den Kern desselben Zufalls-Seeds."""
    return mittel([100 * (1 - x / y) for x, y in zip(zeile(d, betrieb, e, name), zeile(d, betrieb, e, "kern"), strict=True)])


@pytest.fixture(scope="module")
def d():
    import lag_evaluation

    return lag_evaluation.lade_precomputed()


@pytest.fixture(scope="module")
def text():
    return " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())


@pytest.fixture(scope="module")
def seite():
    """Alle Texte der Seite (Markdown, Meldungen, Beschriftungen) beim Start, in einer Zeichenkette."""
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    teile = [x.value for x in (*at.markdown, *at.caption, *at.info, *at.success, *at.warning, *at.error)]
    return " ".join(" ".join(teile).split())


def da(text, *teile):
    for t in teile:
        assert t in text, t


# ------------------------------------------------------------------ Raster und feste Größen

def test_raster(d, text):
    z = d["zellen"]
    assert len(z) == 132 and len(d["seeds"]) == 50 and d["seeds"][0] == 8000 and d["seeds"][-1] == 8049 and list(d["seeds"]) == list(range(8000, 8050))
    assert list(d["seeds_b"]) == list(range(9000, 9050))
    assert sum(1 for x in z if x.startswith("laden")) == 60 and sum(1 for x in z if x.startswith("loeschen")) == 42 and sum(1 for x in z if x.startswith("folge")) == 30
    assert 132 * 50 == 6_600 and all(len(c["ganz"]) == 50 for c in z.values())
    da(text, "132 Einstellungen", "je 50 Zufalls-Seeds (8000 bis 8049)", "6 600 Zellenläufe (132 × 50)", "Ladelauf den Zufalls-Seed s + 1 000 (9000 bis 9049)", "(132 Einstellungen × 50 Zufalls-Seeds)",
       "in den 24 Folgeschiff-Zellen mit Lager kommt je Lauf der Löschlauf davor hinzu (24 × 50 = 1 200 Läufe), gerechnet werden also 7 800 Simulationen")
    folge_mit_lager = [x for x in z if x.startswith("folge") and not x.endswith("|kern")]
    assert len(folge_mit_lager) == 24 and 6_600 + 24 * 50 == 7_800


def test_anlage_konstanten(text, seite):
    assert (40 * 10, 6 * 40 * 10 * 4) == (400, 9_600)
    assert C.FENSTER == 4 and C.PLAETZE == 4
    da(text, "400 Stapel (40 Bays × 10 Reihen)", "höchstens 4 Lagen", "9 600 Plätze", "500 Containern", "Auftragsfenster W = 4")
    da(seite, "40 Bays × 10 Reihen = 400 **Stapeln**", "9 600 Plätze", "je 500 Container")
    assert C.DEUTLICH_PROZENT == 2 and C.DEUTLICH_SE == 2
    da(text, "mindestens 2 % Unterschied und mindestens 2 Standardfehler")


def test_brueckengrenze(d, text, seite):
    """Die Brückengrenze hängt nur an den gezogenen Dauern der Brücke: eine für alle Zellen mit den Seeds 8000 bis 8049, eine für die Ladeläufe des Folgeschiffs (9000 bis 9049)."""
    g = {tuple(c["g"]) for kk, c in d["zellen"].items() if not kk.startswith("folge")}
    gf = {tuple(c["g"]) for kk, c in d["zellen"].items() if kk.startswith("folge")}
    assert len(g) == 1 and len(gf) == 1
    assert k(mittel(next(iter(g)))) == "39,6" and k(mittel(next(iter(gf)))) == "39,7"
    assert abs(mittel(next(iter(g))) - 39.58) < 0.01 and abs(mittel(next(iter(gf))) - 39.67) < 0.01
    # Obergrenze: Kein Lauf ist schneller als seine Brückengrenze (kleine Rundung der Grenze auf sechs Stellen)
    for kk, c in d["zellen"].items():
        assert all(x <= y + 1e-5 for x, y in zip(c["ganz"], c["g"], strict=True) if x is not None), kk
    da(text, "im Mittel über die Zufalls-Seeds 8000 bis 8049 39,6 Container je Brückenstunde (für die Ladeläufe des Folgeschiffs, Zufalls-Seeds 9000 bis 9049: 39,7)")


def test_loeschlauf_im_folgeschiff_ist_der_der_loeschen_zelle(d):
    """Der Löschlauf vor dem Ladelauf läuft ohne Protokoll und ohne Prüfer; er ist in Dauer und Füllgrad am Ende dem geprüften Lauf der Löschen-Zelle gleich (24 Zellen, 1 200 Läufe)."""
    n = 0
    for e in EINST:
        for prozent in ("30", "50"):
            for regel, fall in (("BZ", "Z"), ("BF", "F")):
                f = d["zellen"]["folge|%s|%d|%s%s" % (e[0], e[1], regel, prozent)]
                l_ = d["zellen"]["loeschen|%s|%d|%s%s" % (e[0], e[1], fall, prozent)]
                assert f["loesch_dauer_h"] == l_["dauer_h"] and [round(x, 6) for x in f["loesch_phi"]] == l_["phi_ende"]
                assert all(x == 0 for x in l_["funde"]) and all(x == 0 for x in l_["status"])        # dort ist er geprüft
                n += len(f["loesch_dauer_h"])
    assert n == 1_200


def test_containerzahl_e3_nach_dem_baustein():
    """E3 (höchstens 3 Lagen) bei φ0 0,5: φ0 bezieht sich auf 7 200 Plätze, also 3 600 statt 4 800 Container; mit φ0 2/3 sind es wieder 4 800."""
    import ts_lager as vl

    def n(phi, lagen):
        return sum(sum(vl.anfangsbestand(8000, j, phi, "zufaellig", lagen)) for j in range(6))

    assert (n(0.5, 4), n(0.5, 3), n(2 / 3, 3)) == (4_800, 3_600, 4_800) and 6 * 400 * 3 == 7_200 and 6 * 400 * 4 == 9_600


# ------------------------------------------------------------------ die Aussagen

def test_f1_volles_lager_kostet_umschlag(d, text, seite):
    ok = 0
    for e in EINST:
        diff = [a - b for a, b in zip(zeile(d, "laden", e, "kern"), zeile(d, "laden", e, "L50"), strict=True)]
        ok += mittel(diff) >= 0.02 * m(d, "laden", e, "kern") and mittel(diff) >= 2 * se(diff)
    assert ok == 6
    v = bis([verlust(d, e, "L50") for e in EINST])
    kern = bis([m(d, "laden", e, "kern") for e in EINST])
    mit = bis([m(d, "laden", e, "L50") for e in EINST])
    assert (v, kern, mit) == ("25,3 bis 25,7", "25,9 bis 28,9", "19,3 bis 21,5")
    da(text, "in 6 von 6 Einstellungen deutlich unter dem des Kerns", "der Verlust beträgt %s %% (Kern: %s Container je Brückenstunde, mit Lager: %s)" % (v, kern, mit))
    da(seite, "in 6 von 6 Einstellungen deutlich unter dem des Kerns (mindestens 2 %% und 2 Standardfehler): Der Verlust beträgt %s %%" % v)


def test_f2_verlust_waechst_mit_dem_fuellgrad(d, text, seite):
    mu = {phi: mittel([verlust(d, e, "L" + p(phi)) for e in EINST]) for phi in PHIS}
    assert [k(mu[phi]) for phi in PHIS] == ["18,9", "25,5", "29,8", "33,2"]
    je = []
    for e in EINST:
        v3 = [100 * (1 - x / y) for x, y in zip(zeile(d, "laden", e, "L30"), zeile(d, "laden", e, "kern"), strict=True)]
        v9 = [100 * (1 - x / y) for x, y in zip(zeile(d, "laden", e, "L90"), zeile(d, "laden", e, "kern"), strict=True)]
        je.append(mittel([b - a for a, b in zip(v3, v9, strict=True)]))
    assert k(mittel(je)) == "14,2" and sum(x >= 1.0 for x in je) == 6 and bis(je) == "14,0 bis 14,5"
    saetze = "18,9 %% bei φ0 0,3, 25,5 %% bei 0,5, 29,8 %% bei 0,7 und 33,2 %% bei 0,9; 0,9 minus 0,3: im Mittel %s Pp, in 6 von 6 Einstellungen mindestens 1 Pp" % k(mittel(je))
    da(text, saetze)
    da(seite, "im Mittel der sechs Einstellungen 18,9 % bei φ0 0,3, 25,5 % bei 0,5, 29,8 % bei 0,7 und 33,2 % bei 0,9 (0,9 minus 0,3: im Mittel 14,2 Pp, in 6 von 6 mindestens 1 Pp)")


def test_f3_verlust_kommt_vom_umstapeln(d, text, seite):
    kostenlos, anteil = [], []
    for e in EINST:
        uk, ul, uc = m(d, "laden", e, "kern"), m(d, "laden", e, "L50"), m(d, "laden", e, "K50")
        assert 100 * (1 - ul / uk) >= 2.0
        kostenlos.append(100 * (1 - uc / uk))
        anteil.append(100 * (uc - ul) / (uk - ul))
        assert anteil[-1] >= 75
    assert (bis(kostenlos), bis(anteil, 0)) == ("1,5 bis 2,0", "92 bis 94")
    da(text, "Bei kostenlosem Umstapeln bleiben bei φ0 0,5 nur 1,5 bis 2,0 % Verlust statt 25,3 bis 25,7 %: 92 bis 94 % des Verlusts verschwinden, wenn das Umstapeln nichts kostet (6 von 6 Einstellungen); der Rest hängt an allem anderen, was das Lager vom Kern unterscheidet")
    assert "nicht an der anderen Verteilung der Lagen" not in text
    da(seite, "bleiben bei φ0 0,5 nur 1,5 bis 2,0 % Verlust statt 25,3 bis 25,7 %: 92 bis 94 % des Verlusts verschwinden, wenn das Umstapeln nichts kostet (6 von 6 Einstellungen); der Rest hängt an allem anderen, was das Lager vom Kern unterscheidet")


def test_umstapelungen_zeit_exakt_und_auslastung(d, text, seite):
    je, exakt, zeit, ausl = {}, {}, {}, {}
    for phi in PHIS:
        n = "L" + p(phi)
        je[phi] = mittel([m(d, "laden", e, n, "umst_je_auftrag") for e in EINST])
        exakt[phi] = mittel([m(d, "laden", e, n, "erw_umst_anfang") for e in EINST])
        zeit[phi] = mittel([m(d, "laden", e, n, "umst_s_je_umstapelung") for e in EINST])
        ausl[phi] = mittel([m(d, "laden", e, n, "ausl_kran") for e in EINST])
    assert [k(je[x], 2) for x in PHIS] == ["0,48", "0,84", "1,12", "1,36"] and [k(je[x], 3) for x in PHIS] == ["0,483", "0,842", "1,121", "1,357"]
    assert [k(exakt[x], 3) for x in PHIS] == ["0,574", "0,895", "1,160", "1,389"]
    abw = {x: 100 * (je[x] / exakt[x] - 1) for x in PHIS}
    assert [pm(abw[x]) for x in PHIS] == ["−15,8", "−5,9", "−3,4", "−2,3"]
    assert bis(list(zeit.values())) == "64,8 bis 72,6"
    da(text, "Im Mittel 0,48 Umstapelungen je Ladeauftrag bei φ0 0,3, 0,84 bei 0,5, 1,12 bei 0,7 und 1,36 bei 0,9; je Umstapelung braucht der Kran 64,8 bis 72,6 s",
       "liegen 2,3 bis 15,8 % unter dem exakten Wert aus dem Anfangszustand (0,574 / 0,895 / 1,160 / 1,389 bei φ0 0,3 / 0,5 / 0,7 / 0,9)")
    da(seite, "Je Ladeauftrag sind es im Mittel 0,48 (φ0 0,3) bis 1,36 (φ0 0,9) Umstapelungen, je Umstapelung braucht der Kran 64,8 bis 72,6 s",
       "liegen im Mittel 2,3 bis 15,8 % unter dem exakten Wert aus dem Anfangszustand")
    # exakter Wert aus dem Endzustand (Mittel der sechs Einstellungen) und die Lage des Messwerts zwischen Anfangs- und Endwert
    ende = {phi: mittel([m(d, "laden", e, "L" + p(phi), "erw_umst_ende") for e in EINST]) for phi in PHIS}
    assert [k(ende[x], 3) for x in PHIS] == ["0,360", "0,765", "1,069", "1,301"]
    assert all(ende[x] < je[x] < exakt[x] for x in PHIS)
    da(text, "Naheliegende Deutung (nicht isoliert): Das Lager leert sich beim Laden; der exakte Wert aus dem Endzustand ist kleiner (0,360 / 0,765 / 1,069 / 1,301 bei φ0 0,3 / 0,5 / 0,7 / 0,9), und der Messwert liegt jeweils dazwischen")
    da(seite, "Naheliegende Deutung (nicht isoliert): Das Lager leert sich beim Laden; der exakte Wert aus dem Endzustand ist kleiner (0,360 / 0,765 / 1,069 / 1,301 bei φ0 0,3 / 0,5 / 0,7 / 0,9), und der Messwert liegt jeweils dazwischen")
    assert "weil sich das Lager beim Laden leert" not in text and "weil sich das Lager beim Laden leert" not in seite


def test_auslastung_je_einstellung_und_mit_umschlag_skaliert(d, text, seite):
    """Kranauslastung (Laden mit Kosten) im Mittel der sechs Einstellungen und je Einstellung und Füllgrad; der Überschlag der Vormessung mit dem Verhältnis der Umschläge skaliert (Rechnung)."""
    ausl = {phi: mittel([m(d, "laden", e, "L" + p(phi), "ausl_kran") for e in EINST]) for phi in (0.3, 0.5, 0.7)}
    je = [100 * m(d, "laden", e, "L" + p(phi), "ausl_kran") for e in EINST for phi in (0.3, 0.5, 0.7)]
    assert bis([100 * x for x in ausl.values()], 0) == "62 bis 63" and bis(je, 0) == "58 bis 66"
    skaliert = {}
    for phi, ue in C.UEBERSCHLAG_AUSLASTUNG.items():
        skaliert[phi] = ue * mittel([m(d, "laden", e, "L" + p(phi)) / m(d, "laden", e, "kern") for e in EINST])
        gemessen = 100 * ausl[phi]
        assert (ue - skaliert[phi]) > (skaliert[phi] - gemessen) > 0                      # der größere Teil der Lücke folgt rechnerisch aus dem längeren Lauf
    assert bis(list(skaliert.values()), 0) == "65 bis 66"
    teile = ("Gemessen sind 62 bis 63 % (Mittel der sechs Einstellungen; je Einstellung und Füllgrad 58 bis 66 %)", "ergeben sich 65 bis 66 %: Rechnerisch folgt der größere Teil der Lücke daraus, dass die Läufe länger dauern",
             "die Ursache der Lücke ist damit nicht geprüft")
    da(text, *teile, "(aus der Vormessung übernommen, hier nicht nachgerechnet)")
    da(seite, *teile, "(aus der Vormessung übernommen, hier nicht nachgerechnet)")
    assert "und doch fällt der Umschlag" not in text and "und doch fällt der Umschlag" not in seite


def test_auslastung_ueberschlag_ist_eine_konstante():
    assert C.UEBERSCHLAG_AUSLASTUNG == {0.3: 81, 0.5: 87, 0.7: 93}


def grenze_anteile(d):
    """Der Kern des Löschens in Prozent der Brückengrenze, je Einstellung (eigener Code)."""
    return {e: 100 * m(d, "loeschen", e, "kern") / m(d, "loeschen", e, "kern", "g") for e in EINST}


def test_f4_loeschen(d, text, seite):
    ok, alle, ausnahmen, je = 0, [], [], {}
    for e in EINST:
        u0 = m(d, "loeschen", e, "kern")
        abw = [100 * (m(d, "loeschen", e, "Z" + p(phi)) / u0 - 1) for phi in (0.3, 0.5, 0.7)]
        je[e] = abw
        alle += abw
        ok += all(abs(a) < 2 for a in abw)
        ausnahmen += [(e, a) for a in abw if abs(a) >= 2]
    assert ok == 5 and len(ausnahmen) == 1 and ausnahmen[0][0] == ("ATT", 3) and pm(ausnahmen[0][1], 2) == "+2,10"
    assert (pm(min(alle)), pm(max(alle))) == ("−0,5", "+2,1")
    assert bis([m(d, "loeschen", e, "kern") for e in EINST]) == "29,8 bis 39,6"
    assert [pm(x) for x in je[("ATT", 3)]] == ["−0,2", "+1,2", "+2,1"]
    da(text, "in 5 von 6 Einstellungen bei jedem φ0 (0,3, 0,5, 0,7) um weniger als 2 % vom Kern ab (insgesamt −0,5 bis +2,1 %); Ausnahme: ATT mit 3 Fahrzeugen je Brücke bei φ0 0,7 mit +2,1 %",
       "Kern des Löschens: 29,8 bis 39,6 Container je Brückenstunde", "„Wenig“ heißt hier: unter 2 % (Mittel gegen Mittel); das sagt nicht, dass die Abweichung null ist.")
    da(seite, "in 5 von 6 Einstellungen bei jedem φ0 um weniger als 2 % vom Kern ab (insgesamt −0,5 bis +2,1 %). Ausnahme: ATT mit 3 Fahrzeugen je Brücke bei φ0 0,7: +2,1 %", "„Wenig“ heißt hier: unter 2 % (Mittel gegen Mittel); das sagt nicht, dass die Abweichung null ist.")


def test_f4_deckeneffekt_kern_nahe_an_der_brueckengrenze(d, text, seite):
    """Der Kern des Löschens in Prozent der Brückengrenze; bei φ0 0,7 ist die Abweichung umso größer, je weiter der Kern von der Grenze liegt (gleiche Rangfolge in allen sechs Einstellungen), und die Abweichung wächst mit φ0."""
    anteil = grenze_anteile(d)
    name = {("RAHMEN", 6): "Rahmen mit 6", ("STRADDLE", 6): "Straddle mit 6", ("RAHMEN", 3): "Rahmen mit 3", ("STRADDLE", 3): "Straddle mit 3", ("ATT", 6): "ATT mit 6", ("ATT", 3): "ATT mit 3"}
    assert {e: k(x, 2) for e, x in anteil.items()} == {("RAHMEN", 3): "95,45", ("RAHMEN", 6): "99,70", ("ATT", 3): "75,16", ("ATT", 6): "92,52", ("STRADDLE", 3): "97,84", ("STRADDLE", 6): "99,96"}
    assert sum(x >= 95 for x in anteil.values()) == 4
    abw07, wachsen, klein = {}, 0, set()
    for e in EINST:
        u0 = m(d, "loeschen", e, "kern")
        abw = [100 * (m(d, "loeschen", e, "Z" + p(phi)) / u0 - 1) for phi in (0.3, 0.5, 0.7)]
        abw07[e] = abw[-1]
        if max(abs(x) for x in abw) < 0.2:
            klein.add(e)
        wachsen += abw[0] < abw[1] < abw[2]
    assert wachsen == 6 and klein == {("RAHMEN", 6), ("STRADDLE", 6)}
    assert sorted(EINST, key=lambda e: -anteil[e]) == sorted(EINST, key=lambda e: abw07[e])
    # die beiden Einstellungen, in denen „flach“ höchstens 1 Pp kostet (F5b), sind die beiden mit dem größten Anteil des Kerns an der Brückengrenze
    ok5b = set()
    for e in EINST:
        u0 = zeile(d, "loeschen", e, "kern")
        if mittel([100 * (z - f) / c for z, f, c in zip(zeile(d, "loeschen", e, "Z50"), zeile(d, "loeschen", e, "F50"), u0, strict=True)]) <= 1.0:
            ok5b.add(e)
    zwei_groesste = set(sorted(EINST, key=lambda e: -anteil[e])[:2])
    assert ok5b == zwei_groesste == {("RAHMEN", 6), ("STRADDLE", 6)} and min(anteil[e] for e in ok5b) > max(anteil[e] for e in EINST if e not in ok5b)
    liste = "; ".join("%s Fahrzeugen je Brücke: %s %%" % (name[e], k(anteil[e], 2)) for e in sorted(EINST, key=lambda e: -anteil[e]))
    teile = ("Der Kern des Löschens liegt in 4 von 6 Einstellungen bei mindestens 95 % der Brückengrenze 39,6 (", "): Dort lässt die Grenze dem Lager wenig Spielraum (Deutung, nicht isoliert).",
             "Bei φ0 0,7 ist die Abweichung umso größer, je weiter der Kern von der Grenze entfernt liegt (die Rangfolge der sechs Einstellungen nach dem Abstand zur Grenze und nach der Abweichung ist gleich).",
             "Die Abweichung wächst in 6 von 6 Einstellungen mit φ0 (ATT mit 3 Fahrzeugen je Brücke: −0,2 / +1,2 / +2,1 % bei φ0 0,3 / 0,5 / 0,7).", "Deutlich ist das nur in 4 von 6 Einstellungen: Bei Rahmen und Straddle mit 6 Fahrzeugen je Brücke bleibt sie unter 0,2 % und liegt im Rauschen (Standardfehler 0,15 bis 0,18 %).")
    for quelle in (text, seite):
        da(quelle, *teile)
        for e in EINST:
            da(quelle, "%s Fahrzeugen je Brücke: %s %%" % (name[e], k(anteil[e], 2)))
        da(quelle, "Die Einstellungen, in denen „flach“ höchstens 1 Pp kostet, sind die, in denen der Kern des Löschens bei mindestens 99,70 % der Brückengrenze liegt (in den übrigen bei höchstens 97,84 %); dort lässt die Grenze dem Lager wenig Spielraum (Deutung, nicht isoliert).")
    assert liste.startswith("Straddle mit 6 Fahrzeugen je Brücke: 99,96 %")


def test_f5_folgeschiff(d, text, seite):
    a50, a30, b50, rest = [], [], [], []
    for e in EINST:
        u0 = zeile(d, "folge", e, "kern")
        for prozent, ziel in (("30", a30), ("50", a50)):
            ziel.append(mittel([100 * (f - z) / c for z, f, c in zip(zeile(d, "folge", e, "BZ" + prozent), zeile(d, "folge", e, "BF" + prozent), u0, strict=True)]))
        u0l = zeile(d, "loeschen", e, "kern")
        b50.append(mittel([100 * (z - f) / c for z, f, c in zip(zeile(d, "loeschen", e, "Z50"), zeile(d, "loeschen", e, "F50"), u0l, strict=True)]))
    assert all(x >= 1.0 for x in a50) and (bis(a50), bis(a30)) == ("2,1 bis 2,7", "3,9 bis 4,4")
    assert sum(x <= 1.0 for x in b50) == 2 and bis(b50) == "0,2 bis 2,2"
    gut = [x for e, x in zip(EINST, b50, strict=True) if e[1] == 6 and e[0] != "ATT"]
    schlecht = [x for e, x in zip(EINST, b50, strict=True) if not (e[1] == 6 and e[0] != "ATT")]
    assert (bis(gut), bis(schlecht)) == ("0,2 bis 0,4", "1,5 bis 2,2")
    assert bis([m(d, "folge", e, "kern") for e in EINST]) == "25,9 bis 29,0"
    voll = {(r, ph): mittel([m(d, "folge", e, "%s%s" % (r, ph), "loesch_phi") for e in EINST]) for r in ("BZ", "BF") for ph in ("30", "50")}
    assert [k(100 * x, 0) for x in voll.values()] == ["46", "66", "46", "66"]                              # Anfangsbestand plus die 1 500 gelöschten Container, bezogen auf 9 600 Plätze
    assert abs((0.3 * 9_600 + 3 * 500) / 9_600 - voll[("BZ", "30")]) < 1e-9 and abs((0.5 * 9_600 + 3 * 500) / 9_600 - voll[("BZ", "50")]) < 1e-9
    da(text, "lädt das Folgeschiff bei φ0 0,5 (Füllgrad vor dem ersten Schiff; beim Laden des zweiten Schiffs ist das Lager zu 66 % gefüllt) um 2,1 bis 2,7 Pp schneller (6 von 6 Einstellungen mit mindestens 1 Pp), bei φ0 0,3 (dann zu 46 % gefüllt) um 3,9 bis 4,4 Pp", "Kern des Ladelaufs: 25,9 bis 29,0",
       "bei φ0 0,5 0,2 bis 2,2 Pp Umschlag; nur in 2 von 6 Einstellungen sind es höchstens 1 Pp (Rahmen und Straddle mit 6 Fahrzeugen: 0,2 bis 0,4 Pp, die übrigen vier: 1,5 bis 2,2 Pp)",
       "Ein Saldo beider Schiffe ist nicht ausgewertet")
    da(seite, "bei φ0 0,5 (Füllgrad vor dem ersten Schiff; beim Laden des zweiten Schiffs ist das Lager zu 66 % gefüllt) um 2,1 bis 2,7 Pp schneller (6 von 6 Einstellungen mit mindestens 1 Pp; bei φ0 0,3 (dann zu 46 % gefüllt) 3,9 bis 4,4 Pp)", "Nur in 2 von 6 Einstellungen sind es höchstens 1 Pp",
       "Ein Saldo beider Schiffe ist nicht ausgewertet")


def test_empfindlichkeit(d, text, seite):
    e = ("RAHMEN", 6)
    zeilen = {}
    for emp in ("E1", "E2", "E3"):
        for phi in (0.5, 0.7):
            std, neu = zeile(d, "laden", e, "L" + p(phi)), zeile(d, "laden", e, "%s_%s" % (emp, p(phi)))
            diff = [b - a for a, b in zip(std, neu, strict=True)]
            zeilen[(emp, phi)] = (mittel(diff), 100 * mittel(diff) / mittel(std))
    assert k(max(abs(zeilen[("E1", x)][1]) for x in (0.5, 0.7)), 2) == "0,74" and bis([zeilen[("E1", x)][0] for x in (0.5, 0.7)], 2, pm) == "−0,15 bis −0,06"
    e23 = [zeilen[(a, x)] for a in ("E2", "E3") for x in (0.5, 0.7)]
    assert bis([x[1] for x in e23]) == "4,0 bis 7,9" and bis([x[0] for x in e23], 2) == "0,81 bis 1,69"
    assert bis([zeilen[(a, 0.5)][0] for a in ("E2", "E3")]) == "1,4 bis 1,7"
    kennz = "Nebenmessung, nicht in precomputed.json und nicht im Test"
    da(text, "E1 (Umstapelziel zuerst nur dieselbe Bay) ändert den Umschlag um höchstens 0,74 %; das Standardziel liegt aber bei φ0 0,5 in rund 95 % und bei φ0 0,7 in rund 80 % der Umstapelungen schon in derselben Bay (" + kennz + ": Standardläufe, Rahmen, 6 Fahrzeuge je Brücke, Zufalls-Seeds 8000 bis 8004), E1 ist also ein schwacher Test auf das Umstapelziel",
       "bei φ0 0,5 und 0,7 um 4,0 bis 7,9 % (0,81 bis 1,69 Container je Brückenstunde); bei φ0 0,5 sind es 1,4 bis 1,7. E3 ändert zugleich die Zahl der Container: Bei φ0 0,5 liegen 3 600 statt 4 800 Container im Lager (φ0 bezieht sich auf die dann 7 200 Plätze)",
       "In einer Nebenmessung (nicht in precomputed.json und nicht im Test; Rahmen, 6 Fahrzeuge je Brücke, φ0 0,5, Zufalls-Seeds 8000 bis 8049) betrug der Verlust 25,7 % im Standard, 20,8 % bei E3 und 23,9 % bei E3 mit 4 800 Containern (φ0 2/3 bei 3 Lagen): Rund zwei Drittel des E3-Effekts (63 %) hängen demnach an der kleineren Containerzahl, nicht an der Lagengrenze (Deutung aus dieser Nebenmessung)")
    da(seite, "ändert den Umschlag um höchstens 0,74 % (−0,15 bis −0,06 Container je Brückenstunde). Das Standardziel liegt aber schon bei φ0 0,5 in rund 95 % und bei φ0 0,7 in rund 80 % der Umstapelungen in derselben Bay (" + kennz + ": Standardläufe, Rahmen, 6 Fahrzeuge je Brücke, Zufalls-Seeds 8000 bis 8004)",
       "um 4,0 bis 7,9 % (0,81 bis 1,69 Container je Brückenstunde; Rahmen, 6 Fahrzeuge je Brücke)", "Bei φ0 0,5 liegen 3 600 statt 4 800 Container im Lager",
       "betrug der Verlust 25,7 % im Standard, 20,8 % bei E3 und 23,9 % bei E3 mit 4 800 Containern")
    assert C.NEBEN_E1_GLEICHE_BAY == {0.5: 95, 0.7: 80} and C.NEBEN_E3 == {"standard": 25.7, "e3": 20.8, "gleich": 23.9, "anteil": 63}                # die Nebenmessungen stehen nur als Konstanten, nicht als Test
    # die Verluste „Standard“ und „E3“ der Nebenmessung sind aus den vorgerechneten Werten ableitbar (nur „E3 mit 4 800 Containern“ und die Bay-Anteile nicht)
    assert (k(verlust(d, e, "L50")), k(verlust(d, e, "E3_50"))) == ("25,7", "20,8")
    assert "E3: höchstens 3 Lagen (bei gleichem φ0 weniger Container)" in C.EMP_NAME["E3"]


def test_f6_kein_stillstand(d, text):
    z = d["zellen"].values()
    assert sum(len(c["status"]) for c in z) == 6_600 and all(s == 0 for c in z for s in c["status"]) and all(f == 0 for c in z for f in c["funde"])
    assert all(not c["fehler"] for c in z) if all("fehler" in c for c in z) else True
    laengster = max(x for c in z for x in c["dauer_h"])
    assert k(laengster) == "30,3" and laengster < 100
    da(text, "0 von 6 600 Zellenläufen verklemmt, kein Fehler, kein Fund des Prüfers (beim Folgeschiff ist der Ladelauf geprüft; der Löschlauf davor ist dem Lauf der Löschen-Zelle gleich); der längste Lauf dauert 30,3 h")


# ------------------------------------------------------------------ Tabellen: Seite = README

def zeilen_ab(quelle, ueberschrift_ende):
    """Die Zeilen der Tabelle, die vor `ueberschrift_ende` endet (letzte zusammenhängende Gruppe von „| …“-Zeilen davor), ohne Kopf und Trennzeile."""
    teil = quelle.split(ueberschrift_ende)[0].rstrip().splitlines()
    zs = []
    for zl in reversed(teil):
        if not zl.startswith("|"):
            break
        zs.append(zl)
    zs.reverse()
    return [" ".join(z.split()) for z in zs[2:]]


def test_grenzen_stehen_wort_fuer_wort_auf_seite_und_in_readme(d, seite):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    r = zeilen_ab(readme, "\n\n**Nicht validiert.**")
    assert len(r) == 7
    for zl in r:
        assert zl in seite or zl.strip("| ") in seite, zl[:60]
    da(" ".join(readme.split()), "In den vorgerechneten 6 600 Zellenläufen kam keine vor", "(2 835 Läufe mit Auftragsfenster, andere Zufalls-Seeds; liegt nicht in dieser Demo)")
    da(seite, "2 835 Läufe mit Auftragsfenster")
    for kopf in ("Der Anfangsbestand ist gezogen", "Kein Wissen um den Abholzeitpunkt", "Das Umstapelziel", "Die Auslastung des Krans", "F5(b) wurde verfehlt; bei F4 lag eine von sechs Einstellungen über der Schwelle", "Lager über mehrere Tage",
                 "Keine Verklemmung gefunden, bewiesen ist nichts"):
        assert any(kopf in zl for zl in r), kopf


def test_verfehlte_erwartungen_stehen_auf_seite_und_in_readme(d, seite):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    r = zeilen_ab(readme, "\n\n## Modell")
    assert len(r) == 5 and [zl.rsplit("|", 2)[1].strip() for zl in r] == ["F4", "F5(b)", "Band", "Auslastung", "Schranke"]
    for zl in r:
        assert zl in seite or zl.strip("| ") in seite, zl[:60]
    da(seite, "Der längste Lauf dauert 30,3 h.", "Im Mittel der sechs Einstellungen liegen sie bei φ0 0,3 15,8 % darunter, bei φ0 0,5 5,9 %", "Gemessen sind 62 bis 63 % (Mittel der sechs Einstellungen; je Einstellung und Füllgrad 58 bis 66 %): Der Kran ist nicht ausgelastet, und der Umschlag fällt trotzdem")
    da(seite, "Nur in 2 von 6 Einstellungen erfüllt; die Kosten liegen bei 0,2 bis 2,2 Pp", "In 5 von 6 Einstellungen erfüllt, das genügte nach der Schwelle (F4 gilt als erfüllt); ausgenommen ATT mit 3 Fahrzeugen je Brücke bei φ0 0,7 mit +2,10 %")


def test_suchlaeufe_stehen_in_ergebnis_s2():
    if not ERGEBNIS_S2.exists():
        pytest.skip("ERGEBNIS-S2.md liegt nicht neben dem Demo-Ordner")
    t = ERGEBNIS_S2.read_text(encoding="utf-8")
    assert "2 835" in t and "9500" in t


# ------------------------------------------------------------------ Texte, die eingeschränkt wurden

def test_aussagen_ueber_den_kern_und_den_pruefer(text, seite):
    da(text, "bitgleich der Kern-Kopie dieser Demo (Kern der Reihe; gegen die früheren Stücke selbst ist das nicht geprüft", "Protokollprüfer mit eigenen Formeln und den Lagersätzen (anderer Code, gleicher Urheber)",
       "unabhängig im Vorgehen, nicht im Urheber",
       "bei F1 und in der Tabelle der Experimente beziehen sich die 2 % auf den Umschlag des Kerns, bei den Vergleichen A gegen B auf der Seite auf den Umschlag von B")
    da(seite, "bitgleich der Kern-Kopie dieser Demo (Kern der Reihe; gegen die früheren Stücke selbst ist das nicht geprüft)")
    assert "unabhängigen Protokollprüfer" not in text and "bitgleich dem der ersten Stücke" not in text


def test_readme_nennt_das_repository_ohne_link_und_ohne_live_adresse(text):
    da(text, "`github.com/sebastianhanisch-net/kai-lager-demo` ist noch nicht angelegt")
    assert "](https://github.com/sebastianhanisch-net/kai-lager-demo" not in text and "https://github.com/sebastianhanisch-net/kai-lager-demo" not in text
    assert "sebastianhanisch-kai-lager-demo.streamlit.app" not in text and "Live ausprobieren" not in text
    for nr, name in enumerate(("entkopplung", "zuteilung", "vorab", "ladefolge", "schiff-lkw"), 1):
        assert "https://sebastianhanisch-kai-%s-demo.streamlit.app/" % name in text, name


def test_aussagen_ueber_den_zufall_gepaart_und_pruefer(text, seite):
    da(text, "dieselben Zufallszahlen für die Wahl der Container (der gewählte Container hängt vom Lagerzustand ab und ist daher nicht in jedem Fall derselbe; der Kern zieht seine Container aus anderen Zufallsströmen)",
       "Drei Vergleiche sind nicht gepaart: Der Anteil des Umstapelns am Verlust (F3), F4 und das Band vergleichen Mittel mit Mitteln derselben Zufalls-Seeds",
       "Jeder der 6 600 Zellenläufe wurde mit Protokoll gerechnet", "die zusätzlichen Löschläufe des Folgeschiffs liefen ohne Protokoll und sind dem Lauf der Löschen-Zelle derselben Einstellung gleich, der dort geprüft ist")
    da(seite, "die Zufallszahlen für die Wahl der Container und den Anfangsbestand fest und ist für A und B derselbe (der gewählte Container hängt vom Lagerzustand ab und ist daher nicht in jedem Fall derselbe; der Kern zieht seine Container aus anderen Zufallsströmen)")
    assert "dieselbe Wahl der Container" not in text and "dieselbe Wahl der Container" not in seite and "dieselben Container und Dauern" not in seite


def test_frei_zugaenglich_beschreibt_den_kern(text, seite):
    da(text, "liegt jeder Container frei zugänglich (nichts liegt über ihm; die Greifhöhe folgt einer gezogenen Lage 1 bis 4)")
    da(seite, "liegt jeder Container frei zugänglich (nichts liegt über ihm; die Greifhöhe folgt einer gezogenen Lage 1 bis 4)")
    assert "obenauf" not in text and "obenauf" not in seite and "und das kostet Kranzeit" not in text and "und das kostet Kranzeit" not in seite
    da(text, "und wer unten liegt, kostet Kranzeit für das Umstapeln darüber")
    da(seite, "und wer unten liegt, kostet Kranzeit für das Umstapeln darüber")


def test_seeds_der_vormessung_und_der_demo(text):
    da(text, "(andere Zufalls-Seeds, nicht Teil dieser Demo). Die Demo hat alles mit den Zufalls-Seeds 8000 bis 8049 neu gerechnet")


def test_f4_wird_nirgends_als_verfehlt_bezeichnet(text, seite):
    """F4 gilt nach der Schwelle (5 von 6) als erfüllt; eine Einstellung lag darüber. Nur F5(b) ist verfehlt."""
    for q in (text, seite):
        assert "F5(b) und F4 (einer von sechs) wurden verfehlt" not in q
        da(q, "F5(b) wurde verfehlt; bei F4 lag eine von sechs Einstellungen über der Schwelle** (die Aussage F4 gilt mit 5 von 6 als erfüllt)" if q is text else "bei F4 lag eine von sechs Einstellungen über der Schwelle")
    da(text, "ATT mit 3 Fahrzeugen, lag mit +2,1 % bei φ0 0,7 darüber")
    da(seite, "bei F4 genügten 5 von 6 Einstellungen, die Aussage gilt als erfüllt, und eine Einstellung lag darüber")


def test_pdf_hinweis_nennt_den_zuschlag_der_fahrzeuge():
    import lag_pdf_export as pdf
    import tk_anlage as an

    assert "Fahrzeuge behindern sich nicht." not in pdf.HINWEIS and "nur über einen festen Zuschlag von 20 % auf die Fahrzeit" in pdf.HINWEIS
    assert an.Anlage(n_fahrzeuge=3).behinderung == 1.2                                  # der Zuschlag: alle Fahrzeiten mal 1,2


def test_ohne_fenster_nebenmessung_steht_als_zaehlung_und_nicht_als_regel(text, seite):
    assert sum(C.NEBEN_OHNE_FENSTER["verklemmt"].values()) == 41 and C.NEBEN_OHNE_FENSTER["laeufe"] == 10
    teile = ("Ohne Fenster verklemmte der Kern in einer Nebenmessung (nicht in precomputed.json und nicht im Test; Laden, Zufalls-Seeds 8000 bis 8009, je Einstellung 10 Läufe) in 4 von 6 Einstellungen in jedem Lauf, "
             "bei ATT mit 3 Fahrzeugen je Brücke in 1 von 10 und bei Rahmen mit 3 Fahrzeugen je Brücke in keinem; mit Fenster verklemmte keiner der 60 Läufe")
    da(" ".join(text.split()), *teile) if False else da(text, *teile)
    da(seite, *teile)
    assert "ohne Fenster verklemmt schon der Kern" not in text.lower() and "ohne fenster verklemmt schon der kern" not in seite.lower()


def test_tabelle_zahl_und_test_nennt_nur_vorhandene_tests(text):
    """Jede in der README genannte Prüfung (`test_…`) gibt es, und die Tabelle steht in der README."""
    tabelle = text.split("## Tests", 1)[1].split("## Dateistruktur", 1)[0]
    namen = set(re.findall(r"`(test_[a-z0-9_]+)`", tabelle))
    assert len(namen) >= 12
    quelle = " ".join(p_.read_text(encoding="utf-8") for p_ in (ROOT / "tests").glob("test_*.py"))
    for n in namen:
        assert "def %s(" % n in quelle, n
    da(tabelle, "Messung dieser README, nicht im Test")
