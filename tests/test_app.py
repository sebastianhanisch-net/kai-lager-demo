"""Die ganze Seite mit Streamlits AppTest: jeder Preset-Knopf, jede Auswahl, gleiche Wahl in A und B, φ0 = 0, Adresszeile."""

import os

from streamlit.testing.v1 import AppTest

import lag_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _ohne_fehler(at):
    assert not at.exception, [str(e) for e in at.exception]


def _zahl(at, name):
    return len([m for m in at.metric if m.label == name])


def _werte(at, name):
    return [m.value for m in at.metric if m.label == name]


def test_start_zeigt_zwei_laeufe_und_alle_abschnitte():
    at = _fresh_app()
    assert _zahl(at, "Umschlag je Brückenstunde") == 2                      # A: Lager, B: der Kern ohne Lager
    ueberschriften = [s.value for s in at.subheader]
    assert len([x for x in ueberschriften if x.startswith("🔬")]) == 6
    assert any(x.startswith("🚧") for x in ueberschriften)
    assert len(at.get("plotly_chart")) == 4
    assert at.sidebar.radio(key="betrieb").value == "laden" and at.sidebar.select_slider(key="phi0").value == 0.5
    verluste = _werte(at, "Verlust gegen den Kern")
    assert verluste[0] != "–" and verluste[1] == "–"                         # der Kern hat keinen Verlust gegen sich selbst


def test_jeder_knopf():
    for index, label in enumerate([b.label for b in _fresh_app().button]):
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_jede_auswahl_der_seitenleiste():
    at = _fresh_app()
    for betrieb in C.BETRIEBE:
        at.sidebar.radio(key="betrieb").set_value(betrieb).run(timeout=TIMEOUT)
        _ohne_fehler(at)
        for phi in C.PHI_OPTIONEN[betrieb]:
            at.sidebar.select_slider(key="phi0").set_value(phi).run(timeout=TIMEOUT)
            _ohne_fehler(at)
        for variante in C.VARIANTEN[betrieb]:
            at.sidebar.radio(key="variante").set_value(variante).run(timeout=TIMEOUT)
            _ohne_fehler(at)
            for vergleich in C.VERGLEICHE:
                at.sidebar.radio(key="vergleich").set_value(vergleich).run(timeout=TIMEOUT)
                _ohne_fehler(at)
    for bauart in C.BAUARTEN:
        at.sidebar.radio(key="bauart").set_value(bauart).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for fz in C.FLOTTEN:
        at.sidebar.select_slider(key="fahrzeuge").set_value(fz).run(timeout=TIMEOUT)
        _ohne_fehler(at)


def test_gleiche_wahl_zeigt_ein_ergebnis_und_keinen_vergleich():
    at = _fresh_app()
    at.sidebar.select_slider(key="phi0").set_value(0.0).run(timeout=TIMEOUT)             # A ist der Kern, B (Kern) dasselbe
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 1
    assert not [r for r in at.radio if r.key == "draufsicht_lauf"]
    assert _werte(at, "Verlust gegen den Kern") == ["–"]


def test_andere_variante_als_vergleich():
    at = _fresh_app()
    at.sidebar.radio(key="vergleich").set_value("gegen").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 2
    assert all(v != "–" for v in _werte(at, "Verlust gegen den Kern"))                  # beide haben ein Lager
    assert [m.value for m in at.metric if m.label == "Anteil des Verlusts am Umstapeln"][1] == "–"      # „kostenlos“ hat keinen eigenen Anteil
    assert any("deutlich" in x.value or "Unterschied" in x.value for x in (*at.success, *at.warning, *at.info))
    at.radio(key="draufsicht_lauf").set_value(at.radio(key="draufsicht_lauf").options[1]).run(timeout=TIMEOUT)
    _ohne_fehler(at)


def test_betrieb_setzt_fuellgrad_und_variante_auf_den_standard():
    at = _fresh_app()
    at.sidebar.select_slider(key="phi0").set_value(0.9).run(timeout=TIMEOUT)
    at.sidebar.radio(key="variante").set_value("kostenlos").run(timeout=TIMEOUT)
    at.sidebar.radio(key="betrieb").set_value("loeschen").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.select_slider(key="phi0").value == C.PHI_STANDARD["loeschen"] and at.sidebar.radio(key="variante").value == "zufaellig"
    at.sidebar.select_slider(key="phi0").set_value(0.7).run(timeout=TIMEOUT)
    assert at.sidebar.select_slider(key="phi0").value == 0.7                              # danach bleibt er frei wählbar
    at.sidebar.radio(key="betrieb").set_value("folge").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.select_slider(key="phi0").value == C.PHI_STANDARD["folge"]
    assert any("Folgeschiff: Gezeigt ist das Laden des zweiten Schiffs" in c.value for c in at.caption)
    assert any(c.value.startswith("Erstes Schiff: gelöscht in") for c in at.caption)


def test_loeschen_zeigt_keine_umstapelungen():
    at = _fresh_app()
    at.sidebar.radio(key="betrieb").set_value("loeschen").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert _zahl(at, "Umstapelungen je Ladeauftrag") == 0 and _zahl(at, "Füllgrad am Ende") == 2


