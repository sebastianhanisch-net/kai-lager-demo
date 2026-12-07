"""Presets und Permalink: jeder Preset-Wert liegt im Reglerbereich, jedes Preset hat einen Hilfetext, Unsinn aus der Adresszeile wird begrenzt."""

import lag_constants as C
import lag_evaluation as ev
import lag_presets as pr


def test_jedes_preset_ist_zulaessig_und_erklaert():
    assert list(C.PRESETS) == list(C.PRESET_HELP)
    for name in C.PRESETS:
        for key, wert in pr.preset_werte(name).items():
            assert pr.begrenzt(key, wert) == wert, (name, key)
        assert set(C.PRESETS[name]) <= set(pr.SETTING_SPECS), name
        assert C.PRESET_HELP[name], name
        w = pr.preset_werte(name)
        assert pr.konsistent(w) == w, name                           # Füllgrad und Variante gehören zum Betrieb des Presets


def test_vier_presets_in_der_reihenfolge_des_bauplans():
    assert list(C.PRESETS) == ["Leeres gegen volles Lager", "Kostenlos umstapeln", "Löschen: flach gegen zufällig", "Folgeschiff"]


def test_presets_sind_verschieden():
    werte = [tuple(sorted(pr.preset_werte(n).items())) for n in C.PRESETS]
    assert len(set(werte)) == len(werte)


def test_standard_ist_laden_mit_rahmen_und_halbvollem_lager():
    s = {k: spec.default for k, spec in pr.SETTING_SPECS.items()}
    assert (s["betrieb"], s["bauart"], s["fahrzeuge"], s["phi0"], s["variante"], s["vergleich"], s["seed"]) == ("laden", "RAHMEN", 6, 0.5, "kostet", "kern", C.DEFAULT_SEED)


def test_begrenzen():
    assert pr.begrenzt("fahrzeuge", 5) is None
    assert pr.begrenzt("phi0", 0.4) is None and pr.begrenzt("phi0", 0.9) == 0.9 and pr.begrenzt("phi0", 0.0) == 0.0
    assert pr.begrenzt("variante", "kaputt") is None and pr.begrenzt("variante", "flach") == "flach"
    assert pr.begrenzt("vergleich", "xy") is None
    assert pr.begrenzt("bauart", "XY") is None
    assert pr.begrenzt("betrieb", "umstapeln") is None
    assert pr.begrenzt("seed", -3) == 0
    assert pr.begrenzt("seed", 10**9) == C.SEED_MAX


def test_konsistent_bringt_widerspruch_in_ordnung():
    """Aus einer Adresse mit Füllgrad 0,9 beim Löschen oder „kostenlos“ beim Folgeschiff wird der Standard des Betriebs."""
    w = {**{k: s.default for k, s in pr.SETTING_SPECS.items()}, "betrieb": "loeschen", "phi0": 0.9, "variante": "kostenlos"}
    assert (pr.konsistent(w)["phi0"], pr.konsistent(w)["variante"]) == (C.PHI_STANDARD["loeschen"], C.VARIANTE_STANDARD["loeschen"])
    w = {**w, "betrieb": "folge", "phi0": 0.0, "variante": "flach"}
    assert (pr.konsistent(w)["phi0"], pr.konsistent(w)["variante"]) == (C.PHI_STANDARD["folge"], "flach")           # „flach“ gibt es auch beim Folgeschiff
    assert pr.konsistent({**w, "betrieb": "laden", "phi0": 0.7, "variante": "kostenlos"})["variante"] == "kostenlos"


def test_phi_in_der_adresszeile():
    assert pr._bruch("0.5") == 0.5 and pr._bruch("0,5".replace(",", ".")) == 0.5
    assert pr.SETTING_SPECS["phi0"].zu_url(0.5) == "0.5" and pr.SETTING_SPECS["phi0"].zu_url(0.0) == "0"


def test_jedes_preset_liegt_im_vorgerechneten_raster(vorgerechnet):
    """Sonst zeigte die Seite für das Beispiel keine Mittel: A und B haben eine vorgerechnete Zelle."""
    for name in C.PRESETS:
        w = pr.preset_werte(name)
        a = ev.normiert(w["betrieb"], w["phi0"], w["variante"])
        b = ev.normiert(w["betrieb"], 0.0, C.VARIANTE_STANDARD[w["betrieb"]]) if w["vergleich"] == "kern" else ev.normiert(w["betrieb"], w["phi0"], C.GEGENSTUECK[w["variante"]])
        for betrieb, phi, variante in (a, b):
            assert ev.vorhanden(vorgerechnet, betrieb, w["bauart"], w["fahrzeuge"], phi, variante), (name, phi, variante)
