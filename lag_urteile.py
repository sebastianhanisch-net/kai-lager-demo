"""Die Aussagen der Vormessung (F1 bis F6) mit denselben Schwellen auf den vorgerechneten Werten, und die Urteils-Texte der Seite.

Die Rechnungen stehen hier als reine Funktionen auf den vorgerechneten Werten (`precomputed.json`), die Urteile (`verdict_*`) als reine Funktionen
`-> (Art, Text)` auf deren Ergebnissen; `tests/test_verdicts.py` prüft sie an handgesetzten Werten, `tests/test_kontrolle_zahlen.py` die Rechnungen gegen
die Rohdaten der Bestätigungsmessung. Die Vergleiche sind gepaart über die Zufalls-Seeds, außer dem Anteil des Umstapelns (F3), F4 und dem Band: Diese drei vergleichen Mittel mit Mitteln derselben
Zufalls-Seeds. Pp heißt Prozentpunkte von U₀, dem Umschlag des Kerns (ohne Lager) desselben Zufalls-Seeds.
"""

import lag_constants as C
import lag_evaluation as ev

EINST = C.EINST                                        # die sechs Einstellungen: 3 Bauarten × 3 und 6 Fahrzeuge je Brücke
MEHRHEIT_F1_F3_F4 = 5                                  # „in mindestens 5 von 6 Einstellungen“
MEHRHEIT_F5 = 4                                        # „in mindestens 4 von 6“
KLAR_SE = 3                                            # ab so vielen Standardfehlern gilt ein Unterschied unterhalb der Schwelle „deutlich“ als klein, aber klar von null verschieden
SUCHE_LAEUFE = 2835                                    # Suche nach Verklemmung vor dem Bau (stueck6/ERGEBNIS-S2.md): Läufe mit Auftragsfenster, keiner verklemmt
K = ev.komma


def zz(d, betrieb, e, name, feld="ganz") -> list:
    """Die Werte aller Zufalls-Seeds einer Zelle (Betrieb, (Bauart, Fahrzeuge), Name des Falls)."""
    return d["zellen"]["%s|%s|%d|%s" % (betrieb, e[0], e[1], name)][feld]


def paar(a, b, f) -> list:
    """f(a_i, b_i) über die Zufalls-Seeds; Läufe, die verklemmt oder fehlgeschlagen sind (None), fallen aus beiden Seiten weg."""
    return [f(x, y) for x, y in zip(a, b, strict=True) if x is not None and y is not None]


def m(xs) -> float:
    return ev.mittel(ev.beendet(xs))


def verlust_je_seed(d, betrieb, e, name, kern_betrieb=None) -> list:
    """100 · (1 − U / U₀) je Zufalls-Seed, U₀ der Kern desselben Zufalls-Seeds (beim Folgeschiff der Ladelauf mit Seed + 1 000)."""
    return paar(zz(d, betrieb, e, name), zz(d, kern_betrieb or betrieb, e, "kern"), lambda u, u0: 100 * (1 - u / u0))


def verlust(d, betrieb, e, name) -> float:
    """Verlust an Umschlag gegen den Kern in Prozent von U₀: Mittel der Verluste je Zufalls-Seed."""
    return m(verlust_je_seed(d, betrieb, e, name))


def bis(xs, stellen=1, einheit="", mit_vorzeichen=False) -> str:
    """„a bis b“ (kleinster bis größter Wert); sind beide gerundet gleich, steht nur ein Wert."""
    f = ev.vorzeichen if mit_vorzeichen else ev.tausend
    lo, hi = f(min(xs), stellen), f(max(xs), stellen)
    return "%s%s" % (lo if lo == hi else "%s bis %s" % (lo, hi), (" " + einheit) if einheit else "")


def p(phi: float) -> str:
    return K(phi, 1)


def n_von(n: int, von: int = len(EINST)) -> str:
    return "%d von %d" % (n, von)


def an_grenze(d, betrieb, e) -> float:
    """Der Kern (Mittel des Umschlags) in Prozent der Brückengrenze (Mittel; sie hängt nicht vom Lager ab)."""
    return 100 * m(zz(d, betrieb, e, "kern")) / m(zz(d, betrieb, e, "kern", "g"))


def _e_lang(e) -> str:
    return "%s mit %d Fahrzeugen je Brücke" % (C.BAUART_KURZ[e[0]], e[1])


# ------------------------------------------------------------------ die sechs Aussagen

def f1(d) -> list:
    """Umstapeln kostet Ladeumschlag (φ0 0,5, mit Kosten): U deutlich unter U(Kern), wenn die gepaarte Differenz mindestens 2 % von U(Kern) und mindestens 2 Standardfehler beträgt. Je Einstellung."""
    aus = []
    for e in EINST:
        a, b = zz(d, "laden", e, "kern"), zz(d, "laden", e, "L50")
        diff = paar(a, b, lambda x, y: x - y)
        md, se = ev.mittel(diff), ev.standardfehler(diff)
        u0 = m(a)
        aus.append({"e": e, "u0": u0, "u": m(b), "diff": md, "se": se, "prozent": 100 * md / u0, "verlust": verlust(d, "laden", e, "L50"),
                    "deutlich": md >= C.DEUTLICH_PROZENT / 100 * u0 and md >= C.DEUTLICH_SE * se})
    return aus


def f2(d) -> dict:
    """Der Verlust wächst mit dem Füllgrad: Verlust bei φ0 0,9 minus bei φ0 0,3 (gepaart je Zufalls-Seed), im Mittel der sechs Einstellungen mindestens 2 Pp, und in mindestens 5 von 6 mindestens 1 Pp."""
    je = []
    for e in EINST:
        v3, v9 = verlust_je_seed(d, "laden", e, "L30"), verlust_je_seed(d, "laden", e, "L90")
        je.append(ev.mittel([y - x for x, y in zip(v3, v9, strict=True)]))
    return {"je": je, "mittel": ev.mittel(je), "n1": sum(x >= 1.0 for x in je),
            "verlust": {phi: ev.mittel([verlust(d, "laden", e, "L" + "%02d" % round(100 * phi)) for e in EINST]) for phi in C.PHI_LADEN}}


