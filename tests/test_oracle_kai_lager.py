"""Orakel: Umstapeldauer, Umstapelziel, Zahl der Umstapelungen, Stapelhöhen, Einlagerregel und Umschlag „ganz“ auf einem zweiten Rechenweg.

Alles hier ist aus KERN.md (Zeit und Geometrie) und LAGER.md neu hingeschrieben: eigene Fahr- und Greifformeln, ein eigener Zähler für die Höhe jedes der 400 Stapel je Block
(Anfangsbestand aus dem Kopf des Protokolls, danach nur Sätze des Ablaufprotokolls), die Wahl des Umstapelziels und der Einlagerregel als eigene Entscheidung, Kennzahlen aus den
Sätzen statt aus der Auswertung der Demo. Aus der Demo wird nur gelesen, was geprüft werden soll. Ohne Lager wird der Lauf gegen den Kern (`ts_sim`) gehalten, Satz für Satz.
Dazu Gegenproben: Wird der Baustein absichtlich falsch gemacht (Gleichstand beim Ziel, eine Millisekunde zu viel Fahrzeit, „flach“ auf den höchsten statt den niedrigsten Stapel),
muss dieser Orakeltest anschlagen.
"""

import math
import types

import pytest

import lag_constants as C
import lag_evaluation as ev
import tk_anlage as an
import ts_lager as vl
import ts_sim

N_STAPEL = 400
N_REIHE = 10


# ------------------------------------------------------------------ eigene Formeln (KERN.md, Abschnitt 2)

def _runde(sekunden):
    return int(math.floor(sekunden * 1000.0 + 0.5))


def _zeit(d, v, a):
    """Sekunden für d Meter bei Höchsttempo v und Beschleunigung a, aus Halbzeit und Dreieck hingeschrieben."""
    if d <= 0:
        return 0.0
    if d >= v * v / a:
        return d / v + v / a
    return 2.0 * math.sqrt(d / a)


def kranfahrt(von, nach):
    """Beide Achsen gleichzeitig: Längs (Bay, 6,5 m) mit 4 m/s und 0,4 m/s², quer (Reihe, 2,8 m) mit 1 m/s und 0,3 m/s²; die langsamere Achse bestimmt die Zeit."""
    return _runde(max(_zeit(abs(von[0] - nach[0]) * 6.5, 4.0, 0.4), _zeit(abs(von[1] - nach[1]) * 2.8, 1.0, 0.3)))


def greifen(hoehe):
    """Aufnehmen oder Absetzen in der Höhe: leer hinunter (1,2 m/s, 0,5 m/s²), 2 s Greifen, beladen hinauf (0,6 m/s, 0,35 m/s²); Hubweg von 13 m herab."""
    d = 13.0 - hoehe
    return _runde(_zeit(d, 1.2, 0.5) + 2.0 + _zeit(d, 0.6, 0.35))


def stapel(lage):
    return (lage - 1) * 2.6


def xy(i):
    """Stapelindex → (Bay ab 1, Reihe ab 0)."""
    return i // N_REIHE + 1, i % N_REIHE


def umstapeldauer(q, hq, z, hz):
    """LAGER.md: Greifen am obersten Container von q (Lage hq), Fahrt nach z, Absetzen auf Lage hz + 1, Fahrt zurück."""
    return greifen(stapel(hq)) + kranfahrt(xy(q), xy(z)) + greifen(stapel(hz + 1)) + kranfahrt(xy(z), xy(q))