def test_draufsicht_umschalten():
    at = _fresh_app()
    at.radio(key="draufsicht_lauf").set_value(at.radio(key="draufsicht_lauf").options[0]).run(timeout=TIMEOUT)
    _ohne_fehler(at)


def test_adresszeile_setzt_die_regler_und_wird_begrenzt():
    at = AppTest.from_file(APP_PATH)
    for k, v in {"b": "loeschen", "bauart": "STRADDLE", "fz": "5", "phi": "0.7", "var": "flach", "vgl": "gegen", "seed": "7"}.items():
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.radio(key="betrieb").value == "loeschen"
    assert at.sidebar.radio(key="bauart").value == "STRADDLE"
    assert at.sidebar.select_slider(key="fahrzeuge").value == 6          # 5 ist keine Auswahl: Standard
    assert at.sidebar.select_slider(key="phi0").value == 0.7
    assert at.sidebar.radio(key="variante").value == "flach" and at.sidebar.radio(key="vergleich").value == "gegen"
    assert at.sidebar.number_input(key="seed").value == 7


def test_adresszeile_mit_widerspruch_wird_in_ordnung_gebracht():
    at = AppTest.from_file(APP_PATH)
    for k, v in {"b": "loeschen", "phi": "0.9", "var": "kostenlos"}.items():          # Füllgrad 0,9 und „kostenlos“ gibt es beim Löschen nicht
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.select_slider(key="phi0").value == C.PHI_STANDARD["loeschen"] and at.sidebar.radio(key="variante").value == "zufaellig"
    at = AppTest.from_file(APP_PATH)
    at.query_params["phi"] = "abc"
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.select_slider(key="phi0").value == 0.5


def test_ein_verklemmter_lauf_ist_ein_befund_kein_absturz(monkeypatch):
    """Meldet der Lauf eine Verklemmung, zeigt die Seite sie als Fehler; kein Schlüssel- oder Formatfehler."""
    import lag_evaluation as ev

    echt = ev.lauf

    def verklemmt(betrieb, bauart, fahrzeuge, phi0, variante, seed, pruefen=False):
        r = echt(betrieb, bauart, fahrzeuge, phi0, variante, seed, pruefen)
        if phi0 > 0:
            r.verklemmt, r.werte, r.stand_ms = True, None, 9_000_000
        return r

    monkeypatch.setattr(ev, "lauf", verklemmt)
    at = AppTest.from_file(APP_PATH)
    at.query_params["seed"] = "555"                      # ein Seed, der nicht im Zwischenspeicher der anderen Tests liegt
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert any("Verklemmt nach 2,5 h" in e.value for e in at.error)
    assert any("verklemmt: Nach 2,5 h" in x.value for x in at.error)

def _preset_erwartung(name):
    """Die Art der Vergleichsaussage eines Presets, aus den vorgerechneten Werten nach der Regel (nicht aus dem Text) abgeleitet."""
    import lag_evaluation as ev
    import lag_presets as pr
    import lag_urteile as u

    w = pr.preset_werte(name)
    daten = ev.lade_precomputed()
    a = ev.normiert(w["betrieb"], w["phi0"], w["variante"])
    b = ev.normiert(w["betrieb"], 0.0, C.VARIANTE_STANDARD[w["betrieb"]]) if w["vergleich"] == "kern" else ev.normiert(w["betrieb"], w["phi0"], C.GEGENSTUECK[w["variante"]])
    za, zb = (daten["zellen"][ev.schluessel(w["betrieb"], w["bauart"], w["fahrzeuge"], phi, variante)]["ganz"] for _, phi, variante in (a, b))
    v = ev.differenz(za, zb)
    if abs(v.prozent) >= C.DEUTLICH_PROZENT and abs(v.mittel) >= C.DEUTLICH_SE * v.se:
        return "liegt im Umschlag deutlich vor"
    return "Der Unterschied ist klein (" if abs(v.mittel) >= u.KLAR_SE * v.se else "kein deutlicher Unterschied zu erkennen"


def test_jedes_preset_zeigt_genau_eine_vergleichsaussage_nach_der_regel():
    """Der Fazit-Satz jedes Presets (A gegen B über alle Zufalls-Seeds) trifft die Einteilung deutlich / klein aber klar / nicht erkennbar; die Zufalls-Seed-Sätze stehen daneben."""
    namen = list(C.PRESETS)
    assert len(namen) == 4
    for name in namen:
        at = _fresh_app()
        at.sidebar.button(key="preset_" + name).click().run(timeout=TIMEOUT)
        _ohne_fehler(at)
        texte = [x.value for x in (*at.success, *at.warning, *at.info, *at.error)]
        paar = [t for t in texte if t.startswith("Im Mittel über ")]
        assert len(paar) == 1, (name, texte)
        erwartet = _preset_erwartung(name)
        assert erwartet in paar[0], (name, paar[0])
        andere = [e for e in ("liegt im Umschlag deutlich vor", "Der Unterschied ist klein (", "kein deutlicher Unterschied zu erkennen") if e != erwartet]
        assert not any(e in paar[0] for e in andere), (name, paar[0])
        einzel = [t for t in texte if " schafft „" in t]
        assert len(einzel) == 1 and einzel[0].endswith("Ein Lauf ist kein Mittel."), (name, texte)