def f3(d) -> list:
    """Der Verlust kommt vom Umstapeln, nicht von der anderen Verteilung der Lagen (φ0 0,5): [U(kostenlos) − U(Kosten)] / [U(Kern) − U(Kosten)] mindestens 75 %, wo der Verlust mindestens 2 % ist."""
    aus = []
    for e in EINST:
        uk, ul, uc = (m(zz(d, "laden", e, n)) for n in ("kern", "L50", "K50"))
        v = 100 * (1 - ul / uk)
        anteil = (uc - ul) / (uk - ul)
        aus.append({"e": e, "verlust": v, "verlust_kostenlos": 100 * (1 - uc / uk), "anteil": anteil, "gilt": v >= 2.0, "ok": v >= 2.0 and anteil >= 0.75})
    return aus


def f4(d) -> list:
    """Das Löschen spürt das Lager wenig (zufällige Einlagerung): |U − U(Kern)| unter 2 % von U(Kern) bei jedem φ0 0,3 / 0,5 / 0,7, Mittel gegen Mittel. Je Einstellung."""
    aus = []
    for e in EINST:
        u0 = m(zz(d, "loeschen", e, "kern"))
        abw = [100 * (m(zz(d, "loeschen", e, "Z%02d" % round(100 * phi))) / u0 - 1) for phi in C.PHI_LOESCHEN]
        aus.append({"e": e, "abw": abw, "ok": all(abs(x) < 2.0 for x in abw), "an_grenze": an_grenze(d, "loeschen", e), "g": m(zz(d, "loeschen", e, "kern", "g"))})
    return aus


def f5a(d) -> list:
    """Das Lager hat ein Gedächtnis: Folgeschiff bei φ0 0,5, U(nach flach eingelagert) − U(nach zufällig eingelagert) in Pp von U₀ (Kern des Ladelaufs), mindestens 1 Pp; auch φ0 0,3. Je Einstellung."""
    aus = []
    for e in EINST:
        u0 = zz(d, C.FOLGE, e, "kern")
        je = {}
        for prozent in ("30", "50"):
            z, f = zz(d, C.FOLGE, e, "BZ" + prozent), zz(d, C.FOLGE, e, "BF" + prozent)
            diff = [100 * (b - a) / c for a, b, c in zip(z, f, u0, strict=True) if None not in (a, b, c)]
            je[prozent] = (ev.mittel(diff), ev.standardfehler(diff))
        aus.append({"e": e, "pp50": je["50"][0], "se50": je["50"][1], "pp30": je["30"][0], "se30": je["30"][1], "ok": je["50"][0] >= 1.0,
                    "voll50": m(zz(d, C.FOLGE, e, "BZ50", "loesch_phi")), "voll30": m(zz(d, C.FOLGE, e, "BZ30", "loesch_phi"))})
    return aus


def f5b(d) -> list:
    """Flach einlagern ist nicht umsonst: Beim Löschen kostet „flach“ gegen „zufällig“ (φ0 0,5) höchstens 1 Pp Umschlag (Bezug U(Kern) des Löschens); auch φ0 0,3 und 0,7. Je Einstellung."""
    aus = []
    for e in EINST:
        u0 = zz(d, "loeschen", e, "kern")
        je = {}
        for prozent in ("30", "50", "70"):
            z, f = zz(d, "loeschen", e, "Z" + prozent), zz(d, "loeschen", e, "F" + prozent)
            diff = [100 * (a - b) / c for a, b, c in zip(z, f, u0, strict=True) if None not in (a, b, c)]
            je[prozent] = (ev.mittel(diff), ev.standardfehler(diff))
        aus.append({"e": e, "pp30": je["30"][0], "pp50": je["50"][0], "se50": je["50"][1], "pp70": je["70"][0], "ok": je["50"][0] <= 1.0, "an_grenze": an_grenze(d, "loeschen", e)})
    return aus


def f6(d) -> dict:
    """Kein Stillstand, kein Überlauf: keiner der Läufe verklemmt oder fehlgeschlagen, kein Fund des Protokollprüfers, kein Lauf über 100 h."""
    zellen = d["zellen"].values()
    status = [s for z in zellen for s in z["status"]]
    laenge = [x for z in zellen for x in z["dauer_h"] if x is not None]
    return {"laeufe": len(status), "verklemmt": sum(s == ev.STATUS_VERKLEMMT for s in status),
            "fehler": sum(s == ev.STATUS_FEHLER for s in status) + sum(len(z["fehler"]) for z in zellen),
            "ueber": sum(x >= C.LAUFLAENGE_H for x in laenge), "funde": sum(f for z in zellen for f in z["funde"] if f is not None), "laengster": max(laenge)}


def erfuellt(d) -> dict:
    """Die sechs Aussagen (F5 in zwei Teilen) mit ihren Schwellen: wahr, wenn erfüllt."""
    r1, r2, r3, r4, r5a, r5b, r6 = f1(d), f2(d), f3(d), f4(d), f5a(d), f5b(d), f6(d)
    return {"F1": sum(x["deutlich"] for x in r1) >= MEHRHEIT_F1_F3_F4, "F2": r2["mittel"] >= 2.0 and r2["n1"] >= MEHRHEIT_F1_F3_F4,
            "F3": sum(x["ok"] for x in r3) >= MEHRHEIT_F1_F3_F4, "F4": sum(x["ok"] for x in r4) >= MEHRHEIT_F1_F3_F4,
            "F5a": sum(x["ok"] for x in r5a) >= MEHRHEIT_F5, "F5b": sum(x["ok"] for x in r5b) >= MEHRHEIT_F5,
            "F6": not (r6["verklemmt"] or r6["fehler"] or r6["ueber"] or r6["funde"]) and r6["laeufe"] == 6600}


# ------------------------------------------------------------------ Hilfsgrößen der Experimente

