"""Draufsicht mit Lager: erweitert die Szene des Kerns (`tk_szene`) um den Stapelzustand der Blöcke, ohne die Kernquelle zu ändern.

`tk_szene` kennt die Sätze des Lagers (lager_wahl, kran_an, umst_a, umst_e, lager_platz) nicht und nimmt die Stapel der Kranaufträge aus den Kerndaten des Kopfs. Hier liest eine
Unterklasse des Bauers sie mit: Die Kranphasen bekommen den gewählten Stapel und die Umstapelungen (Kranphase 7), und jede Änderung einer Stapelhöhe wird mit ihrer Zeit festgehalten.
Die Seite dazu ist die Vorlage des Kerns, an wenigen Stellen ergänzt (jede Ersetzung wird auf genau einen Treffer geprüft; ändert sich die Vorlage, bricht der Import,
nicht die Darstellung). Wie im Kern rechnet die Szene nichts nach, sie ordnet das Protokoll nur um.

Neue Felder der Szene (nur bei einem Lauf mit Lager): `lager` = {`n_lage`, `h0` (je Block 400 Höhen zu Beginn des Ausschnitts, Index (bay − 1) · 10 + reihe),
`aend` (Änderungen [t, Block, Stapelindex, ±1] in Sekunden ab Beginn des Ausschnitts, nach Zeit geordnet), `umst` (je Block die Umstapelungen [t0, t1, von, nach], die den Ausschnitt berühren)}.
"""

import json

import tk_anlage as an
import tk_szene as ts
import ts_lager as vl

ZONE = ts.ZONE


class LagerBauer(ts.Bauer):
    """Der Bauer des Kerns, der zusätzlich die Lagersätze liest (ohne Lager im Kopf ist er der Bauer des Kerns)."""

    def __init__(self, kopf: dict):
        super().__init__(kopf)
        self.lager = kopf.get("lager")
        self.h = [list(b) for b in self.lager["anfang"]] if self.lager else []
        self.wahl = {}                                       # (Brücke, Container) → (bay, reihe, lage, n_umst)
        self.platz = {}                                      # (Brücke, Container) → (bay, reihe, lage)
        self.umst = {}                                       # (Brücke, Container) → [(t0, t1, bay0, reihe0, bay1, reihe1, Dauern)]
        self.u_offen = {}                                    # Block → Beginn und Dauern der laufenden Umstapelung
        self.aend = []                                       # (Zeit, Block, Stapelindex, ±1) in der Reihenfolge des Protokolls
        self.alle_umst = [[] for _ in range(self.ny)]        # je Block (t0, t1, von, nach)

    # ------------------------------------------------------------------ Lager (Laden)
    def s_lager_wahl(self, t, j, b, k, bay, reihe, lage, n_umst):
        self.wahl[(b, k)] = (bay, reihe, lage, n_umst)
        self.umst[(b, k)] = []

    def s_kran_an(self, t, j, b, k):
        pass

    def s_umst_a(self, t, j, b, k, bay0, reihe0, bay1, reihe1):
        i0, i1 = vl.stapel_index(bay0, reihe0), vl.stapel_index(bay1, reihe1)
        h = self.h[j]
        von, nach = (bay0, reihe0), (bay1, reihe1)
        dauern = (an.greifzeit(an.stapelhoehe(h[i0])), an.kran_fahrt(von, nach), an.greifzeit(an.stapelhoehe(h[i1] + 1)), an.kran_fahrt(nach, von))
        self.u_offen[j] = (t, dauern)

    def s_umst_e(self, t, j, b, k, bay0, reihe0, bay1, reihe1):
        t0, dauern = self.u_offen.pop(j)
        i0, i1 = vl.stapel_index(bay0, reihe0), vl.stapel_index(bay1, reihe1)
        self.umst[(b, k)].append((t0, t, bay0, reihe0, bay1, reihe1, dauern))
        self.alle_umst[j].append((t0, t, i0, i1))
        self.aend.append((t, j, i0, -1))
        self.aend.append((t, j, i1, 1))
        self.h[j][i0] -= 1
        self.h[j][i1] += 1

    def s_kran_zone(self, t, j, b, k):
        """Laden: leer zum gewählten Stapel, (umstapeln,) aufnehmen, beladen zur Übergabezone; der Container verlässt das Lager."""
        if not self.lager:
            return super().s_kran_zone(t, j, b, k)
        c = self.kran[j]
        t0, _, _, pos0 = c.auftrag
        bay, reihe, lage, _ = self.wahl[(b, k)]
        quelle = (bay, reihe)
        i = vl.stapel_index(bay, reihe)
        self.aend.append((t, j, i, -1))
        self.h[j][i] -= 1
        if self.k["kranzeit_null"]:
            c.marke = t
            return
        t1 = min(t, t0 + an.kran_fahrt(pos0, quelle))
        c.phase(t0, t1, 2, pos0, quelle, b, k)
        stand = t1
        for (u0, u1, b0, r0, b1, r1, (g1, f1, g2, f2)) in self.umst[(b, k)]:
            ziel = (b1, r1)
            a = u0
            for dauer, p0, p1 in ((g1, quelle, quelle), (f1, quelle, ziel), (g2, ziel, ziel), (f2, ziel, quelle)):
                e = min(u1, a + dauer)
                c.phase(a, e, 7, p0, p1, b, k)
                a = e
            stand = max(stand, u1)
        t2 = min(t, stand + an.greifzeit(an.stapelhoehe(lage)))
        c.phase(stand, t2, 3, quelle, quelle, b, k)
        c.phase(t2, t, 4, quelle, ZONE, b, k)

    # ------------------------------------------------------------------ Lager (Löschen)
    def s_lager_platz(self, t, j, b, k, bay, reihe, lage):
        self.platz[(b, k)] = (bay, reihe, lage)

    def s_kran_e(self, t, j, b, k):
        if not self.lager or self.laden:
            return super().s_kran_e(t, j, b, k)
        c = self.kran[j]
        bay, reihe, _ = self.platz[(b, k)]
        ziel = (bay, reihe)
        da = c.marke if self.k["kranzeit_null"] else c.marke + an.kran_fahrt(ZONE, ziel)
        c.phase(c.marke, da, 4, ZONE, ziel, b, k)
        c.phase(da, t, 6, ziel, ziel, b, k)
        c.pos = ziel
        c.auftrag = None
        c.frei_seit, c.frei_code = t, 1 if c.offen else 0
        i = vl.stapel_index(bay, reihe)
        self.aend.append((t, j, i, 1))
        self.h[j][i] += 1


