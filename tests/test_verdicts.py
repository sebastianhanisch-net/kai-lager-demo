"""Urteils-Texte an handgesetzten Werten: Schwellen, Art der Aussage und die im Test genannten Zahlen des Textes."""

from types import SimpleNamespace

import lag_constants as C
import lag_evaluation as ev
import lag_urteile as u

E6 = [("RAHMEN", 3), ("RAHMEN", 6), ("ATT", 3), ("ATT", 6), ("STRADDLE", 3), ("STRADDLE", 6)]


def lauf(ganz, umst=None, verklemmt=False, stand_ms=0):
    return SimpleNamespace(verklemmt=verklemmt, stand_ms=stand_ms, werte=None if verklemmt else {"ganz": ganz, "umst_je_auftrag": umst})


def test_einzel():
    art, text = u.verdict_einzel("X", lauf(23.0, 0.8), None, None, 20.0)
    assert art == "info" and "schafft „X“ 23,0 Container je Brückenstunde." in text and "Das sind 20,0 % weniger als im Kern mit demselben Zufalls-Seed." in text
    assert "Der Kran stapelt im Mittel 0,80 Container je Ladeauftrag um." in text and text.endswith("Ein Lauf ist kein Mittel.")
    kern = u.verdict_einzel("Kern", lauf(30.0), None, None, None)[1]
    assert "weniger als im Kern" not in kern and "stapelt" not in kern                  # ohne Lager weder Verlust noch Umstapelungen
    assert "weniger als im Kern" not in u.verdict_einzel("X", lauf(31.0, 0.0), None, None, -3.0)[1]       # kein Verlust, kein Satz darüber
    text = u.verdict_einzel("X", lauf(21.0, 0.9), "Y", lauf(22.5))[1]
    assert "schafft „Y“ 1,5 Container je Brückenstunde mehr als „X“" in text and "derselbe Zufalls-Seed" in text and "0,90 Container je Ladeauftrag" in text
    assert "gleichauf" in u.verdict_einzel("X", lauf(22.01), "Y", lauf(22.0))[1]
    art, text = u.verdict_einzel("X", lauf(0, verklemmt=True, stand_ms=9_000_000), "Y", lauf(22.0))
    assert art == "error" and "„X“ ist in diesem Lauf verklemmt: Nach 2,5 h" in text
    assert u.verdict_einzel("X", lauf(22.0), "Y", lauf(0, verklemmt=True, stand_ms=3_600_000))[0] == "error"


def test_paar():
    gleich = [30.0] * 4
    art, text = u.verdict_paar("X", "Y", [31.0, 32.0, 31.0, 32.0], gleich)
    assert art == "success" and "„X“ liegt im Umschlag deutlich vor „Y“; „X“ liegt bei +5,0 % gegenüber „Y“ (Standardfehler 1,0 Prozentpunkte)." in text and "4 Zufalls-Seeds" in text
    art, text = u.verdict_paar("X", "Y", [29.0, 28.0, 29.0, 28.0], gleich)
    assert art == "warning" and "„Y“ liegt im Umschlag deutlich vor „X“; „X“ liegt bei −5,0 %" in text
    # klein, aber klar: unter der Schwelle „deutlich“ (2 %), aber mindestens 3 Standardfehler
    art, text = u.verdict_paar("X", "Y", [30.3, 30.4, 30.3, 30.4], gleich)
    assert art == "info" and "kein deutlicher Unterschied" not in text and "Der Unterschied ist klein (+1,2 % = 12 Standardfehler), liegt aber unter der Schwelle „deutlich“ (2 % und 2 Standardfehler" in text
    assert "die Prozent bezogen auf den Umschlag von „Y“" in text          # die 2 % beziehen sich auf B
    # nicht erkennbar: weniger als 3 Standardfehler, ob klein oder rauschend
    for a in ([34.0, 26.0, 34.0, 26.4], [30.2, 30.0, 30.2, 30.0]):
        art, text = u.verdict_paar("X", "Y", a, gleich)
        assert art == "info" and "kein deutlicher Unterschied" in text and "mindestens 2 % und 2 Standardfehler wären nötig, die Prozent bezogen auf den Umschlag von „Y“" in text and "klein" not in text
    # genau an der Kante: 3 Standardfehler gelten als klar, knapp darunter nicht
    assert u.KLAR_SE == 3 and C.DEUTLICH_PROZENT == 2.0 and C.DEUTLICH_SE == 2.0
    art, text = u.verdict_paar("X", "Y", gleich, gleich)
    assert art == "info" and "in allen Läufen denselben Umschlag" in text