def umschlag_ueber_phi(d, e, bauart_fall="L") -> dict:
    """Mittel des Umschlags über φ0 (0 = Kern) für eine Einstellung: {φ0: U}. `bauart_fall`: „L“ mit Kosten, „K“ kostenlos."""
    aus = {0.0: m(zz(d, "laden", e, "kern"))}
    for phi in C.PHI_LADEN:
        aus[phi] = m(zz(d, "laden", e, "%s%02d" % (bauart_fall, round(100 * phi))))
    return aus


def verlust_ueber_phi(d, e, bauart_fall="L") -> dict:
    return {phi: verlust(d, "laden", e, "%s%02d" % (bauart_fall, round(100 * phi))) for phi in C.PHI_LADEN}


def umstapelungen(d, phi: float) -> dict:
    """Mit Kosten, Mittel über die sechs Einstellungen und die Zufalls-Seeds: Umstapelungen je Ladeauftrag, Zeit je Umstapelung (s), exakt aus dem Anfangs- und aus dem Endzustand erwartet."""
    n = "L%02d" % round(100 * phi)
    return {"je_auftrag": ev.mittel([m(zz(d, "laden", e, n, "umst_je_auftrag")) for e in EINST]),
            "s_je_umst": ev.mittel([m(zz(d, "laden", e, n, "umst_s_je_umstapelung")) for e in EINST]),
            "exakt": ev.mittel([m(zz(d, "laden", e, n, "erw_umst_anfang")) for e in EINST]),
            "exakt_ende": ev.mittel([m(zz(d, "laden", e, n, "erw_umst_ende")) for e in EINST]),
            "anteil_kranzeit": ev.mittel([m(zz(d, "laden", e, n, "umst_anteil_kranzeit")) for e in EINST]),
            "ausl": ev.mittel([m(zz(d, "laden", e, n, "ausl_kran")) for e in EINST])}


def abweichung_exakt(d, phi: float) -> float:
    """Gemessene Umstapelungen je Auftrag gegen den exakten Wert aus dem Anfangszustand, in Prozent (negativ: gemessen weniger)."""
    u = umstapelungen(d, phi)
    return 100 * (u["je_auftrag"] / u["exakt"] - 1)


PHI_AUSLASTUNG = (0.3, 0.5, 0.7)                       # die Füllgrade, für die der Überschlag der Auslastung vorliegt


def auslastung(d) -> dict:
    """Kranauslastung (Laden mit Kosten, φ0 0,3 / 0,5 / 0,7) in Prozent: Mittel der sechs Einstellungen, kleinster und größter Wert je Einstellung und Füllgrad, und der mit dem gemessenen
    Verhältnis der Umschläge (1 − Verlust) skalierte Überschlag (Rechnung, nicht gemessen)."""
    mit = [100 * umstapelungen(d, phi)["ausl"] for phi in PHI_AUSLASTUNG]
    je = [100 * m(zz(d, "laden", e, "L%02d" % round(100 * phi), "ausl_kran")) for e in EINST for phi in PHI_AUSLASTUNG]
    skaliert = [C.UEBERSCHLAG_AUSLASTUNG[phi] * (1 - ev.mittel([verlust(d, "laden", e, "L%02d" % round(100 * phi)) for e in EINST]) / 100) for phi in PHI_AUSLASTUNG]
    return {"mittel": mit, "je_min": min(je), "je_max": max(je), "skaliert": skaliert}


def satz_leert(d) -> str:
    """Die Deutung der Abweichung der Umstapelungen: Das Lager leert sich beim Laden. Mit den exakten Werten aus dem Endzustand (in `precomputed.json`); der Messwert liegt zwischen beiden exakten Werten."""
    um = {phi: umstapelungen(d, phi) for phi in C.PHI_LADEN}
    zwischen = all(x["exakt_ende"] < x["je_auftrag"] < x["exakt"] for x in um.values())
    return ("Naheliegende Deutung (nicht isoliert): Das Lager leert sich beim Laden; der exakte Wert aus dem Endzustand ist kleiner (%s bei φ0 %s / %s / %s / %s)%s."
            % (" / ".join(K(um[phi]["exakt_ende"], 3) for phi in C.PHI_LADEN), *(p(phi) for phi in C.PHI_LADEN), ", und der Messwert liegt jeweils dazwischen" if zwischen else ""))


NEBEN_KENNZ = "nicht in precomputed.json und nicht im Test"
NEBENMESSUNG = "Nebenmessung, " + NEBEN_KENNZ


def containerzahl(n_lage: int, phi0: float = 0.5) -> int:
    """Zahl der Container im Anfangsbestand (alle sechs Blöcke): φ0 gilt für die Plätze bei `n_lage` Lagen."""
    return round(phi0 * C.N_BLOECKE * C.N_STAPEL * n_lage)


def satz_e3() -> str:
    """E3 ändert zugleich die Zahl der Container (Rechnung); dazu die Nebenmessung mit gleicher Containerzahl."""
    e = C.NEBEN_E3
    return ("Bei φ0 %s liegen %s statt %s Container im Lager (φ0 bezieht sich auf die dann %s Plätze). In einer Nebenmessung (%s; Rahmen, 6 Fahrzeuge je Brücke, φ0 %s, Zufalls-Seeds 8000 bis 8049) betrug der Verlust %s %% im Standard, "
            "%s %% bei E3 und %s %% bei E3 mit %s Containern (φ0 2/3 bei 3 Lagen): Rund zwei Drittel des E3-Effekts (%d %%) hängen demnach an der kleineren Containerzahl, nicht an der Lagengrenze (Deutung aus dieser Nebenmessung)."
            % (p(0.5), ev.tausend(containerzahl(3)), ev.tausend(containerzahl(C.N_LAGE)), ev.tausend(C.N_BLOECKE * C.N_STAPEL * 3), NEBEN_KENNZ, p(0.5), K(e["standard"]), K(e["e3"]), K(e["gleich"]),
               ev.tausend(containerzahl(C.N_LAGE)), e["anteil"]))