def test_formeln_von_hand():
    """Längs 65 m (≥ 40 m: Höchsttempo wird erreicht): 65/4 + 4/0,4 = 26,25 s, quer 8,4 m: 8,4/1 + 1/0,3 = 11,73 s; die längere gilt."""
    assert kranfahrt((0, 0), (10, 3)) == 26_250
    assert kranfahrt((5, 2), (5, 2)) == 0
    assert kranfahrt((0, 0), (1, 0)) == _runde(2.0 * math.sqrt(6.5 / 0.4))            # kurzer Weg: nur Dreieck, 8,06 s
    assert kranfahrt((5, 3), (5, 4)) == 6_110                                           # quer 2,8 m < 3,33 m: Dreieck 2·√(2,8/0,3) = 6,11 s
    """Greifen bei Höhe 0: Hub 13 m: leer 13/1,2 + 1,2/0,5 = 13,233 s, 2 s Greifen, beladen 13/0,6 + 0,6/0,35 = 23,381 s: zusammen 38,614 s."""
    assert greifen(0.0) == 38_614
    assert greifen(stapel(2)) == 32_114 and greifen(stapel(3)) == 25_614                 # 10,4 m: 11,067 + 2 + 19,048 s; 7,8 m: 8,9 + 2 + 14,714 s
    assert stapel(3) == pytest.approx(5.2)


def test_umstapeldauer_von_hand():
    """Stapel (5, 3) mit Höhe 3 auf (5, 4) mit Höhe 1: Greifen in Lage 3 (25,614 s) + quer 6,11 s + Absetzen in Lage 2 (32,114 s) + 6,11 s = 69,948 s."""
    assert umstapeldauer(4 * N_REIHE + 3, 3, 4 * N_REIHE + 4, 1) == 69_948
    assert (4 * N_REIHE + 3) == 43 and xy(43) == (5, 3)


def test_formeln_gleich_kern():
    for a in range(0, 42, 3):
        for b in range(0, 42, 5):
            for r0, r1 in ((0, 0), (0, 9), (4, 7)):
                assert an.kran_fahrt((a, r0), (b, r1)) == kranfahrt((a, r0), (b, r1))
    for lage in range(1, 5):
        assert an.greifzeit(an.stapelhoehe(lage)) == greifen(stapel(lage))


# ------------------------------------------------------------------ der Zähler: Stapelhöhen und alle Regeln des Lagers aus dem Protokoll

def befunde(kopf, saetze) -> list:
    """Geht das Protokoll Satz für Satz durch, führt die Höhe jedes Stapels selbst und meldet jede Abweichung von LAGER.md. Leere Liste: alles stimmt."""
    L = kopf["lager"]
    n_lage, kostenlos, einlagern, ziel_regel = L["n_lage"], L["kostenlos"], L["einlagern"], L["ziel"]
    h = [list(b) for b in L["anfang"]]
    funde = []
    wahl, umst, ein = {}, {}, {}
    for s in saetze:
        art, t = s[0], s[1]
        if art == "lager_wahl":
            j, b, k, bay, reihe, lage, n = s[2:9]
            i = (bay - 1) * N_REIHE + reihe
            if not 1 <= lage <= h[j][i]:
                funde.append(("Lage außerhalb des Stapels", t, s))
            if n != h[j][i] - lage:
                funde.append(("Umstapelungen ≠ Höhe − Lage", t, s, h[j][i]))
            wahl[(b, k)] = (i, lage, n)
            umst[(b, k)] = 0
        elif art == "umst_a":
            j, b, k, b0, r0, b1, r1 = s[2:9]
            q, z = (b0 - 1) * N_REIHE + r0, (b1 - 1) * N_REIHE + r1
            i, lage, n = wahl[(b, k)]
            if q != i or h[j][q] <= lage:
                funde.append(("Umstapeln vom falschen Stapel oder ohne Container darüber", t, s))
            frei = [x for x in range(N_STAPEL) if x != q and h[j][x] < n_lage]
            kandidaten = [x for x in frei if xy(x)[0] == xy(q)[0]] if ziel_regel == "bay" else []
            kandidaten = kandidaten or frei
            soll = min(kandidaten, key=lambda x: (kranfahrt(xy(q), xy(x)), x))            # nächster freier Stapel; Gleichstand: kleinster Index (kleinste Bay, dann Reihe)
            if z != soll:
                funde.append(("Umstapelziel", t, s, soll))
            umst[(b, k)] += 1
            wahl[("lauf", j)] = (t, q, z, umstapeldauer(q, h[j][q], z, h[j][z]))
        elif art == "umst_e":
            j = s[2]
            t0, q, z, soll_dauer = wahl.pop(("lauf", j))
            if t - t0 != (0 if kostenlos else soll_dauer):
                funde.append(("Dauer der Umstapelung", t, s, t - t0, soll_dauer))
            h[j][q] -= 1
            h[j][z] += 1
        elif art == "kran_zone" and (s[3], s[4]) in wahl:
            j, b, k = s[2:5]
            i, lage, n = wahl.pop((b, k))
            if umst.pop((b, k)) != n or h[j][i] != lage:
                funde.append(("Zahl der Umstapelungen oder Stand des Stapels beim Auslagern", t, s, h[j][i], lage, n))
            h[j][i] -= 1
        elif art == "lager_platz":
            j, b, k, bay, reihe, lage = s[2:8]
            i = (bay - 1) * N_REIHE + reihe
            offen = [x for x in range(N_STAPEL) if h[j][x] < n_lage]
            if h[j][i] >= n_lage or lage != h[j][i] + 1:
                funde.append(("Lage beim Einlagern ≠ Höhe + 1 oder Stapel voll", t, s))
            if einlagern == "flach" and h[j][i] != min(h[j][x] for x in offen):
                funde.append(("flach: nicht der niedrigste Stapel", t, s))
            ein[(b, k)] = i
        elif art == "kran_e" and (s[3], s[4]) in ein:
            h[s[2]][ein.pop((s[3], s[4]))] += 1
        if art in ("umst_e", "kran_zone", "kran_e"):
            if any(min(b) < 0 or max(b) > n_lage for b in h):
                funde.append(("Höhe außerhalb 0 … n_lage", t, s))
    if wahl or umst or ein:
        funde.append(("offene Aufträge am Ende", len(wahl), len(ein)))
    return funde, h