def f1_werte(n_deutlich=6, lo=25.3, hi=25.7):
    return [{"e": e, "verlust": lo if i % 2 == 0 else hi, "deutlich": i < n_deutlich} for i, e in enumerate(E6)]


F2 = {"mittel": 14.25, "n1": 6, "verlust": {0.3: 18.9, 0.5: 25.5, 0.7: 29.8, 0.9: 33.2}}


def test_voll():
    art, text = u.verdict_voll(f1_werte(), F2)
    assert art == "success" and "bei φ0 0,5 in 6 von 6 Einstellungen deutlich unter dem des Kerns (mindestens 2 % und 2 Standardfehler): Der Verlust beträgt 25,3 bis 25,7 %." in text
    assert "18,9 % bei φ0 0,3, 25,5 % bei 0,5, 29,8 % bei 0,7 und 33,2 % bei 0,9 (0,9 minus 0,3: im Mittel 14,2 Pp, in 6 von 6 mindestens 1 Pp)" in text
    art, text = u.verdict_voll(f1_werte(4), F2)
    assert art == "info" and "in 4 von 6 Einstellungen" in text                                    # Schwelle: 5 von 6
    assert u.verdict_voll(f1_werte(5), F2)[0] == "success"
    assert u.verdict_voll(f1_werte(), {**F2, "mittel": 1.9})[0] == "info" and u.verdict_voll(f1_werte(), {**F2, "n1": 4})[0] == "info"


def test_woran():
    r3 = [{"e": e, "verlust": 25.0 + i / 10, "verlust_kostenlos": 1.5 + i / 10, "anteil": 0.92 + i / 100, "ok": True} for i, e in enumerate(E6)]
    um = {0.3: {"je_auftrag": 0.483, "s_je_umst": 72.6}, 0.9: {"je_auftrag": 1.357, "s_je_umst": 64.8}}
    art, text = u.verdict_woran(r3, um)
    assert art == "success" and "bleiben bei φ0 0,5 nur 1,5 bis 2,0 % Verlust statt 25,0 bis 25,5 %: 92 bis 97 % des Verlusts verschwinden, wenn das Umstapeln nichts kostet (6 von 6 Einstellungen)" in text
    assert "0,48 (φ0 0,3) bis 1,36 (φ0 0,9) Umstapelungen, je Umstapelung braucht der Kran 64,8 bis 72,6 s" in text
    assert "der Rest hängt an allem anderen, was das Lager vom Kern unterscheidet" in text and "einzeln nicht getrennt gemessen" in text
    assert "hängen am Umstapeln" not in text                                          # nicht als Ursache aus der Differenz zweier Läufe behauptet
    r3[0]["ok"] = r3[1]["ok"] = False
    assert u.verdict_woran(r3, um)[0] == "info" and "(4 von 6 Einstellungen)" in u.verdict_woran(r3, um)[1]


def test_loeschen():
    r4 = [{"e": e, "abw": [-0.2, 0.5, 1.4], "ok": True} for e in E6]
    art, text = u.verdict_loeschen(r4)
    assert art == "success" and "in 6 von 6 Einstellungen bei jedem φ0 um weniger als 2 % vom Kern ab (insgesamt −0,2 bis +1,4 %)" in text and "Ausnahme" not in text
    r4[2] = {"e": ("ATT", 3), "abw": [-0.2, 1.2, 2.1], "ok": False}
    art, text = u.verdict_loeschen(r4)
    assert art == "success" and "in 5 von 6" in text and "Ausnahme: ATT mit 3 Fahrzeugen je Brücke bei φ0 0,7: +2,1 %." in text
    r4[3] = {"e": ("ATT", 6), "abw": [-0.2, 1.2, 2.5], "ok": False}
    assert u.verdict_loeschen(r4)[0] == "info"