def satz_grenze_loeschen(r4: list) -> str:
    """Der Kern des Löschens in Prozent der Brückengrenze, je Einstellung, und was daraus für F4 folgt (leer, wenn die Anteile fehlen). `r4`: Ergebnis von `f4`."""
    if not all("an_grenze" in x for x in r4):
        return ""
    nach_grenze = sorted(r4, key=lambda x: -x["an_grenze"])
    text = (" Der Kern des Löschens liegt in %s Einstellungen bei mindestens 95 %% der Brückengrenze %s (%s): Dort lässt die Grenze dem Lager wenig Spielraum (Deutung, nicht isoliert)."
            % (n_von(sum(x["an_grenze"] >= 95 for x in r4), len(r4)), K(r4[0]["g"]), "; ".join("%s: %s %%" % (_e_lang(x["e"]), K(x["an_grenze"], 2)) for x in nach_grenze)))
    if [x["e"] for x in sorted(r4, key=lambda x: x["abw"][-1])] == [x["e"] for x in nach_grenze]:
        text += (" Bei φ0 %s ist die Abweichung umso größer, je weiter der Kern von der Grenze entfernt liegt (die Rangfolge der sechs Einstellungen nach dem Abstand zur Grenze und nach der Abweichung ist gleich)." % p(C.PHI_LOESCHEN[-1]))
    wachsen = [x for x in r4 if all(a < b for a, b in zip(x["abw"], x["abw"][1:], strict=False))]
    if len(wachsen) == len(r4):
        fern = nach_grenze[-1]
        text += " Die Abweichung wächst in %s Einstellungen mit φ0 (%s: %s %% bei φ0 %s)." % (n_von(len(r4), len(r4)), _e_lang(fern["e"]), " / ".join(ev.vorzeichen(a) for a in fern["abw"]), " / ".join(p(phi) for phi in C.PHI_LOESCHEN))
        klein = [x for x in r4 if max(abs(a) for a in x["abw"]) < 0.2]
        if {x["e"] for x in klein} == {("RAHMEN", 6), ("STRADDLE", 6)}:
            text += (" Deutlich ist das nur in %s Einstellungen: Bei Rahmen und Straddle mit 6 Fahrzeugen je Brücke bleibt sie unter 0,2 %% und liegt im Rauschen (Standardfehler 0,15 bis 0,18 %%)."
                     % n_von(len(r4) - len(klein), len(r4)))
    return text


def satz_grenze_folge(r5b: list) -> str:
    """Die Einstellungen, in denen „flach“ höchstens 1 Pp kostet, nach dem Anteil des Kerns des Löschens an der Brückengrenze (leer, wenn die Anteile fehlen oder nicht trennen). `r5b`: Ergebnis von `f5b`."""
    if not all("an_grenze" in x for x in r5b):
        return ""
    ja, nein = [x["an_grenze"] for x in r5b if x["ok"]], [x["an_grenze"] for x in r5b if not x["ok"]]
    if not ja or not nein or min(ja) <= max(nein):
        return ""
    return (" Die Einstellungen, in denen „flach“ höchstens 1 Pp kostet, sind die, in denen der Kern des Löschens bei mindestens %s %% der Brückengrenze liegt (in den übrigen bei höchstens %s %%); dort lässt die Grenze dem Lager wenig Spielraum (Deutung, nicht isoliert)."
            % (K(min(ja), 2), K(max(nein), 2)))


def empfindlichkeit(d, emp: str, phi: float) -> dict:
    """E1 bis E3 (Rahmen, 6 Fahrzeuge, Laden): Umschlag, Verlust gegen den Kern, Unterschied zum Standard (gepaart; Container je Brückenstunde und %) und Umstapelungen je Auftrag."""
    e = (C.EMP_BAUART, C.EMP_FLOTTE)
    prozent = "%02d" % round(100 * phi)
    standard, geaendert = zz(d, "laden", e, "L" + prozent), zz(d, "laden", e, "%s_%s" % (emp, prozent))
    diff = paar(geaendert, standard, lambda x, y: x - y)
    return {"u": m(geaendert), "verlust": verlust(d, "laden", e, "%s_%s" % (emp, prozent)), "diff": ev.mittel(diff), "se": ev.standardfehler(diff),
            "prozent": 100 * ev.mittel(diff) / m(standard), "umst": m(zz(d, "laden", e, "%s_%s" % (emp, prozent), "umst_je_auftrag"))}


# ------------------------------------------------------------------ Urteile der Seite: reine Funktionen auf den Ergebnissen oben, jede gibt (Art, Text) zurück

def verdict_voll(r1: list, r2: dict):
    """Experiment 1. `r1`: Ergebnis von `f1`, `r2`: von `f2`."""
    n = sum(x["deutlich"] for x in r1)
    v = r2["verlust"]
    text = ("Beim Laden mit Kosten für das Umstapeln liegt der Umschlag bei φ0 %s in %s Einstellungen deutlich unter dem des Kerns (mindestens %d %% und %d Standardfehler): Der Verlust beträgt %s %%. "
            "Er wächst mit dem Füllgrad: im Mittel der sechs Einstellungen %s %% bei φ0 %s, %s %% bei %s, %s %% bei %s und %s %% bei %s (0,9 minus 0,3: im Mittel %s Pp, in %s mindestens 1 Pp)."
            % (p(0.5), n_von(n), C.DEUTLICH_PROZENT, C.DEUTLICH_SE, bis([x["verlust"] for x in r1]),
               K(v[0.3]), p(0.3), K(v[0.5]), p(0.5), K(v[0.7]), p(0.7), K(v[0.9]), p(0.9), K(r2["mittel"]), n_von(r2["n1"])))
    ok = n >= MEHRHEIT_F1_F3_F4 and r2["mittel"] >= 2.0 and r2["n1"] >= MEHRHEIT_F1_F3_F4
    return ("success" if ok else "info"), text