def szene(kopf: dict, saetze, von: int = None, dauer_s: int = ts.FENSTER_S, vorlauf: int = 100) -> dict:
    """Szene des Zeitfensters [von, von + dauer_s] wie `tk_szene.szene`, dazu der Stapelzustand (nur wenn der Lauf ein Lager hat)."""
    if von is None:
        von = ts.fensterbeginn(saetze, kopf["n_bruecken"], vorlauf)
    ende_lauf = saetze[-1][1] if saetze else 0
    bis = min(von + dauer_s * 1000, ende_lauf)
    if bis <= von:
        von, bis = 0, max(1, min(dauer_s * 1000, ende_lauf))
    bauer = LagerBauer(kopf)
    bauer.lies(saetze)
    bauer.schliesse(max(ende_lauf, bis))
    nb, ny = bauer.nb, bauer.ny
    s = {
        "anlage": {"n_bruecken": nb, "n_bloecke": ny, "bruecken_x": list(an.BRUECKEN_X[:nb]), "block_x": [20 + 40 * j for j in range(ny)],
                   "block_y": an.BLOCK_Y, "n_bay": an.N_BAY, "bay_m": an.BAY_M, "n_reihe": an.N_REIHE,
                   "p": kopf["plaetze_bruecke"], "z": kopf["plaetze_block"]},
        "kopf": {"betrieb": kopf["betrieb"], "variante": kopf["variante"], "n_fahrzeuge": kopf["n_fahrzeuge"]},
        "von_s": ts._s(ts.zehntel(von)),
        "dauer": ts._s(ts.zehntel(bis - von)),
        "fertig": [[ts._s(ts.zehntel(t - von)) for t in zeiten if von < t <= bis] for zeiten in bauer.fertig],
        "bruecke": [ts._fenster(x, von, bis) for x in bauer.bruecke],
        "fz": [ts._fahrten(f.abschnitte, von, bis) for f in bauer.fz],
        "asc": [ts._kranphasen(c.phasen, von, bis) for c in bauer.kran],
        "plaetze_k": [[ts._fenster(platz, von, bis) for platz in gruppe.liste] for gruppe in bauer.k_platz],
        "plaetze_b": [[ts._fenster(platz, von, bis) for platz in gruppe.liste] for gruppe in bauer.b_platz],
    }
    if bauer.lager:
        h0 = [list(b) for b in bauer.lager["anfang"]]
        for (t, j, i, d) in bauer.aend:
            if t <= von:
                h0[j][i] += d
        s["lager"] = {
            "n_lage": bauer.lager["n_lage"],
            "h0": h0,
            "aend": [[ts._s(ts.zehntel(t - von)), j, i, d] for (t, j, i, d) in sorted(bauer.aend, key=lambda x: x[0]) if von < t <= bis],
            "umst": [[[ts._s(ts.zehntel(t0 - von)), ts._s(ts.zehntel(t1 - von)), i0, i1] for (t0, t1, i0, i1) in liste if t1 > von and t0 < bis]
                     for liste in bauer.alle_umst],
        }
    return s