def umschlag_aus_saetzen(saetze, n_bruecken, n_container) -> float:
    """„ganz“: n_container geteilt durch die Stunden, bis die letzte Brücke ihren letzten Container fertig hat (Sätze „fertig“)."""
    letzte = {}
    for s in saetze:
        if s[0] == "fertig":
            letzte[s[2]] = s[1]
    assert len(letzte) == n_bruecken
    return n_container / (max(letzte.values()) / 3_600_000)


def _anlage(bauart, betrieb, n_container=100):
    return an.Anlage(variante=bauart, betrieb=betrieb, n_fahrzeuge=9, n_container=n_container)


def _lauf(bauart, betrieb, lager, seed=8000, n_container=100):
    """Ein Lauf mit Protokoll, ohne die Kennzahlen der Demo (das Messfenster braucht mehr als 200 Container je Brücke)."""
    a = _anlage(bauart, betrieb, n_container)
    erg, t = vl.laufe(a, seed, lager, protokoll=True)
    return a, types.SimpleNamespace(kopf=erg.kopf, saetze=erg.saetze, verklemmt=erg.verklemmt, hoehe_ende=[list(b) for b in t.hoehe], umst_gesamt=sum(x[5] for log in t.kranlog for x in log))


LAGER_FAELLE = {
    "laden": [vl.Lager(phi0=0.5), vl.Lager(phi0=0.9), vl.Lager(phi0=0.5, kostenlos=True), vl.Lager(phi0=0.7, aufbau="flach"), vl.Lager(phi0=0.5, n_lage=3), vl.Lager(phi0=0.5, ziel="bay")],
    "loeschen": [vl.Lager(phi0=0.3), vl.Lager(phi0=0.7, einlagern="flach"), vl.Lager(phi0=0.5, aufbau="flach", einlagern="flach"), vl.Lager(phi0=0.5, n_lage=3)],
}