def verdict_woran(r3: list, um: dict):
    """Experiment 2. `r3`: Ergebnis von `f3`; `um`: {φ0: `umstapelungen`} für φ0 0,3 und 0,9."""
    n = sum(x["ok"] for x in r3)
    text = ("Bei kostenlosem Umstapeln (die Umstapelungen werden gezählt, kosten aber keine Kranzeit) bleiben bei φ0 %s nur %s %% Verlust statt %s %%: %s %% des Verlusts verschwinden, wenn das Umstapeln nichts kostet (%s Einstellungen); der Rest hängt an allem anderen, was das Lager vom Kern unterscheidet (zum Beispiel der Fahrweg zum gezogenen Stapel und die Greifhöhe nach der tatsächlichen Lage statt einer gezogenen Lage 1 bis 4; "
            "einzeln nicht getrennt gemessen). "
            "Je Ladeauftrag sind es im Mittel %s (φ0 %s) bis %s (φ0 %s) Umstapelungen, je Umstapelung braucht der Kran %s bis %s s."
            % (p(0.5), bis([x["verlust_kostenlos"] for x in r3]), bis([x["verlust"] for x in r3]), bis([100 * x["anteil"] for x in r3], 0), n_von(n),
               K(um[0.3]["je_auftrag"], 2), p(0.3), K(um[0.9]["je_auftrag"], 2), p(0.9), K(min(um[0.3]["s_je_umst"], um[0.9]["s_je_umst"])), K(max(um[0.3]["s_je_umst"], um[0.9]["s_je_umst"]))))
    return ("success" if n >= MEHRHEIT_F1_F3_F4 else "info"), text


def verdict_loeschen(r4: list):
    """Experiment 3. `r4`: Ergebnis von `f4`."""
    n = sum(x["ok"] for x in r4)
    alle = [a for x in r4 for a in x["abw"]]
    ausnahmen = [(x["e"], a, phi) for x in r4 if not x["ok"] for a, phi in zip(x["abw"], C.PHI_LOESCHEN, strict=True) if abs(a) >= 2.0]
    text = ("Bei zufälliger Einlagerung weicht der Löschumschlag in %s Einstellungen bei jedem φ0 um weniger als 2 %% vom Kern ab (insgesamt %s %%)."
            % (n_von(n), bis(alle, 1, mit_vorzeichen=True)))
    if ausnahmen:
        text += " Ausnahme: %s." % "; ".join("%s mit %d Fahrzeugen je Brücke bei φ0 %s: %s %%" % (C.BAUART_KURZ[e[0]], e[1], p(phi), ev.vorzeichen(a)) for e, a, phi in ausnahmen)
    text += " „Wenig“ heißt hier: unter 2 % (Mittel gegen Mittel); das sagt nicht, dass die Abweichung null ist."
    text += satz_grenze_loeschen(r4)
    return ("success" if n >= MEHRHEIT_F1_F3_F4 else "info"), text


def verdict_folge(r5a: list, r5b: list):
    """Experiment 4. `r5a`: Ergebnis von `f5a`, `r5b`: von `f5b`."""
    na, nb = sum(x["ok"] for x in r5a), sum(x["ok"] for x in r5b)
    voll = (" (Füllgrad vor dem ersten Schiff; beim Laden des zweiten Schiffs ist das Lager zu %s %% gefüllt)" % K(100 * r5a[0]["voll50"], 0)) if "voll50" in r5a[0] else " (Füllgrad vor dem ersten Schiff)"
    voll30 = " (dann zu %s %% gefüllt)" % K(100 * r5a[0]["voll30"], 0) if "voll30" in r5a[0] else ""
    text = ("Wer beim Löschen flach statt zufällig einlagert, lädt das Folgeschiff bei φ0 %s%s um %s Pp schneller (%s Einstellungen mit mindestens 1 Pp; bei φ0 %s%s %s Pp). "
            "Das erste Schiff bezahlt dafür bei φ0 %s %s Pp Umschlag: Nur in %s Einstellungen sind es höchstens 1 Pp, die Erwartung „flach ist fast umsonst“ ist nicht bestätigt.%s "
            "Ein Saldo beider Schiffe ist nicht ausgewertet (die beiden Schiffe sind getrennte Läufe)."
            % (p(0.5), voll, bis([x["pp50"] for x in r5a]), n_von(na), p(0.3), voll30, bis([x["pp30"] for x in r5a]), p(0.5), bis([x["pp50"] for x in r5b]), n_von(nb), satz_grenze_folge(r5b)))
    return ("info" if nb < MEHRHEIT_F5 else "success" if na >= MEHRHEIT_F5 else "info"), text


def verdict_annahmen(emp: dict, abw: dict):
    """Experiment 5. `emp`: {(Änderung, φ0): `empfindlichkeit`}; `abw`: {φ0: Abweichung der gemessenen Umstapelungen vom exakten Wert in %}."""
    e1 = [emp[("E1", phi)] for phi in C.EMP_PHI]
    e23 = [emp[(e, phi)] for e in ("E2", "E3") for phi in C.EMP_PHI]
    text = ("Das Umstapelziel (E1: zuerst nur dieselbe Bay) ändert den Umschlag um höchstens %s %% (%s Container je Brückenstunde). Das Standardziel liegt aber schon bei φ0 %s in rund %d %% und bei φ0 %s in rund %d %% der Umstapelungen "
            "in derselben Bay (%s: Standardläufe, Rahmen, 6 Fahrzeuge je Brücke, Zufalls-Seeds 8000 bis 8004), E1 ändert das Ziel also selten und ist ein schwacher Test auf die Empfindlichkeit gegenüber dem Umstapelziel. "
            "Ein flach aufgebauter Anfangsbestand (E2) und höchstens 3 Lagen (E3) heben den Umschlag bei φ0 0,5 und 0,7 um %s bis %s %% "
            "(%s bis %s Container je Brückenstunde; Rahmen, 6 Fahrzeuge je Brücke): Die Größe des Verlusts hängt an der Annahme „zufällig aufgebaut, bis zu 4 Lagen“. "
            "E3 ändert dabei zugleich die Zahl der Container: %s "
            "Die Umstapelungen je Auftrag liegen im Mittel %s bis %s %% unter dem exakten Wert aus dem Anfangszustand; naheliegende Deutung (nicht isoliert): Das Lager leert sich beim Laden."
            % (K(max(abs(x["prozent"]) for x in e1), 2), bis([x["diff"] for x in e1], 2, mit_vorzeichen=True), p(0.5), C.NEBEN_E1_GLEICHE_BAY[0.5], p(0.7), C.NEBEN_E1_GLEICHE_BAY[0.7], NEBENMESSUNG,
               K(min(x["prozent"] for x in e23)), K(max(x["prozent"] for x in e23)), K(min(x["diff"] for x in e23), 2), K(max(x["diff"] for x in e23), 2), satz_e3(),
               K(min(-a for a in abw.values())), K(max(-a for a in abw.values()))))
    return "info", text


