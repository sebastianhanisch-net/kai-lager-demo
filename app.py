"""Das Gedächtnis des Lagers: Was kostet ein volles Lager? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ereignisdiskretes Modell der Seeseite eines Containerterminals (Brücken, Fahrzeuge, Stapelkräne) mit einem Lager, das sich merkt, wo jeder Container liegt: Wer einen Container
will, muss die darüber umstapeln. Die Demo fragt, was ein volles Lager den Ladeumschlag kostet, ob das Löschen es spürt und was eine flache Einlagerung dem nächsten Schiff nützt.
Alle Anlagenwerte sind Annahmen; das Modell ist nicht validiert. Kern: tk_*.py und ts_*.py (Kopie aus der gemeinsamen Quelle der Reihe), Seite und Auswertung: lag_*.py.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden

import lag_constants as C
import lag_evaluation as ev
import lag_szene
import lag_urteile as u
import lag_visualization as vis
from lag_layout import dunkles_design, kopf_css
from lag_pdf_export import bericht
from lag_presets import (
    betrieb_gewechselt,
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

komma = ev.komma
STUECK_1 = "https://sebastianhanisch-kai-entkopplung-demo.streamlit.app"
STUECK_2 = "https://sebastianhanisch-kai-zuteilung-demo.streamlit.app"
STUECK_3 = "https://sebastianhanisch-kai-vorab-demo.streamlit.app"
STUECK_4 = "https://sebastianhanisch-kai-ladefolge-demo.streamlit.app"
STUECK_5 = "https://sebastianhanisch-kai-schiff-lkw-demo.streamlit.app"

st.set_page_config(page_title="Das Gedächtnis des Lagers – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner=False)
def _vorgerechnet():
    return ev.lade_precomputed()


@st.cache_data(show_spinner=False, max_entries=32)
def _lauf(betrieb, bauart, fahrzeuge, phi0, variante, seed):
    """Ein Lauf, auf das eingedampft, was die Seite braucht (das Protokoll selbst wäre zu groß für den Zwischenspeicher)."""
    r = ev.lauf(betrieb, bauart, fahrzeuge, phi0, variante, seed)
    try:
        r.szene = lag_szene.szene(r.kopf, r.saetze, von=C.SZENE_AB_H * 3_600_000, dauer_s=C.SZENE_DAUER_S)
    except Exception:                                   # eine Draufsicht ist nur ein Zusatz
        r.szene = None
    r.kopf, r.saetze, r.hoehe_anfang, r.hoehe_ende = None, None, None, None
    return r


def phi_text(phi):
    return "0 (Kern, ohne Lager)" if phi == 0 else komma(phi, 1)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in lag_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📦 Das Gedächtnis des Lagers: Was kostet ein volles Lager?")
st.markdown(
    """
In den ersten Stücken liegt jeder Container frei zugänglich (nichts liegt über ihm; die Greifhöhe folgt einer gezogenen Lage 1 bis 4): Wer ihn will, bekommt ihn. In einem echten Lager stehen Container in Stapeln, und wer einen **unten** liegenden Container will, muss die
darüber zuerst **umstapeln**. Das Lager hat ein **Gedächtnis**: Es weiß, wo jeder Container liegt und wie hoch jeder Stapel ist, und wer unten liegt, kostet Kranzeit für das Umstapeln darüber. Diese Demo fragt: **Was
kostet ein volles Lager den Ladeumschlag? Spürt das Löschen es? Und was nützt es dem nächsten Schiff, wenn das erste flach eingelagert hat?** Alle Anlagenwerte sind **angenommen**; das
Modell ist **nicht validiert**. Sechstes Stück der Reihe zum Containerterminal, nach [Wie viele Fahrzeuge braucht eine Brücke?](%s), [Zählen oder rechnen](%s), [Vorab auslagern](%s),
[Freiheit in der Ladefolge](%s) und [Schiff oder Lkw](%s)
""" % (STUECK_1, STUECK_2, STUECK_3, STUECK_4, STUECK_5)
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/lager-gedaechtnis-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Containerlager besteht aus **Stapeln**. Wer einen Container will, der unten liegt, muss erst alle darüber **umstapeln**: Der Kran nimmt sie nacheinander ab, setzt sie auf andere Stapel und fährt zurück. Diese Kranzeit fehlt dem Schiff. Die Demo fragt, was ein volles Lager den **Ladeumschlag** kostet, ob das Ausladen (Löschen) es spürt und was es dem nächsten Schiff nützt, wenn das erste die Container **flach** eingelagert hat. Der Anfangsbestand ist gezogen, der Container jedes Ladeauftrags wird zufällig gewählt, und alle Anlagenwerte sind angenommen. Die Ergebnisse zeigen, wie sich dieses Modell verhält, nicht was ein echtes Terminal leistet.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/lager-gedaechtnis-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Anlage", expanded=True):
    st.markdown(
        """