@pytest.mark.parametrize("bauart", C.BAUARTEN)
@pytest.mark.parametrize("betrieb", ["laden", "loeschen"])
def test_alle_regeln_des_lagers_am_protokoll(bauart, betrieb):
    """Jede Umstapelung, jede Wahl, jedes Einlagern und jede Höhe stimmt mit dem eigenen Zähler überein, und der Endzustand ist der der Demo."""
    for lager in LAGER_FAELLE[betrieb]:
        a, lauf = _lauf(bauart, betrieb, lager)
        assert not lauf.verklemmt
        funde, h = befunde(lauf.kopf, lauf.saetze)
        assert funde == [], (lager, funde[:3])
        assert h == lauf.hoehe_ende, lager                                       # Stapel für Stapel der Endzustand, den die Demo meldet
        n_auftraege = a.n_bruecken * a.n_container
        aus = sum(s[0] == "kran_zone" for s in lauf.saetze) if betrieb == "laden" else 0
        ein = sum(s[0] == "lager_platz" for s in lauf.saetze)
        assert aus + ein == n_auftraege
        anfang = sum(map(sum, lauf.kopf["lager"]["anfang"]))
        assert sum(map(sum, h)) == anfang - aus + ein                            # Höhenbilanz über alle Blöcke
        assert sum(s[0] == "umst_a" for s in lauf.saetze) == sum(s[0] == "umst_e" for s in lauf.saetze)
        if betrieb == "laden":
            assert lauf.umst_gesamt == sum(s[0] == "umst_a" for s in lauf.saetze)          # der Zähler des Bausteins gleich der Zahl der Sätze
        else:
            assert not any(s[0] == "umst_a" for s in lauf.saetze)                  # beim Löschen wird nie umgestapelt


@pytest.mark.parametrize("betrieb", ["laden", "loeschen"])
def test_umschlag_ganz_aus_den_saetzen(betrieb):
    a = _anlage("RAHMEN", betrieb, 210)                                               # das Messfenster der Demo braucht mehr als 200 Container je Brücke
    lauf = ev.einzellauf(a, vl.Lager(phi0=0.5), 8000)
    assert lauf.werte["ganz"] == pytest.approx(umschlag_aus_saetzen(lauf.saetze, a.n_bruecken, a.n_container), rel=1e-12)
    if betrieb == "laden":
        assert lauf.werte["umst_gesamt"] == sum(s[0] == "umst_a" for s in lauf.saetze)
        assert lauf.werte["umst_je_auftrag"] == pytest.approx(lauf.werte["umst_gesamt"] / (a.n_bruecken * a.n_container))


def test_anfangsbestand():
    """Zufällig oder flach: je Block round(φ0 · 400 · 4) Container; flach heißt: die Höhen unterscheiden sich um höchstens 1."""
    for phi in (0.3, 0.5, 0.7, 0.9):
        for aufbau in ("zufaellig", "flach"):
            _, lauf = _lauf("ATT", "laden", vl.Lager(phi0=phi, aufbau=aufbau), n_container=20)
            for block in lauf.kopf["lager"]["anfang"]:
                assert len(block) == N_STAPEL and sum(block) == round(phi * N_STAPEL * 4) and 0 <= min(block) and max(block) <= 4
                if aufbau == "flach":
                    assert max(block) - min(block) <= 1


def test_folgeschiff_beginnt_mit_dem_endzustand_des_ersten():
    """Der Anfangsbestand des zweiten Schiffs ist, Stapel für Stapel, der Endzustand des Löschens, den der eigene Zähler aus dem Protokoll des ersten Schiffs bildet."""
    a1 = ev.anlage("RAHMEN", 3, "loeschen")
    erg, _ = vl.laufe(a1, 8002, ev.lager("loeschen", 0.5, "flach"), protokoll=True)
    _, h = befunde(erg.kopf, erg.saetze)
    folge = ev.folgelauf("RAHMEN", 3, ev.lager("loeschen", 0.5, "flach"), 8002)
    assert folge.erstes_schiff["hoehe_ende"] == h
    assert folge.werte["phi_anfang"] == pytest.approx(sum(map(sum, h)) / C.N_PLAETZE_GESAMT)


# ------------------------------------------------------------------ ohne Lager ist der Lauf der Kern

NAMEN = ("fertig", "zuteilungen", "kranstarts", "eingelagert", "saetze", "ende", "verklemmt")