AUSSAGE = {"F1": "Umstapeln kostet Ladeumschlag", "F2": "Der Verlust wächst mit dem Füllgrad", "F3": "Der Verlust kommt vom Umstapeln", "F4": "Das Löschen spürt das Lager wenig",
           "F5a": "Flach einlagern hilft dem Folgeschiff", "F5b": "Flach einlagern ist fast umsonst", "F6": "Kein Stillstand, kein Überlauf"}


def verdict_alle(erf: dict):
    """Experiment 6. `erf`: `erfuellt`."""
    gut = [k for k in AUSSAGE if erf[k]]
    nicht = [k for k in AUSSAGE if not erf[k]]
    text = "Erfüllt (nach den Schwellen der Vormessung): %s." % ", ".join(AUSSAGE[k] for k in gut)
    if nicht:
        text += " Nicht erfüllt: %s." % ", ".join(AUSSAGE[k] for k in nicht)
    return ("success" if not nicht else "warning"), text


# ------------------------------------------------------------------ was die Messung nicht getragen hat (steht auf der Seite und in der README, Wort für Wort)

def verfehlt(d) -> list:
    """Die Erwartungen, die vor der Messung festgelegt waren (oder im Überschlag standen) und die Messung nicht oder nur zum Teil bestanden haben (F4: 5 von 6 genügten, die Aussage gilt als erfüllt): (Kürzel, Erwartung, Befund)."""
    r4, r5b, r6 = f4(d), f5b(d), f6(d)
    n4 = sum(x["ok"] for x in r4)
    ausnahmen = [(x["e"], a, phi) for x in r4 if not x["ok"] for a, phi in zip(x["abw"], C.PHI_LOESCHEN, strict=True) if abs(a) >= 2.0]
    n5b = sum(x["ok"] for x in r5b)
    abw03, abw05 = abweichung_exakt(d, 0.3), abweichung_exakt(d, 0.5)
    ausl = auslastung(d)
    return [
        ("F4", "Das Löschen spürt das Lager wenig: Bei zufälliger Einlagerung weicht der Umschlag bei jedem φ0 (0,3, 0,5, 0,7) um weniger als 2 % vom Kern ab, in mindestens 5 von 6 Einstellungen (durfte ausbleiben).",
         "In %s Einstellungen erfüllt, das genügte nach der Schwelle (F4 gilt als erfüllt); ausgenommen %s." % (n_von(n4), "; ".join("%s mit %d Fahrzeugen je Brücke bei φ0 %s mit %s %%" % (C.BAUART_KURZ[e[0]], e[1], p(phi), ev.vorzeichen(a, 2)) for e, a, phi in ausnahmen))),
        ("F5(b)", "Flach einlagern ist fast umsonst: Beim Löschen kostet „flach“ gegen „zufällig“ bei φ0 0,5 höchstens 1 Pp Umschlag, in mindestens 4 von 6 Einstellungen (durfte ausbleiben).",
         "Nur in %s Einstellungen erfüllt; die Kosten liegen bei %s Pp (Rahmen und Straddle mit 6 Fahrzeugen: %s Pp, die übrigen vier Einstellungen: %s Pp).%s"
         % (n_von(n5b), bis([x["pp50"] for x in r5b]), bis([x["pp50"] for x in r5b if x["e"][1] == 6 and x["e"][0] != "ATT"]), bis([x["pp50"] for x in r5b if not (x["e"][1] == 6 and x["e"][0] != "ATT")]),
            satz_grenze_folge(r5b))),
        ("Band", "Plausibilitätsband: Die gemessenen Umstapelungen je Ladeauftrag liegen höchstens 15 % neben dem exakten Wert aus dem Anfangszustand.",
         "Im Mittel der sechs Einstellungen liegen sie bei φ0 0,3 %s %% darunter, bei φ0 0,5 %s %%: Das Band ist bei φ0 0,3 nicht eingehalten. %s" % (K(-abw03), K(-abw05), satz_leert(d)))
        if abw03 < -15 else ("Band", "Plausibilitätsband: Die gemessenen Umstapelungen je Ladeauftrag liegen höchstens 15 % neben dem exakten Wert aus dem Anfangszustand.", "Eingehalten."),
        ("Auslastung", "Auslastung des Krans: Die Überschlagsrechnung vor der Messung nahm %d bis %d %% an (φ0 0,3 bis 0,7)." % (C.UEBERSCHLAG_AUSLASTUNG[0.3], C.UEBERSCHLAG_AUSLASTUNG[0.7]),
         "Gemessen sind %s bis %s %% (Mittel der sechs Einstellungen; je Einstellung und Füllgrad %s bis %s %%): Der Kran ist nicht ausgelastet, und der Umschlag fällt trotzdem. Der Überschlag nahm einen unveränderten Umschlag an. "
         "Skaliert man ihn mit dem gemessenen Verhältnis der Umschläge (Umschlag mit Lager durch Umschlag des Kerns), ergeben sich %s %%: Rechnerisch folgt der größere Teil der Lücke daraus, dass die Läufe länger dauern; "
         "die Ursache der Lücke ist damit nicht geprüft."
         % (K(min(ausl["mittel"]), 0), K(max(ausl["mittel"]), 0), K(ausl["je_min"], 0), K(ausl["je_max"], 0), bis(ausl["skaliert"], 0))),
        ("Schranke", "Kein Lauf dauert 100 Stunden oder länger (Annahme zum Erkennen eines Stillstands).", "Der längste Lauf dauert %s h." % K(r6["laengster"])),
    ]