Die Seeseite ist die der ersten Stücke: Drei Brücken **laden** oder **löschen** je 500 Container, ein gemeinsamer Pool von Fahrzeugen fährt zwischen Brücken und den sechs
Blöcken des Lagers, jeder Block hat einen **Stapelkran** und vier Übergabeplätze. Neu ist das **Lager mit Gedächtnis**: Jeder Block besteht aus 40 Bays × 10 Reihen = 400 **Stapeln**
mit höchstens 4 Lagen (zusammen 9 600 Plätze in den sechs Blöcken). Der **Anfangsfüllgrad φ0** ist der Anteil der belegten Plätze zu Beginn; der Anfangsbestand wird gezogen
(zufällig auf die Stapel verteilt oder flach auf die niedrigsten), er ist kein beobachteter Bestand. Mit φ0 = 0 gibt es kein Lager: Jeder Container liegt frei zugänglich (nichts liegt über ihm; die Greifhöhe folgt einer gezogenen Lage 1 bis 4), der Lauf ist der des Kerns.

**Laden:** Für jeden Auftrag zieht die Anlage einen Container **zufällig** und gleich wahrscheinlich unter allen belegten Plätzen des Blocks (kein Stauplan, kein Wissen um den
Abholzeitpunkt). Liegen Container über ihm, **stapelt** der Kran sie zuerst **um**: Er nimmt den obersten, setzt ihn auf den nächstgelegenen anderen Stapel mit freiem Platz und fährt zum
Stapel zurück. Jede Umstapelung braucht Fahren und Greifen nach den Formeln des Kerns; wahlweise **kostet sie nichts** (ein Gedankenexperiment: Die Umstapelungen werden gezählt, kosten aber
keine Kranzeit). **Löschen:** Der Kran stellt den Container auf einen Stapel, den die **Einlagerregel** wählt: zufällig unter allen Stapeln mit freiem Platz oder flach auf einen der niedrigsten.
**Folgeschiff:** Ein Schiff wird gelöscht (mit der gewählten Einlagerregel), danach lädt ein zweites aus dem Lager, das das erste hinterlassen hat.

**Gemessen** wird der **Umschlag je Brückenstunde** (Maß „ganz“): 500 Container geteilt durch die Stunden, bis die **letzte** Brücke fertig ist. Der **Verlust** ist der Umschlag gegen den Kern
ohne Lager mit demselben Zufalls-Seed, in Prozent des Kerns. Der Zufalls-Seed legt die Dauern der Brücke, die Zufallszahlen für die Wahl der Container und den Anfangsbestand fest und ist für A und B derselbe (der gewählte Container hängt vom Lagerzustand ab und ist daher nicht in jedem Fall derselbe; der Kern zieht seine Container aus anderen Zufallsströmen).
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Anlage")
    betrieb = st.radio("Betrieb", C.BETRIEBE, key="betrieb", format_func=C.BETRIEB_NAME.get, on_change=betrieb_gewechselt,
                       help="Laden, Löschen oder das Folgeschiff (Löschen, danach Laden aus dem hinterlassenen Lager). Mit dem Betrieb springen Füllgrad und Variante auf den Standard des Betriebs.")
    bauart = st.radio("Bauart", C.BAUARTEN, key="bauart", format_func=C.BAUART_NAME.get)
    fahrzeuge = st.select_slider("Fahrzeuge je Brücke", C.FLOTTEN, key="fahrzeuge", help="Der Pool aller Fahrzeuge ist dreimal so groß. Nur die gemessenen Werte.")
    st.header("📦 Lager")
    phi0 = st.select_slider("Anfangsfüllgrad φ0", C.PHI_OPTIONEN[betrieb], key="phi0", format_func=phi_text,
                            help="Anteil der belegten Plätze zu Beginn. 0 ist der Kern: kein Lager, jeder Container liegt frei zugänglich (nichts liegt über ihm). Beim Folgeschiff gilt der Füllgrad vor dem ersten Schiff, das löscht.")
    variante = st.radio("Umstapeln oder Einlagern", C.VARIANTEN[betrieb], key="variante", format_func=C.VARIANTE_NAME.get,
                        help="Laden: Das Umstapeln kostet Kranzeit, oder es ist kostenlos (nur ein Gedankenexperiment). Löschen und Folgeschiff: Der Kran lagert zufällig oder flach ein; beim Folgeschiff "
                             "gilt das für das erste Schiff.")
    st.header("🔀 Vergleich")
    vergleich = st.radio("B (Vergleich)", C.VERGLEICHE, key="vergleich", format_func=C.VERGLEICH_NAME.get,
                         help="B bekommt denselben Zufalls-Seed. Der Kern ist derselbe Betrieb ohne Lager; die andere Variante hat denselben Füllgrad. Gleiche Einstellung wie A: nur ein Ergebnis.")
    st.caption("Brücken (3), Blöcke (6), Übergabeplätze (4), Container (500 je Brücke), Lagen (4) und das Auftragsfenster (4) sind fest.")
    st.markdown("**Zufalls-Seed dieses Laufs**")
    seed = st.number_input("Zufalls-Seed", *bounds("seed"), key="seed", step=1)
    st.button("🎲 Neue Container und Dauern erzeugen", width="stretch", on_click=randomize_seed)
    st.caption("Ändert nur den einen Lauf (Draufsicht und große Zahlen). Die Mittel und Experimente beruhen auf festen Zufalls-Seeds.")

