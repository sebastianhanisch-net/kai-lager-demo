"""Jede Bauart, jeder Betrieb, jede Variante: Der Protokollprüfer (mit den Lagersätzen) findet nichts, und die Draufsicht baut aus dem Protokoll eine Seite mit den Stapelhöhen,
deren Skript sich abspielen lässt. Die Draufsicht ist die Kernvorlage, zur Laufzeit um das Lager ergänzt (`lag_szene`); der Kern bleibt unverändert."""

import shutil
import subprocess
from pathlib import Path

import pytest
import streamlit

import lag_constants as C
import lag_evaluation as ev
import lag_szene as ls
import tk_anlage as an
import tk_szene

NODE = shutil.which("node")
NACHRICHT = "streamlit:iframe:setSize"


@pytest.mark.parametrize("variante", ["kostet", "kostenlos", "zufaellig", "flach"])
@pytest.mark.parametrize("bauart", C.BAUARTEN)
def test_protokoll_ohne_befund(bauart, variante):
    betrieb = "laden" if variante in C.VARIANTEN["laden"] else "loeschen"
    a = an.Anlage(variante=bauart, betrieb=betrieb, n_fahrzeuge=9, n_container=210)
    lauf = ev.einzellauf(a, ev.lager(betrieb, 0.7, variante), 31, pruefen=True)
    assert not lauf.verklemmt and lauf.funde == 0


def test_draufsicht_sendet_die_nachricht_die_streamlit_versteht():
    assert NACHRICHT in tk_szene.VORLAGE.read_text(encoding="utf-8")
    assert NACHRICHT in ls.seite([("x", _szene())], False)
    dateien = list((Path(streamlit.__file__).parent / "static" / "static" / "js").glob("IFrame*.js"))
    assert dateien and any(NACHRICHT in d.read_text(encoding="utf-8") for d in dateien)


def _kleiner_lauf(betrieb="laden", phi=0.7, variante="kostet", von=1_800_000, dauer=600, vollstaendig=False):
    a = an.Anlage(variante=an.RAHMEN, betrieb=betrieb, n_fahrzeuge=9, n_container=220)
    lauf = ev.einzellauf(a, ev.lager(betrieb, phi, variante), 23)
    return (lauf.kopf, lauf.saetze, 0 if vollstaendig else von, 10 ** 6 if vollstaendig else dauer), lauf


def _szene(*args, **kw):
    return ls.szene(*_kleiner_lauf(*args, **kw)[0])


def test_szene_hat_den_stapelzustand():
    sz = _szene()
    lg = sz["lager"]
    assert lg["n_lage"] == 4 and len(lg["h0"]) == 6 and all(len(b) == 400 for b in lg["h0"]) and len(lg["umst"]) == 6 and sz["dauer"] == 600
    assert all(0 <= h <= 4 for b in lg["h0"] for h in b) and lg["aend"] == sorted(lg["aend"], key=lambda x: x[0])
    assert any(lg["umst"]) and any(p[2] == 7 for a in sz["asc"] for p in a)               # Umstapelungen im Ausschnitt, der Kran hat die Phase 7


def test_ohne_lager_bleibt_es_die_szene_des_kerns():
    a = an.Anlage(variante=an.RAHMEN, betrieb="laden", n_fahrzeuge=9, n_container=220)
    lauf = ev.einzellauf(a, None, 23)
    sz = ls.szene(lauf.kopf, lauf.saetze, 1_800_000, 600)
    assert "lager" not in sz
    kern = tk_szene.szene(lauf.kopf, lauf.saetze, 1_800_000, 600)
    assert sz == kern                                                                    # Zug um Zug dieselbe Szene wie im Kern