# ------------------------------------------------------------------ der eine Lauf und das Paar A gegen B

def _umst_satz(w) -> str:
    """Satz über die Umstapelungen eines Laufs (leer, wenn das Lager keine Ladeaufträge hat)."""
    if w is None or w.get("umst_je_auftrag") is None:
        return ""
    return " Der Kran stapelt im Mittel %s Container je Ladeauftrag um." % K(w["umst_je_auftrag"], 2)


def verdict_einzel(name_a: str, a, name_b: str | None, b, verlust_a: float | None = None):
    """Satz zu dem einen Lauf der Seite; `a`, `b`: Lauf mit `verklemmt`, `stand_ms`, `werte` (ganz, umst_je_auftrag); `verlust_a`: Verlust von A gegen den Kern desselben Zufalls-Seeds (in %), falls A ein Lager hat."""
    for lauf, name in ((a, name_a), (b, name_b)):
        if lauf is not None and lauf.verklemmt:
            return "error", "„%s“ ist in diesem Lauf verklemmt: Nach %s h geschieht nichts mehr, obwohl noch Aufträge offen sind." % (name, K(lauf.stand_ms / 3_600_000))
    if b is None:
        zusatz = "" if verlust_a is None else " Das sind %s %% weniger als im Kern mit demselben Zufalls-Seed." % K(verlust_a) if verlust_a > 0 else ""
        return "info", "In diesem einen Lauf schafft „%s“ %s Container je Brückenstunde.%s%s Ein Lauf ist kein Mittel." % (name_a, K(a.werte["ganz"]), zusatz, _umst_satz(a.werte))
    diff = a.werte["ganz"] - b.werte["ganz"]
    if abs(diff) < 0.05:
        kern = "liegen „%s“ und „%s“ im Umschlag gleichauf" % (name_a, name_b)
    else:
        vorn, hinten = (name_a, name_b) if diff > 0 else (name_b, name_a)
        kern = "schafft „%s“ %s Container je Brückenstunde mehr als „%s“" % (vorn, K(abs(diff)), hinten)
    return "info", "In diesem einen Lauf %s (derselbe Zufalls-Seed: dieselben Dauern der Brücke; der gewählte Container kann abweichen).%s Ein Lauf ist kein Mittel." % (kern, _umst_satz(a.werte))


def verdict_paar(name_a: str, name_b: str, ua: list, ub: list):
    """Mittel über die vorgerechneten Zufalls-Seeds: Umschlag `ua`, `ub` (gepaart)."""
    n = len(ua)
    kopf = "Im Mittel über %d Zufalls-Seeds: " % n
    v = ev.differenz(ua, ub)
    if v.mittel == 0 and v.se == 0:
        return "info", kopf + "„%s“ und „%s“ ergeben in allen Läufen denselben Umschlag." % (name_a, name_b)
    zahl = "%s %% gegenüber „%s“ (Standardfehler %s Prozentpunkte)" % (ev.vorzeichen(v.prozent), name_b, K(100 * v.se / ev.mittel(ub)))
    deutlich = abs(v.prozent) >= C.DEUTLICH_PROZENT and abs(v.mittel) >= C.DEUTLICH_SE * v.se
    if not deutlich and abs(v.mittel) >= KLAR_SE * v.se:
        groesse = "%s %% = %d Standardfehler" % (ev.vorzeichen(v.prozent), int(abs(v.mittel) / v.se)) if v.se > 0 else "%s %%, in allen Läufen gleich groß" % ev.vorzeichen(v.prozent)
        return "info", kopf + "„%s“ liegt bei %s. Der Unterschied ist klein (%s), liegt aber unter der Schwelle „deutlich“ (%d %% und %d Standardfehler, die Prozent bezogen auf den Umschlag von „%s“)." % (
            name_a, zahl, groesse, C.DEUTLICH_PROZENT, C.DEUTLICH_SE, name_b)
    if not deutlich:
        return "info", kopf + "zwischen „%s“ und „%s“ ist im Umschlag kein deutlicher Unterschied zu erkennen (mindestens %d %% und %d Standardfehler wären nötig, die Prozent bezogen auf den Umschlag von „%s“): „%s“ liegt bei %s." % (
            name_a, name_b, C.DEUTLICH_PROZENT, C.DEUTLICH_SE, name_b, name_a, zahl)
    vorn, hinten = (name_a, name_b) if v.mittel > 0 else (name_b, name_a)
    return ("success" if v.mittel > 0 else "warning"), kopf + "„%s“ liegt im Umschlag deutlich vor „%s“; „%s“ liegt bei %s." % (vorn, hinten, name_a, zahl)


# ------------------------------------------------------------------ Hilfen für Seite und Tabellen

def anteil_umstapeln(d, e, phi: float) -> float:
    """Anteil des Verlusts, der am Umstapeln hängt: [U(kostenlos) − U(Kosten)] / [U(Kern) − U(Kosten)], Mittel gegen Mittel (wie in `f3`, dort bei φ0 0,5)."""
    prozent = "%02d" % round(100 * phi)
    uk, ul, uc = (m(zz(d, "laden", e, n)) for n in ("kern", "L" + prozent, "K" + prozent))
    return (uc - ul) / (uk - ul)


def emp_alle(d) -> dict:
    """{(Änderung, φ0): `empfindlichkeit`} für E1 bis E3 und beide φ0."""
    return {(emp, phi): empfindlichkeit(d, emp, phi) for emp in C.EMPFINDLICHKEIT for phi in C.EMP_PHI}