def test_folge():
    r5a = [{"e": e, "pp50": 2.0 + i / 10, "pp30": 4.0 + i / 10, "ok": True} for i, e in enumerate(E6)]
    r5b = [{"e": e, "pp50": 0.2 if i in (1, 5) else 2.0, "ok": i in (1, 5)} for i, e in enumerate(E6)]
    art, text = u.verdict_folge(r5a, r5b)
    assert art == "info" and "lädt das Folgeschiff bei φ0 0,5 (Füllgrad vor dem ersten Schiff) um 2,0 bis 2,5 Pp schneller (6 von 6 Einstellungen mit mindestens 1 Pp; bei φ0 0,3 4,0 bis 4,5 Pp)" in text
    mit = [{**x, "voll50": 0.66, "voll30": 0.46} for x in r5a]                          # mit den gemessenen Füllgraden vor dem zweiten Schiff
    assert "lädt das Folgeschiff bei φ0 0,5 (Füllgrad vor dem ersten Schiff; beim Laden des zweiten Schiffs ist das Lager zu 66 % gefüllt) um 2,0 bis 2,5 Pp schneller" in u.verdict_folge(mit, r5b)[1]
    assert "bei φ0 0,3 (dann zu 46 % gefüllt) 4,0 bis 4,5 Pp" in u.verdict_folge(mit, r5b)[1]
    assert "bezahlt dafür bei φ0 0,5 0,2 bis 2,0 Pp Umschlag: Nur in 2 von 6 Einstellungen sind es höchstens 1 Pp, die Erwartung „flach ist fast umsonst“ ist nicht bestätigt." in text
    assert "Ein Saldo beider Schiffe ist nicht ausgewertet" in text
    for x in r5b:
        x["ok"] = True
    assert u.verdict_folge(r5a, r5b)[0] == "success"
    for x in r5a[:3]:
        x["ok"] = False
    assert u.verdict_folge(r5a, r5b)[0] == "info"


def test_annahmen():
    emp = {(e, phi): {"u": 30.0, "verlust": 25.0, "diff": 0.1 if e == "E1" else 1.0 + phi, "se": 0.1, "prozent": 0.3 if e == "E1" else 5.0 + 10 * phi, "umst": 0.8}
           for e in ("E1", "E2", "E3") for phi in C.EMP_PHI}
    abw = {0.3: -15.8, 0.5: -5.9, 0.7: -3.4, 0.9: -2.3}
    art, text = u.verdict_annahmen(emp, abw)
    assert art == "info" and "ändert den Umschlag um höchstens 0,30 %" in text and "bei φ0 0,5 und 0,7 um 10,0 bis 12,0 %" in text and "liegen im Mittel 2,3 bis 15,8 % unter dem exakten Wert" in text


def test_alle():
    erf = {k: True for k in u.AUSSAGE}
    art, text = u.verdict_alle(erf)
    assert art == "success" and "Erfüllt (nach den Schwellen der Vormessung)" in text and "Nicht erfüllt" not in text
    art, text = u.verdict_alle({**erf, "F5b": False})
    assert art == "warning" and "Nicht erfüllt: Flach einlagern ist fast umsonst." in text


def test_schwellen_der_vormessung():
    assert (u.MEHRHEIT_F1_F3_F4, u.MEHRHEIT_F5, C.DEUTLICH_PROZENT, C.DEUTLICH_SE, C.LAUFLAENGE_H) == (5, 4, 2.0, 2.0, 100)
    assert u.bis([1.04, 1.01]) == "1,0" and u.bis([1.0, 2.0]) == "1,0 bis 2,0" and u.bis([-0.5, 2.1], 1, mit_vorzeichen=True) == "−0,5 bis +2,1"


def test_verfehlt_nennt_jede_verfehlte_aussage(vorgerechnet):
    k = [x[0] for x in u.verfehlt(vorgerechnet)]
    assert k == ["F4", "F5(b)", "Band", "Auslastung", "Schranke"]
    erf = u.erfuellt(vorgerechnet)
    assert not erf["F5b"]                                                         # was hier steht, ist wirklich verfehlt
    assert all(erf[x] for x in ("F1", "F2", "F3", "F4", "F5a", "F6"))             # F4 ist als Aussage erfüllt (5 von 6), die strenge Fassung („bei jedem φ0 in jeder Einstellung“) nicht
    assert "In 5 von 6 Einstellungen erfüllt, das genügte nach der Schwelle (F4 gilt als erfüllt); ausgenommen ATT mit 3 Fahrzeugen je Brücke bei φ0 0,7 mit +2,10 %." == dict((a, c) for a, b, c in u.verfehlt(vorgerechnet))["F4"]


def test_grenzen_hat_sieben_zeilen_mit_beiden_spalten(vorgerechnet):
    z = u.grenzen(vorgerechnet)
    assert len(z) == 7 and all(len(r) == 2 and r[0] and r[1] for r in z)
    assert "2,3 bis 15,8 %" in z[0][1] and "62 bis 63 %" in z[3][1] and "81 bis 93 %" in z[3][1] and "6 600 Zellenläufen" in z[6][1] and "2 835 Läufe" in z[6][1]
    assert z[4][0].startswith("**F5(b) wurde verfehlt; bei F4 lag eine von sechs Einstellungen über der Schwelle**") and "Nebenmessung (nicht in precomputed.json und nicht im Test" in z[4][1]