@pytest.mark.parametrize("betrieb,variante", [("laden", "kostet"), ("laden", "kostenlos"), ("loeschen", "zufaellig"), ("loeschen", "flach")])
def test_hoehen_der_szene_aus_dem_protokoll_gleich_dem_endzustand_des_laufs(betrieb, variante):
    """Anfangshöhen plus alle Änderungen der Szene (das ganze Protokoll als Ausschnitt) ergeben, Stapel für Stapel, den Endzustand, den der Lauf meldet."""
    (kopf, saetze, von, dauer), lauf = _kleiner_lauf(betrieb, 0.5, variante, vollstaendig=True)
    sz = ls.szene(kopf, saetze, von, dauer)
    h = [list(b) for b in sz["lager"]["h0"]]
    assert h == lauf.hoehe_anfang
    for t, j, i, d in sz["lager"]["aend"]:
        h[j][i] += d
        assert 0 <= h[j][i] <= 4
    assert h == lauf.hoehe_ende


def test_ausschnitt_beginnt_mit_den_hoehen_zu_seinem_beginn():
    (kopf, saetze, _, _), lauf = _kleiner_lauf(vollstaendig=True)
    ganz = ls.szene(kopf, saetze, 0, 10 ** 6)
    spaet = ls.szene(kopf, saetze, 1_800_000, 600)
    h = [list(b) for b in ganz["lager"]["h0"]]
    for t, j, i, d in ganz["lager"]["aend"]:
        if t <= 1800.0 + 0.05:                                                             # bis zum Beginn des Ausschnitts (auf Zehntelsekunden gerundet)
            h[j][i] += d
    gleich = sum(a == b for x, y in zip(h, spaet["lager"]["h0"], strict=True) for a, b in zip(x, y, strict=True))
    assert gleich >= 2400 - 6                                                              # bis auf Änderungen in der Rundungssekunde


def test_umstapelphasen_haben_die_dauer_der_umstapelungen():
    """Die Kranphasen 7 füllen die Dauer jeder Umstapelung (auf Zehntelsekunden), die Zahl der Umstapelungen der Szene ist die der Sätze."""
    (kopf, saetze, von, dauer), _ = _kleiner_lauf(vollstaendig=True)
    sz = ls.szene(kopf, saetze, von, dauer)
    t0 = {}
    dauern = []
    for s in saetze:
        if s[0] == "umst_a":
            t0[s[2]] = s[1]
        elif s[0] == "umst_e":
            dauern.append((s[1] - t0.pop(s[2])) / 1000)
    phasen = sum(p[1] - p[0] for a in sz["asc"] for p in a if p[2] == 7)
    assert sum(len(x) for x in sz["lager"]["umst"]) == len(dauern) > 0
    assert phasen == pytest.approx(sum(dauern), abs=0.1 * 4 * len(dauern))


def test_seite_hat_die_lagerergaenzungen():
    html = ls.seite([("Test", _szene())], False)
    for stelle in ("Draufsicht der Anlage mit Lager", "pal.lage", "z.lh", "z.um", "Stapelkran stapelt um (rosa)", "Stapelhöhe 1 bis 4 Lagen"):
        assert stelle in html, stelle
    assert "Draufsicht der Seeseite" not in html