def abweichungen(d) -> dict:
    """{φ0: Abweichung der gemessenen Umstapelungen je Auftrag vom exakten Wert aus dem Anfangszustand in %} für φ0 0,3 bis 0,9 (Mittel der sechs Einstellungen)."""
    return {phi: abweichung_exakt(d, phi) for phi in C.PHI_LADEN}


def satz_ohne_fenster() -> str:
    """Nebenmessung: der Kern beim Laden ohne Auftragsfenster (Zählung aus den Konstanten; sie steht nicht im Test)."""
    z = C.NEBEN_OHNE_FENSTER
    n, voll = z["laeufe"], [e for e, k in z["verklemmt"].items() if k == z["laeufe"]]
    teil = [(e, k) for e, k in z["verklemmt"].items() if 0 < k < n]
    keine = [e for e, k in z["verklemmt"].items() if k == 0]
    return ("Ohne Fenster verklemmte der Kern in einer Nebenmessung (%s; Laden, Zufalls-Seeds 8000 bis 8009, je Einstellung %d Läufe) in %s Einstellungen in jedem Lauf, %s und %s; mit Fenster verklemmte keiner der %d Läufe. "
            "Was ohne Fenster mit Lager gilt, ist nicht gemessen."
            % (NEBEN_KENNZ, n, n_von(len(voll)), "; ".join("bei %s in %d von %d" % (_e_lang(e), k, n) for e, k in teil), "; ".join("bei %s in keinem" % _e_lang(e) for e in keine), n * len(EINST)))


def grenzen(d) -> list:
    """Die Zeilen der Tabelle „Wo die Annahmen enden“: (Was das Modell annimmt oder weglässt, Was daraus folgt). Diese Zeilen stehen Wort für Wort auf der Seite und in der README."""
    abw = [-x for x in abweichungen(d).values()]
    emp = emp_alle(d)
    e1 = max(abs(emp[("E1", phi)]["prozent"]) for phi in C.EMP_PHI)
    e23 = [emp[(e, 0.5)]["diff"] for e in ("E2", "E3")]
    ausl = auslastung(d)
    r6 = f6(d)
    return [
        ("**Der Anfangsbestand ist gezogen** (zufällig oder flach aufgebaut), kein beobachteter Terminalbestand: Füllgrad und Verteilung der Lagen sind Annahmen",
         "Die Zahlen gelten für diese gezogenen Bestände. Die Umstapelungen je Auftrag liegen im Mittel der sechs Einstellungen %s bis %s %% unter dem exakten Wert aus dem Anfangszustand (φ0 %s bis %s). %s"
         % (K(min(abw)), K(max(abw)), p(0.3), p(0.9), satz_leert(d))),
        ("**Kein Wissen um den Abholzeitpunkt:** Der Container eines Ladeauftrags wird zufällig gezogen; es gibt keinen Stauplan, kein Vorab und keine Freiheit in der Ladefolge",
         "Ob Vorab oder Freiheit in der Ladefolge den Verlust auffangen, ist nicht gemessen."),
        ("**Das Umstapelziel** (der nächste freie Stapel im Block) ist eine einfache Regel",
         "Nur „dieselbe Bay“ (E1) ist gemessen und ändert den Umschlag um höchstens %s %%; das Standardziel liegt aber schon bei φ0 %s in rund %d %% der Umstapelungen in derselben Bay (%s), E1 ist also ein schwacher Test auf das Umstapelziel. "
         "Ein flach aufgebauter Anfangsbestand (E2) und höchstens 3 Lagen (E3) holen bei φ0 %s %s bis %s Container je Brückenstunde zurück (Rahmen, %d Fahrzeuge je Brücke); "
         "E3 ändert dabei zugleich die Zahl der Container (%s statt %s bei φ0 %s)."
         % (K(e1, 2), p(0.5), C.NEBEN_E1_GLEICHE_BAY[0.5], NEBENMESSUNG, p(0.5), K(min(e23)), K(max(e23)), C.EMP_FLOTTE, ev.tausend(containerzahl(3)), ev.tausend(containerzahl(C.N_LAGE)), p(0.5))),
        ("**Die Auslastung des Krans** liegt weit unter dem Überschlag",
         "Gemessen sind %s bis %s %% (Mittel der sechs Einstellungen; je Einstellung und Füllgrad %s bis %s %%), der Überschlag nahm %d bis %d %% an (aus der Vormessung übernommen, hier nicht nachgerechnet). "
         "Das ist nicht validiert; die Ursache der Lücke ist nicht geprüft."
         % (K(min(ausl["mittel"]), 0), K(max(ausl["mittel"]), 0), K(ausl["je_min"], 0), K(ausl["je_max"], 0), C.UEBERSCHLAG_AUSLASTUNG[0.3], C.UEBERSCHLAG_AUSLASTUNG[0.7])),
        ("**F5(b) wurde verfehlt; bei F4 lag eine von sechs Einstellungen über der Schwelle** (die Aussage F4 gilt mit 5 von 6 als erfüllt); die Aussagen gelten für diese Anlage mit dem Auftragsfenster W = %d" % C.FENSTER,
         "Sie stehen unten mit ihren Zahlen. %s" % satz_ohne_fenster()),
        ("**Lager über mehrere Tage** ist nicht Teil dieses Stücks: Das Folgeschiff ist das zweite Schiff, dessen Lager der Zustand nach dem ersten ist",
         "Zwischen den Schiffen vergeht keine Zeit, es gibt keine Lkw an der Landseite und keine Umlagerung dazwischen."),
        ("**Keine Verklemmung gefunden, bewiesen ist nichts**",
         "In den vorgerechneten %s Zellenläufen kam keine vor; eine gezielte Suche vor dem Bau (%s Läufe mit Auftragsfenster, andere Zufalls-Seeds; liegt nicht in dieser Demo) fand auch keine." % (ev.tausend(r6["laeufe"]), ev.tausend(SUCHE_LAEUFE))),
    ]