def test_paar_ohne_streuung_teilt_nicht_durch_null():
    art, text = u.verdict_paar("X", "Y", [30.1] * 4, [30.0] * 4)                       # gleiche Differenz in allen Läufen: Standardfehler 0
    assert art == "info" and "Der Unterschied ist klein (+0,3 %, in allen Läufen gleich groß)" in text
    assert u.verdict_paar("X", "Y", [33.0] * 4, [30.0] * 4)[0] == "success"


def paar_art(a, b):
    """Die Einteilung nach der Regel, unabhängig vom Text: deutlich, klein aber klar (mindestens 3 Standardfehler) oder nicht erkennbar."""
    v = ev.differenz(a, b)
    if v.mittel == 0 and v.se == 0:
        return "gleich"
    if abs(v.prozent) >= C.DEUTLICH_PROZENT and abs(v.mittel) >= C.DEUTLICH_SE * v.se:
        return "deutlich"
    return "klein" if abs(v.mittel) >= u.KLAR_SE * v.se else "nicht erkennbar"


def alle_paare(d):
    """Alle Paare, die die Seite vergleichen kann: jede Zelle gegen den Kern und jede Variante gegen ihr Gegenstück (gleicher Füllgrad)."""
    paare = []
    for betrieb in (C.LADEN, C.LOESCHEN, C.FOLGE):
        for bauart, fahrzeuge in u.EINST:
            def z(name):
                return d["zellen"][ev.schluessel_fall(betrieb, bauart, fahrzeuge, name)]["ganz"]
            namen = sorted(n for n in (k.split("|")[3] for k in d["zellen"] if k.startswith("%s|%s|%d|" % (betrieb, bauart, fahrzeuge))) if n != "kern" and not n.startswith("E"))
            for n in namen:
                paare.append((betrieb, bauart, fahrzeuge, n, "kern", z(n), z("kern")))
            gegen = {"L": "K", "Z": "F", "BZ": "BF"}
            for n in namen:
                for vorn, hinten in gegen.items():
                    if n.startswith(vorn) and n[len(vorn):].isdigit():
                        paare.append((betrieb, bauart, fahrzeuge, n, hinten + n[len(vorn):], z(n), z(hinten + n[len(vorn):])))
    return paare


def test_jedes_paar_der_seite_bekommt_genau_eine_der_drei_aussagen(vorgerechnet):
    paare = alle_paare(vorgerechnet)
    assert len(paare) > 100
    zaehler = {"deutlich": 0, "klein": 0, "nicht erkennbar": 0, "gleich": 0}
    for betrieb, bauart, fahrzeuge, n, gegen, a, b in paare:
        art = paar_art(a, b)
        zaehler[art] += 1
        text = u.verdict_paar("A", "B", a, b)[1]
        sagen = ("liegt im Umschlag deutlich vor" in text, "Der Unterschied ist klein (" in text, "kein deutlicher Unterschied zu erkennen" in text, "in allen Läufen denselben Umschlag" in text)
        assert sum(sagen) == 1 and sagen == {"deutlich": (True, False, False, False), "klein": (False, True, False, False), "nicht erkennbar": (False, False, True, False), "gleich": (False, False, False, True)}[art], (betrieb, bauart, fahrzeuge, n, gegen)
    assert zaehler["klein"] > 0 and zaehler["nicht erkennbar"] > 0 and zaehler["deutlich"] > 0       # alle drei Aussagen kommen vor
    assert zaehler["gleich"] == 0


def test_die_beiden_beispiele_der_pruefung_sind_klein_aber_klar(vorgerechnet):
    d = vorgerechnet

    def z(betrieb, bauart, fahrzeuge, name):
        return d["zellen"][ev.schluessel_fall(betrieb, bauart, fahrzeuge, name)]["ganz"]

    # Löschen, Rahmen, 3 Fahrzeuge, φ0 0,5: „flach“ gegen „zufällig“ (A = zufällig, B = flach): 1,6 %, nicht „deutlich“ im Sinn der Schwelle, aber weit über dem Rauschen
    text = u.verdict_paar("zufällig", "flach", z(C.LOESCHEN, "RAHMEN", 3, "Z50"), z(C.LOESCHEN, "RAHMEN", 3, "F50"))[1]
    assert "Der Unterschied ist klein" in text
    # Laden, kostenloses Umstapeln gegen den Kern bei φ0 0,5 (Rahmen, 6): der Rest-Verlust ist klein, aber klar von null verschieden
    text = u.verdict_paar("kostenlos", "Kern", z(C.LADEN, "RAHMEN", 6, "K50"), z(C.LADEN, "RAHMEN", 6, "kern"))[1]
    assert "Der Unterschied ist klein" in text