@pytest.mark.parametrize("betrieb", ["laden", "loeschen"])
@pytest.mark.parametrize("bauart", C.BAUARTEN)
def test_ohne_lager_ist_der_kern(betrieb, bauart):
    a = _anlage(bauart, betrieb, 210)
    kern = ts_sim.laufe(a, 8000, protokoll=True)
    neu, t = vl.laufe(a, 8000, None, protokoll=True)
    assert all(getattr(neu, n) == getattr(kern, n) for n in NAMEN) and t.lager is None
    lauf = ev.einzellauf(a, None, 8000)
    assert lauf.saetze == kern.saetze and lauf.stand_ms == kern.ende and lauf.verklemmt == kern.verklemmt
    assert lauf.hoehe_anfang is None and lauf.werte["ganz"] == pytest.approx(umschlag_aus_saetzen(kern.saetze, a.n_bruecken, a.n_container), rel=1e-12)


# ------------------------------------------------------------------ Gegenproben: ein absichtlich falscher Baustein muss auffallen

def _hat_funde(betrieb, lager, bauart="RAHMEN"):
    _, lauf = _lauf(bauart, betrieb, lager)
    funde, _ = befunde(lauf.kopf, lauf.saetze)
    return funde


def test_gegenprobe_kein_fund_beim_unveraenderten_baustein():
    assert _hat_funde("laden", vl.Lager(phi0=0.7)) == [] and _hat_funde("loeschen", vl.Lager(phi0=0.5, einlagern="flach")) == []


def test_gegenprobe_gleichstand_beim_ziel(monkeypatch):
    """Bei gleicher Fahrzeit nimmt der Baustein den Stapel mit dem GRÖSSTEN Index: Der Orakeltest meldet das Umstapelziel."""
    def falsch(i, nur_bay):
        von = vl.stapel_xy(i)
        k = [j for j in range(vl.N_STAPEL) if j != i and (not nur_bay or vl.stapel_xy(j)[0] == von[0])]
        k.sort(key=lambda j: (an.kran_fahrt(von, vl.stapel_xy(j)), -j))
        return tuple(k)

    monkeypatch.setattr(vl, "nachbarn", falsch)
    funde = _hat_funde("laden", vl.Lager(phi0=0.7))
    assert any(f[0] == "Umstapelziel" for f in funde)


def test_gegenprobe_eine_millisekunde_zu_viel(monkeypatch):
    """Die Fahrzeit des Krans ist im Baustein um 1 ms zu lang: Die Dauer der Umstapelung stimmt nicht mehr mit der eigenen Formel."""
    echt = vl.an
    schein = types.SimpleNamespace(**{n: getattr(echt, n) for n in dir(echt) if not n.startswith("__")})
    schein.kran_fahrt = lambda a, b: echt.kran_fahrt(a, b) + 1
    monkeypatch.setattr(vl, "an", schein)
    funde = _hat_funde("laden", vl.Lager(phi0=0.7))
    assert any(f[0] == "Dauer der Umstapelung" for f in funde)


def test_gegenprobe_flach_auf_den_hoechsten_stapel(monkeypatch):
    """„Flach“ lagert auf den höchsten statt den niedrigsten Stapel mit freiem Platz ein: Der Orakeltest meldet die Einlagerregel."""
    echt = vl.waehle_platz

    def falsch(h, x, regel, n_lage):
        if regel != "flach":
            return echt(h, x, regel, n_lage)
        offen = [i for i in range(vl.N_STAPEL) if h[i] < n_lage]
        m = max(h[i] for i in offen)
        return [i for i in offen if h[i] == m][0]

    monkeypatch.setattr(vl, "waehle_platz", falsch)
    funde = _hat_funde("loeschen", vl.Lager(phi0=0.5, einlagern="flach"))
    assert any(f[0] == "flach: nicht der niedrigste Stapel" for f in funde)


def test_gegenprobe_kostenlos_wird_erkannt(monkeypatch):
    """Ein Baustein, der das Umstapeln trotz „kostet“ nichts kosten lässt, fällt bei der Dauer auf."""
    monkeypatch.setattr(vl.LagerTerminal, "kranzeit", lambda self, ticks: 0)
    funde = _hat_funde("laden", vl.Lager(phi0=0.7))
    assert any(f[0] == "Dauer der Umstapelung" for f in funde)