def test_vorlage_aendert_sich_nicht_unbemerkt():
    """`lag_szene` ersetzt Stellen der Kernvorlage und prüft, dass jede genau einmal vorkommt; hier die Gegenprobe: eine geänderte Vorlage bricht den Import."""
    with pytest.raises(AssertionError):
        ls._ersetze("abc abc", "abc", "x")
    with pytest.raises(AssertionError):
        ls._ersetze("abc", "xyz", "x")


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("betrieb,phi,variante", [("laden", 0.7, "kostet"), ("laden", 0.9, "kostenlos"), ("loeschen", 0.5, "flach"), ("loeschen", 0.3, "zufaellig"), ("laden", 0.0, "kostet")])
def test_skript_der_draufsicht(tmp_path, betrieb, phi, variante):
    seite = tmp_path / "seite.html"
    seite.write_text(ls.seite([("Test", _szene(betrieb, phi, variante))], False), encoding="utf-8")
    lauf = subprocess.run([NODE, str(Path(__file__).with_name("draufsicht_pruefen.js")), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_skript_zeichnet_stapel_und_umstapelung(tmp_path):
    """Das Skript der Seite gegen einen Ersatz-Zeichenkontext: Die Stapel werden gezeichnet (viele Rechtecke mit den Farben der Lagen), und beim Umstapeln sind zwei umrandet."""
    seite = tmp_path / "seite.html"
    sz = _szene()
    seite.write_text(ls.seite([("Test", sz)], False), encoding="utf-8")
    skript = tmp_path / "zeichnen.js"
    skript.write_text(r"""
var fs = require("fs"), vm = require("vm");
var html = fs.readFileSync(process.argv[2], "utf-8");
function block(id) { return html.match(new RegExp('<script id="' + id + '"[^>]*>([\\s\\S]*?)</script>'))[1]; }
var daten = JSON.parse(block("daten")), modul = { exports: {} };
vm.runInNewContext(block("kern"), { module: modul, Math: Math });
var Kern = modul.exports, sz = daten.felder[0].szene;
var pal = Kern.palette(false), farben = {}, umrandet = 0, fuellungen = {};
pal.lage.forEach(function (f, i) { farben[f] = i + 1; });
var z0 = Kern.auswerten(sz, 0), zn = Kern.auswerten(sz, sz.dauer - 0.1);
var hoch = 0, summe = 0;
z0.lh.forEach(function (b, j) { b.forEach(function (h, i) { summe += h; if (h > 0) { hoch++; } }); });
if (summe !== sz.lager.h0.reduce(function (s, b) { return s + b.reduce(function (x, y) { return x + y; }, 0); }, 0)) { throw new Error("Höhensumme bei t = 0"); }
var aender = sz.lager.aend.filter(function (e) { return e[0] <= sz.dauer - 0.1; }).reduce(function (s, e) { return s + e[3]; }, 0);
var summeEnde = 0; zn.lh.forEach(function (b) { b.forEach(function (h) { summeEnde += h; }); });
if (summeEnde !== summe + aender) { throw new Error("Höhensumme am Ende " + summeEnde + " statt " + (summe + aender)); }
var u = null;
for (var t = 0; t < sz.dauer; t += 0.5) { var z = Kern.auswerten(sz, t); if (z.um.some(function (x) { return x; })) { u = t; break; } }
if (u === null) { throw new Error("keine laufende Umstapelung gefunden"); }
function kontext(zaehler) {
  var c = {};
  ["save", "restore", "beginPath", "rect", "clip", "moveTo", "lineTo", "stroke", "strokeRect", "setLineDash", "setTransform", "fillText"].forEach(function (n) {
    c[n] = function () { if (n === "strokeRect" && c.strokeStyle === pal.umst) { zaehler.umrandet++; } };
  });
  c.fillRect = function () { if (farben[c.fillStyle]) { zaehler.stapel[farben[c.fillStyle]] = (zaehler.stapel[farben[c.fillStyle]] || 0) + 1; } };
  c.measureText = function (t) { return { width: 6 * String(t).length }; };
  return c;
}
var zaehler = { umrandet: 0, stapel: {} };
Kern.zeichneFeld(kontext(zaehler), 560, Kern.hoehe(560, sz), sz, Kern.auswerten(sz, u), pal);
var n = 0; for (var k in zaehler.stapel) { n += zaehler.stapel[k]; }
if (n < hoch * 0.9) { throw new Error("zu wenige Stapel gezeichnet: " + n + " statt " + hoch); }
if (zaehler.umrandet < 2) { throw new Error("die beiden Stapel der Umstapelung sind nicht umrandet: " + zaehler.umrandet); }
console.log("Stapel gezeichnet:", n, "von", hoch, "mit Höhe > 0; umrandet:", zaehler.umrandet);
""", encoding="utf-8")
    lauf = subprocess.run([NODE, str(skript), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