sync_query_params({"betrieb": betrieb, "bauart": bauart, "fahrzeuge": int(fahrzeuge), "phi0": phi0, "variante": variante, "vergleich": vergleich, "seed": int(seed)})

daten = _vorgerechnet()
e_sel = (bauart, int(fahrzeuge))
wahl_a = ev.normiert(betrieb, phi0, variante)[1:]
wahl_b = ev.normiert(betrieb, 0.0, C.VARIANTE_STANDARD[betrieb])[1:] if vergleich == "kern" else ev.normiert(betrieb, phi0, C.GEGENSTUECK[variante])[1:]
wahl_kern = ev.normiert(betrieb, 0.0, C.VARIANTE_STANDARD[betrieb])[1:]
zwei = wahl_a != wahl_b
gezeigt = [wahl_a, wahl_b] if zwei else [wahl_a]


def text_von(wahl, kurz=False):
    phi, var = wahl
    if phi == 0:
        return "Kern ohne Lager"
    if betrieb == C.LADEN:
        return "φ0 %s, %s" % (komma(phi, 1), C.VARIANTE_KURZ[var] if kurz else C.VARIANTE_NAME[var])
    if betrieb == C.LOESCHEN:
        return "φ0 %s, %s einlagern" % (komma(phi, 1), C.VARIANTE_KURZ[var])
    return "φ0 %s, erstes Schiff lagert %s ein" % (komma(phi, 1), C.VARIANTE_KURZ[var])


with st.spinner("Läufe werden gerechnet …"):
    laeufe = {w: _lauf(betrieb, bauart, int(fahrzeuge), w[0], w[1], int(seed)) for w in dict.fromkeys([*gezeigt, wahl_kern])}


def _name(wahl) -> str:
    return ev.fall(betrieb, wahl[0], wahl[1])


def _vorgerechnete_werte(wahl, feld="ganz"):
    """Werte aller Zufalls-Seeds der aktuellen Einstellung, oder None, wenn sie nicht vorgerechnet ist."""
    z = daten["zellen"].get(ev.schluessel_fall(betrieb, bauart, int(fahrzeuge), _name(wahl)))
    return None if z is None else z[feld]


def _mittel_text(wahl, feld, einheit="", stellen=1, faktor=1):
    w = _vorgerechnete_werte(wahl, feld)
    if w is None:
        return "Mittel: nicht vorgerechnet"
    w = ev.beendet(w)
    return "Mittel: –" if not w else "Mittel: %s%s" % (ev.tausend(faktor * ev.mittel(w), stellen), einheit)


def _verlust_lauf(wahl):
    """Verlust des einen Laufs gegen den Kern mit demselben Zufalls-Seed in Prozent des Kerns; None beim Kern selbst oder bei einem verklemmten Lauf."""
    lauf, kern = laeufe[wahl], laeufe[wahl_kern]
    if wahl[0] == 0 or lauf.verklemmt or kern.verklemmt:
        return None
    return 100 * (1 - lauf.werte["ganz"] / kern.werte["ganz"])


def _verlust_mittel_text(wahl):
    if wahl[0] == 0:
        return "Kern: Bezug"
    return "Mittel: %s %%" % ev.tausend(u.verlust(daten, betrieb, e_sel, _name(wahl)), 1)


# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🗺️ Draufsicht")
if zwei:
    if st.session_state.get("draufsicht_lauf") not in gezeigt:      # ein Wert aus einer früheren Einstellung gilt nicht mehr
        st.session_state.pop("draufsicht_lauf", None)
    welche = st.radio("Gezeigt wird", gezeigt, horizontal=True, key="draufsicht_lauf", format_func=text_von)
else:
    welche = wahl_a
if laeufe[welche].szene:
    st.caption("%d Minuten, beginnend %d Stunden nach Beginn des Laufs; %sderselbe Zufalls-Seed. Die Draufsicht rechnet nichts, sie spielt das Protokoll des Laufs ab. Die Zähler darin gelten nur "
               "für diesen Ausschnitt. Jeder Block ist ein Raster aus 400 Stapeln; je dunkler ein Stapel, desto höher. Beim Umstapeln ist der Kran rosa, und die beiden beteiligten Stapel sind umrandet."
               % (C.SZENE_DAUER_S // 60, C.SZENE_AB_H, "für beide Läufe derselbe Zeitpunkt, " if zwei else ""))
    st.iframe(lag_szene.seite([("%s, %d Fahrzeuge je Brücke, %s" % (text_von(welche), fahrzeuge, C.BETRIEB_NAME[betrieb]), laeufe[welche].szene)], dunkles_design()), height="content")
else:
    st.warning("Keine Draufsicht für diesen Lauf.")

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.caption("Große Zahl: der eine Lauf mit dem eingestellten Zufalls-Seed. Darunter: Mittel über %d vorgerechnete Läufe mit festen Zufalls-Seeds (nur für die gemessenen Einstellungen)."
           % len(C.MESS_SEEDS))
if betrieb == C.FOLGE:
    st.caption("Folgeschiff: Gezeigt ist das Laden des zweiten Schiffs aus dem Lager, das das erste hinterlassen hat; sein Zufalls-Seed ist der eingestellte plus %s." % ev.tausend(C.LADE_VERSATZ))

a = laeufe[wahl_a]
b = laeufe[wahl_b] if zwei else None
spalten = st.columns(len(gezeigt))
for spalte, w in zip(spalten, gezeigt):
    lauf = laeufe[w]
    with spalte:
        st.markdown("**%s: %s**" % ("A" if w == wahl_a else "B", text_von(w)))
        if lauf.verklemmt:
            st.error("Verklemmt nach %s h." % komma(lauf.stand_ms / 3_600_000))
            continue
        v = lauf.werte
        ref = b if (zwei and w == wahl_a and not b.verklemmt) else None
        m1, m2 = st.columns(2)
        m3, m4 = st.columns(2)
        m5, m6 = st.columns(2)
        m1.metric("Umschlag je Brückenstunde", komma(v["ganz"]),
                  delta=("%s %% gegen B" % ev.vorzeichen(100 * (v["ganz"] / ref.werte["ganz"] - 1)).replace("−", "-")) if ref else None,    # mit ASCII-Minus: nur so färbt Streamlit rot
                  help="500 Container je Brücke geteilt durch die Stunden, bis die letzte Brücke fertig ist. Brückengrenze dieses Laufs: %s." % komma(v["g"]))
        m1.caption(_mittel_text(w, "ganz"))
        verlust = _verlust_lauf(w)
        m2.metric("Verlust gegen den Kern", "–" if verlust is None else "%s %%" % komma(verlust),
                  help="100 · (1 − Umschlag / Umschlag des Kerns) mit demselben Zufalls-Seed. Negativ: mehr Umschlag als der Kern. Beim Kern selbst gibt es keinen Verlust.")
        m2.caption(_verlust_mittel_text(w))
        if betrieb == C.LOESCHEN:
            m3.metric("Füllgrad am Ende", "–" if v["phi_ende"] is None else "%s %%" % komma(100 * v["phi_ende"]),
                      help="Anteil der belegten Plätze nach dem letzten Auftrag. Beim Löschen füllt sich das Lager.")
            m3.caption(_mittel_text(w, "phi_ende", " %", 1, 100))
            m4.metric("Einlagern je Auftrag (Teil 2)", "–" if v["teil2_s"] is None else "%s s" % komma(v["teil2_s"]),
                      help="Mittlere Kranzeit vom Übergabeplatz bis der Container auf dem gewählten Stapel steht (Fahren und Absetzen).")
            m4.caption(_mittel_text(w, "teil2_s", " s"))
        else:
            m3.metric("Umstapelungen je Ladeauftrag", "–" if v["umst_je_auftrag"] is None else komma(v["umst_je_auftrag"], 2),
                      help="Wie viele Container der Kran im Mittel umsetzen muss, bevor er den gewünschten erreicht. Beim Kern 0.")
            m3.caption(_mittel_text(w, "umst_je_auftrag", "", 2))
            m4.metric("Zeit je Umstapelung", "–" if v["umst_s_je_umstapelung"] is None else "%s s" % komma(v["umst_s_je_umstapelung"]),
                      help="Fahren und Greifen nach den Formeln des Kerns, auch beim kostenlosen Umstapeln (dort wird sie nicht gebraucht).")
            m4.caption(_mittel_text(w, "umst_s_je_umstapelung", " s"))
        m5.metric("Auslastung des Stapelkrans", "–" if v["ausl_kran"] is None else "%s %%" % komma(100 * v["ausl_kran"], 0),
                  help="Anteil der Zeit bis zum Schiffsende, in der der Kran arbeitet (Mittel der Blöcke).")
        m5.caption(_mittel_text(w, "ausl_kran", " %", 0, 100))
        if betrieb == C.LADEN and w[0] > 0 and w[1] == "kostet":
            m6.metric("Anteil des Verlusts am Umstapeln", "%s %%" % komma(100 * u.anteil_umstapeln(daten, e_sel, w[0]), 0),
                      help="Wie viel vom Verlust zurückkommt, wenn das Umstapeln nichts kostet. Mittel über die vorgerechneten Läufe, kein Wert dieses einen Laufs.")
            m6.caption("Mittel über %d Läufe" % len(C.MESS_SEEDS))
        else:
            m6.metric("Anteil des Verlusts am Umstapeln", "–", help="Nur für das Laden mit Kosten und gefülltem Lager.")
            m6.caption("nur Laden mit Kosten")
        if betrieb == C.FOLGE and w[0] > 0 and v.get("loesch_phi") is not None:
            st.caption("Erstes Schiff: gelöscht in %s h, Füllgrad danach %s %%; die Umstapelungen je Auftrag aus dem hinterlassenen Zustand wären im Mittel %s."
                       % (komma(v["loesch_dauer_h"]), komma(100 * v["loesch_phi"]), komma(v["loesch_erw_umst"], 2)))

verlust_a = _verlust_lauf(wahl_a)
art_einzel, text_einzel = u.verdict_einzel(text_von(wahl_a), a, text_von(wahl_b) if zwei else None, b, verlust_a)
getattr(st, art_einzel)(text_einzel)
text_paar = None
if zwei:
    ua, ub = _vorgerechnete_werte(wahl_a), _vorgerechnete_werte(wahl_b)
    if ua is None or ub is None:
        st.caption("Für diesen Vergleich sind keine Mittel vorgerechnet.")
    else:
        art_paar, text_paar = u.verdict_paar(text_von(wahl_a), text_von(wahl_b), ua, ub)
        getattr(st, art_paar)(text_paar)

kennzahlen = []
for w in gezeigt:
    lauf = laeufe[w]
    kennzahlen.append((text_von(w), "verklemmt nach %s h" % komma(lauf.stand_ms / 3_600_000) if lauf.verklemmt else
                       "%s Container je Brückenstunde%s" % (komma(lauf.werte["ganz"]), "" if lauf.werte["umst_je_auftrag"] is None else
                                                            ", %s Umstapelungen je Ladeauftrag" % komma(lauf.werte["umst_je_auftrag"], 2))))
einstellungen = [("Betrieb", C.BETRIEB_NAME[betrieb]), ("Bauart", C.BAUART_NAME[bauart]), ("Fahrzeuge je Brücke", int(fahrzeuge)), ("Anfangsfüllgrad φ0", phi_text(phi0)),
                 ("Umstapeln oder Einlagern", C.VARIANTE_NAME[variante]), ("Vergleich B", C.VERGLEICH_NAME[vergleich]), ("Zufalls-Seed", int(seed))]
st.download_button("📄 Bericht als PDF", data=bericht("Das Gedächtnis des Lagers", einstellungen, kennzahlen, [t for t in (text_einzel, text_paar) if t]),
                   file_name="gedaechtnis_des_lagers.pdf", mime="application/pdf", on_click="ignore")

st.markdown("---")


def _tabelle(kopf, zeilen):
    return "\n".join(["| %s |" % " | ".join(kopf), "|%s|" % "|".join("---" for _ in kopf)] + ["| %s |" % " | ".join(z) for z in zeilen])


def _e_text(e):
    return "%s, %d Fahrzeuge je Brücke" % (C.BAUART_KURZ[e[0]], e[1])


R1, R2, R3, R4, R5A, R5B = u.f1(daten), u.f2(daten), u.f3(daten), u.f4(daten), u.f5a(daten), u.f5b(daten)

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Was kostet ein volles Lager?")
st.caption("Umschlag je Brückenstunde beim Laden über dem Anfangsfüllgrad, für jede Bauart mit 3 und 6 Fahrzeugen je Brücke (Mittel über %d Zufalls-Seeds; das Umstapeln kostet Kranzeit). "
           "„Kern“ ist das Laden ohne Lager: Jeder Container liegt frei zugänglich (nichts liegt über ihm)." % len(C.MESS_SEEDS))
je1 = {bt: {fz: u.umschlag_ueber_phi(daten, (bt, fz)) for fz in C.FLOTTEN} for bt in C.BAUARTEN}
st.plotly_chart(vis.umschlag_ueber_phi(je1), width="stretch", key="voll")
art, text = u.verdict_voll(R1, R2)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Woran liegt es?")
um = {phi: u.umstapelungen(daten, phi) for phi in C.PHI_LADEN}
st.caption("Links: Umschlag beim Laden für %s, %d Fahrzeuge je Brücke, wenn das Umstapeln Kranzeit kostet und wenn es nichts kostet (Mittel über %d Zufalls-Seeds); die gestrichelte Linie ist der Kern. "
           "Rechts: Umstapelungen je Ladeauftrag, gemessen und exakt aus dem Anfangszustand berechnet, im Mittel der sechs Einstellungen." % (C.BAUART_NAME[bauart], fahrzeuge, len(C.MESS_SEEDS)))
mit_kosten, ohne_kosten = u.umschlag_ueber_phi(daten, e_sel, "L"), u.umschlag_ueber_phi(daten, e_sel, "K")
st.plotly_chart(vis.woran({p: v for p, v in mit_kosten.items() if p > 0}, {p: v for p, v in ohne_kosten.items() if p > 0}, mit_kosten[0.0], um), width="stretch", key="woran")
art, text = u.verdict_woran(R3, {0.3: um[0.3], 0.9: um[0.9]})
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Und das Löschen?")
st.caption("Löschumschlag gegen den Kern in Prozent bei zufälliger Einlagerung, für jede Einstellung und jeden Füllgrad (Mittel gegen Mittel über %d Zufalls-Seeds). Die gestrichelten Linien "
           "markieren ±2 %%." % len(C.MESS_SEEDS))
st.plotly_chart(vis.loeschen({_e_text(x["e"]): dict(zip(C.PHI_LOESCHEN, x["abw"], strict=True)) for x in R4}), width="stretch", key="loeschen")
art, text = u.verdict_loeschen(R4)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Was nützt flach einlagern?")
st.caption("Links: Wie viel schneller das Folgeschiff lädt, wenn das erste Schiff flach statt zufällig eingelagert hat (Prozentpunkte des Umschlags ohne Lager; Fehlerbalken: zwei Standardfehler über %d "
           "Zufalls-Seeds). Rechts: Was das erste Schiff dafür an Löschumschlag zahlt; die gestrichelte Linie ist 1 Pp." % len(C.MESS_SEEDS))
je4 = {_e_text(x["e"]): {"g30": x["pp30"], "g50": x["pp50"], "se50": x["se50"], "k30": y["pp30"], "k50": y["pp50"], "k70": y["pp70"]} for x, y in zip(R5A, R5B, strict=True)}
st.plotly_chart(vis.folgeschiff(je4), width="stretch", key="folge")
art, text = u.verdict_folge(R5A, R5B)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wie sicher sind die Annahmen?")
e_emp = (C.EMP_BAUART, C.EMP_FLOTTE)
st.caption("Je eine Änderung gegen den Standard, für %s, %d Fahrzeuge je Brücke, beim Laden mit Kosten (Mittel über %d Zufalls-Seeds): Umschlag und Unterschied zum Standard (gepaart) bei zwei Füllgraden."
           % (C.BAUART_NAME[C.EMP_BAUART], C.EMP_FLOTTE, len(C.MESS_SEEDS)))
emp = u.emp_alle(daten)
zeilen = []
for name in ("",) + tuple(C.EMPFINDLICHKEIT):
    zeile_ = ["%s%s" % (name + ": " if name else "", C.EMP_NAME[name])]
    for phi in C.EMP_PHI:
        prozent = "%02d" % round(100 * phi)
        if not name:
            zeile_.append(komma(u.m(u.zz(daten, "laden", e_emp, "L" + prozent))))
        else:
            r = emp[(name, phi)]
            zeile_.append("%s (%s, %s %%)" % (komma(r["u"]), ev.vorzeichen(r["diff"]), ev.vorzeichen(r["prozent"])))
    zeilen.append(zeile_)
st.markdown(_tabelle(["Annahme"] + ["Umschlag bei φ0 %s (Unterschied zum Standard)" % komma(phi, 1) for phi in C.EMP_PHI], zeilen))
abw = u.abweichungen(daten)
st.caption("Überschlag gegen Messung (Mittel der sechs Einstellungen, Laden mit Kosten): Die Umstapelungen je Auftrag gegen den exakten Wert aus dem Anfangszustand, und die Auslastung des Krans gegen die "
           "Annahme der Überschlagsrechnung vor der Messung.")
zeilen = []
for phi in C.PHI_LADEN:
    x = u.umstapelungen(daten, phi)
    zeilen.append([komma(phi, 1), komma(x["je_auftrag"], 3), komma(x["exakt"], 3), "%s %%" % ev.vorzeichen(abw[phi]), "%s s" % komma(x["s_je_umst"]), "%s %%" % komma(100 * x["ausl"], 0),
                   "%d %%" % C.UEBERSCHLAG_AUSLASTUNG[phi] if phi in C.UEBERSCHLAG_AUSLASTUNG else "–"])
st.markdown(_tabelle(["φ0", "Umstapelungen je Auftrag gemessen", "exakt aus dem Anfangszustand", "Abweichung", "Zeit je Umstapelung", "Auslastung des Krans gemessen", "Überschlag der Auslastung"], zeilen))
art, text = u.verdict_annahmen(emp, abw)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 6 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Alle Einstellungen")
st.caption("Mittel über %d Zufalls-Seeds. Laden: Verlust gegen den Kern (Umstapeln kostet Kranzeit); fett: Das Lager kostet bei φ0 0,5 deutlich Umschlag (mindestens %d %% des Umschlags des Kerns und "
           "mindestens %d Standardfehler). Löschen: Abweichung vom Kern bei zufälliger Einlagerung und φ0 0,7. Folgeschiff und erstes Schiff: flach gegen zufällig bei φ0 0,5 in Prozentpunkten des Umschlags "
           "ohne Lager." % (len(C.MESS_SEEDS), C.DEUTLICH_PROZENT, C.DEUTLICH_SE))
zeilen = []
for x1, x4, x5a, x5b in zip(R1, R4, R5A, R5B, strict=True):
    e = x1["e"]
    verluste = u.verlust_ueber_phi(daten, e)
    zeilen.append([_e_text(e), komma(x1["u0"])] + [("**%s %%**" % komma(verluste[phi])) if (phi == 0.5 and x1["deutlich"]) else "%s %%" % komma(verluste[phi]) for phi in C.PHI_LADEN]
                  + ["%s %%" % ev.vorzeichen(x4["abw"][-1], 2), "%s Pp" % ev.vorzeichen(x5a["pp50"]), "%s Pp" % ev.vorzeichen(x5b["pp50"])])
st.markdown(_tabelle(["Einstellung", "Laden: Umschlag des Kerns"] + ["Verlust bei φ0 %s" % komma(phi, 1) for phi in C.PHI_LADEN]
                     + ["Löschen: Abweichung bei φ0 0,7", "Folgeschiff: flach gewinnt", "Erstes Schiff: flach kostet"], zeilen))
with st.expander("Alle %d Zellen (Betrieb × Bauart × Fahrzeuge × Fall)" % len(daten["zellen"])):
    st.dataframe([{"Betrieb": C.BETRIEB_KURZ[k.split("|")[0]], "Bauart": C.BAUART_KURZ[k.split("|")[1]], "Fahrzeuge je Brücke": int(k.split("|")[2]), "Fall": k.split("|")[3],
                   "Umschlag (Mittel)": round(ev.mittel(ev.beendet(z["ganz"])), 2), "Standardfehler": round(ev.standardfehler(ev.beendet(z["ganz"])), 3)}
                  for k, z in daten["zellen"].items()], hide_index=True)
art, text = u.verdict_alle(u.erfuellt(daten))
getattr(st, art)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(_tabelle(["Was das Modell annimmt oder weglässt", "Was daraus folgt"], [list(z) for z in u.grenzen(daten)]))

st.markdown("**Was vor der Messung erwartet war und nicht oder nur zum Teil bestätigt wurde**")
st.caption("Diese Erwartungen hat die Messung auf den Zufalls-Seeds der Demo nicht bestanden (sie durften ausbleiben) oder sie standen als Überschlag vor der Messung; bei F4 genügten 5 von 6 Einstellungen, die Aussage gilt als erfüllt, und eine Einstellung lag darüber. Ihre Zahlen stehen hier, "
           "damit die Seite nicht nur die bestandenen Aussagen zeigt.")
st.markdown(_tabelle(["Erwartung", "Messung", "Aussage"], [[erw, bef, k] for k, erw, bef in u.verfehlt(daten)]))

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/lager-gedaechtnis-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind ein Lager aus Stapeln mit einem Anfangsfüllgrad und ein Schiff, das geladen oder ausgeladen wird. Gesucht ist, wie viel Umschlag das Lager gegenüber dem Lauf ohne Lager kostet und woran es liegt.

| Symbol | Bedeutung |
|---|---|
| $\varphi_0$ | Anfangsfüllgrad: Anteil der belegten Plätze zu Beginn |
| $U$, $U_0$ | Umschlag je Brückenstunde mit Lager bzw. im Kern ohne Lager |
| $V$ | Verlust gegen den Kern, in Prozent |
| $T_b$ | Zeitpunkt, zu dem Brücke $b$ ihren 500. Container fertig hat |
| $h$, $l$, $m$ | Höhe des Stapels, Lage des gesuchten Containers und Zahl der Container darüber ($m = h - l$) |
| $q$, $z$ | Quellstapel und Zielstapel einer Umstapelung |
| $f$, $g$ | Fahrzeit und Greifzeit des Krans |
| $d$ | Dauer einer Umstapelung |
| $E$, $h_i$ | erwartete Umstapelungen je Auftrag und Höhe des Stapels $i$ |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/lager-gedaechtnis-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
Dies ist eine Skizze; sie nennt die wesentlichen Werte, nicht jede Ablaufregel. Zeit läuft ereignisgesteuert in ganzen Millisekunden. Die Seeseite (Anlage, Fahrzeiten, Brücke,
Block und Stapelkran) ist die des ersten Stücks mit dessen Standardwerten, mit Maß wie im vierten Stück.

**Maß:** Mit $T_b$ als Zeitpunkt, zu dem Brücke $b$ ihren 500. Container fertig hat, ist der Umschlag je Brückenstunde

$$U = \frac{500}{\max_b T_b / 3600\,\text{s}}$$

und der Verlust gegen den Kern ohne Lager mit demselben Zufalls-Seed $V = 100\,(1 - U / U_0)$ in Prozent.

**Lager:** Jeder Block hat 400 Stapel (40 Bays × 10 Reihen) mit höchstens 4 Lagen; ein Stapel hat keine Lücken. Zu Beginn liegen in jedem Block $\text{round}(\varphi_0 \cdot 400 \cdot 4)$ Container,
nacheinander auf einen zufälligen Stapel mit freiem Platz oder auf einen der niedrigsten. Beim Laden wird der Container gleichverteilt unter den belegten Plätzen des Blocks gezogen; liegt er in Lage $l$
eines Stapels der Höhe $h$, sind es $m = h - l$ Umstapelungen. Eine Umstapelung nimmt den obersten Container des Stapels $q$ und setzt ihn auf den nächstgelegenen anderen Stapel $z$ mit freiem Platz
(kleinste Fahrzeit des Krans, bei Gleichstand die kleinste Bay, dann die kleinste Reihe) und fährt zurück:

$$d = g\bigl(h_q\bigr) + f(q, z) + g\bigl(h_z + 1\bigr) + f(z, q)$$

mit der Fahrzeit $f$ des Krans (Längs- und Querrichtung mit Höchsttempo und Beschleunigung, die langsamere Achse bestimmt die Dauer) und der Greifzeit $g$ (Absenken, Greifen, Anheben, abhängig von der
Stapelhöhe). Beim Löschen wird der Stapel zufällig unter denen mit freiem Platz gezogen oder unter den niedrigsten; die Lage ist seine Höhe plus 1.

**Erwartete Umstapelungen** je Auftrag aus einem Zustand mit Stapelhöhen $h_i$, wenn der Container gleichverteilt gezogen wird:

$$E = \frac{\sum_i h_i (h_i - 1) / 2}{\sum_i h_i}$$

Ohne Lager ist der Lauf bitgleich der Kern-Kopie dieser Demo (Kern der Reihe; gegen die früheren Stücke selbst ist das nicht geprüft).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