# ------------------------------------------------------------------ die Seite: Vorlage des Kerns mit Ergänzungen

def _ersetze(text: str, alt: str, neu: str) -> str:
    assert text.count(alt) == 1, "Stelle der Vorlage nicht eindeutig oder nicht mehr da: %r" % alt[:60]
    return text.replace(alt, neu)


def _vorlage() -> str:
    v = ts.VORLAGE.read_text(encoding="utf-8")
    v = _ersetze(v, "<title>Draufsicht der Seeseite</title>", "<title>Draufsicht der Anlage mit Lager</title>")
    # Erklärtext der Legende
    v = _ersetze(v, '<p class="klein">Quer ist die Zeichnung', '<p class="klein">Lager: Jeder Block ist ein Raster aus 40 Bays × 10 Reihen = 400 Stapeln mit höchstens vier Lagen. '
                 'Die Farbe zeigt die Höhe des Stapels zur gezeigten Zeit; sie steht im Protokoll des Laufs, die Seite rechnet nichts nach. Beim Laden zieht der Stapelkran einen '
                 'zufälligen Container; liegen Container über ihm, stapelt er sie zuerst um (Kran rosa, beide Stapel umrandet) und fährt dann erst zum Block. Beim Löschen '
                 'stellt er den Container auf einen Stapel, den die Einlagerregel wählt. Der Kran ist der einzige Ort, an dem sich Lager und Schiffsseite berühren.</p>\n'
                 '    <p class="klein">Quer ist die Zeichnung')
    # Auswertung: Stapelhöhen, laufende Umstapelung, Zähler
    v = _ersetze(v, "    z.pb = plaetze(sz.plaetze_b);\n",
                 "    z.pb = plaetze(sz.plaetze_b);\n"
                 "    z.lh = [];\n"
                 "    z.um = [];\n"
                 "    z.umZahl = null;\n"
                 "    if (sz.lager) {\n"
                 "      var lg = sz.lager, q;\n"
                 "      for (var jj = 0; jj < ny; jj++) { z.lh.push(lg.h0[jj].slice()); z.um.push(null); }\n"
                 "      for (q = 0; q < lg.aend.length && lg.aend[q][0] <= t; q++) { z.lh[lg.aend[q][1]][lg.aend[q][2]] += lg.aend[q][3]; }\n"
                 "      z.umZahl = 0;\n"
                 "      lg.umst.forEach(function (liste, jb) {\n"
                 "        liste.forEach(function (u) {\n"
                 "          if (u[1] <= t) { z.umZahl++; } else if (u[0] <= t) { z.um[jb] = u; }\n"
                 "        });\n"
                 "      });\n"
                 "    }\n")
    # Farben
    v = _ersetze(v, 'asc: "#c9a2ff", chipText: "#0b1220"',
                 'asc: "#c9a2ff", umst: "#ff8fc2", lage: ["#2c3a50", "#3f5f90", "#5f8cc6", "#9cc2f0"], chipText: "#0b1220"')
    v = _ersetze(v, 'asc: "#6f42c1", chipText: "#ffffff"',
                 'asc: "#6f42c1", umst: "#b0246b", lage: ["#d3e2f4", "#92b8e2", "#4f86c6", "#1b4f8f"], chipText: "#ffffff"')
    v = _ersetze(v, '"absetzen"];', '"absetzen", "umstapeln"];')
    # Zeichnen: Stapelhöhen im Block, die beiden Stapel einer laufenden Umstapelung umrandet
    v = _ersetze(v, "      ctx.globalAlpha = 0.35;\n      ctx.beginPath();\n      for (i = 10; i < an.n_bay; i += 10) {\n", """      if (z.lh[j]) {                                    // Stapelhöhen  (JavaScript-Quelltext; lint-ok: ascii-umlaut, dezimalpunkt)
        var hz = z.lh[j], zb = ASC_BREITE / an.n_reihe;
        for (i = 0; i < hz.length; i++) {
          if (hz[i] > 0) {
            var zy = an.block_y + (Math.floor(i / an.n_reihe) + 0.5) * an.bay_m;
            ctx.fillStyle = pal.lage[Math.min(hz[i], pal.lage.length) - 1];
            ctx.fillRect(X(cx - ASC_BREITE / 2 + (i % an.n_reihe) * zb), Y(zy), zb * sc, Math.max(1, Y(zy + an.bay_m) - Y(zy)));
          }
        }
        if (z.um[j]) {
          ctx.strokeStyle = pal.umst;
          ctx.lineWidth = 2;
          [z.um[j][2], z.um[j][3]].forEach(function (si) {
            var uy = an.block_y + (Math.floor(si / an.n_reihe) + 0.5) * an.bay_m;
            ctx.strokeRect(X(cx - ASC_BREITE / 2 + (si % an.n_reihe) * zb) - 1, Y(uy) - 1, zb * sc + 2, Math.max(1, Y(uy + an.bay_m) - Y(uy)) + 2);
          });
        }
      }
      ctx.globalAlpha = 0.35;
      ctx.beginPath();
      for (i = 10; i < an.n_bay; i += 10) {
""")
    # Kran beim Umstapeln rosa
    v = _ersetze(v, "      var af = e.code === 0 ? pal.frei : warte ? pal.wartet : pal.asc;",
                 "      var af = e.code === 0 ? pal.frei : warte ? pal.wartet : e.code === 7 ? pal.umst : pal.asc;")
    # Text unter dem Titel und für Screenreader
    v = _ersetze(v, 'return "Im Ausschnitt fertig: " + fertig + "." + (warte ? " Brücken haben bisher " + warte + " der Zeit gewartet." : "");',
                 'var umText = z.umZahl === null ? "" : " Umstapelungen bisher im Ausschnitt: " + z.umZahl + ".";\n'
                 '    return "Im Ausschnitt fertig: " + fertig + "." + (warte ? " Brücken haben bisher " + warte + " der Zeit gewartet." : "") + umText;')
    # Legende
    v = _ersetze(v, '["asc-frei", "Stapelkran ohne Auftrag"]\n', '["asc-frei", "Stapelkran ohne Auftrag"],\n'
                 '    ["asc-umst", "Stapelkran stapelt um (rosa)"], ["lage", "Stapelhöhe 1 bis 4 Lagen (je dunkler, desto höher)"]\n')
    v = _ersetze(v, '      case "asc-frei": kran(pal.frei); break;\n',
                 '      case "asc-frei": kran(pal.frei); break;\n'
                 '      case "asc-umst": kran(pal.umst); break;\n'
                 '      case "lage": for (var qq = 0; qq < pal.lage.length; qq++) { ctx.fillStyle = pal.lage[qq]; ctx.fillRect(3 + qq * 10, cy - 7, 9, 14); } break;\n')
    return v


VORLAGE = _vorlage()


def seite(felder: list, dunkel: bool = False) -> str:
    """HTML der Draufsicht mit Lager. `felder`: Liste von (Titel, Szene), höchstens zwei. Nur selbst erzeugte Daten übergeben (kein Escaping von HTML-Quellen)."""
    daten = {"dunkel": bool(dunkel), "felder": [{"titel": titel, "szene": s} for titel, s in felder]}
    text = json.dumps(daten, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")      # „<“ als JSON-Escape: kein Text beendet den Datenblock
    return VORLAGE.replace("__DATEN__", text)
