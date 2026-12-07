"""Plotly-Abbildungen. Alle Achsen sind gesperrt, damit Touch-Scrollen nicht am Diagramm hängen bleibt."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import lag_constants as C

FARBE_KOSTET, FARBE_KOSTENLOS, FARBE_FLACH = "#c4652f", "#2da44e", "#1f6feb"
FARBE_GRENZE = "#8b0000"


def _fest(fig, hoehe):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=90, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.14, x=0), separators=", ")
    return fig


def phi_name(phi: float) -> str:
    return "Kern" if phi == 0 else ("%g" % phi).replace(".", ",")


def umschlag_ueber_phi(je: dict):
    """Ladeumschlag über dem Anfangsfüllgrad, ein Feld je Bauart, je Fahrzeugzahl eine Linie. `je`: Bauart → Fahrzeuge → {φ0 (0 = Kern): Umschlag}."""
    fig = make_subplots(rows=1, cols=len(je), subplot_titles=[C.BAUART_NAME[b] for b in je], shared_yaxes=True)
    for spalte, (bauart, nach_fz) in enumerate(je.items(), 1):
        for fz, reihe in nach_fz.items():
            fig.add_trace(go.Scatter(x=[phi_name(p) for p in reihe], y=list(reihe.values()), mode="lines+markers", name="%d Fahrzeuge je Brücke" % fz, legendgroup=str(fz),
                                     showlegend=spalte == 1, line=dict(color=C.BAUART_FARBE[bauart] if fz == 6 else "#8aa4c8", width=2, dash="solid" if fz == 6 else "dot"),
                                     marker=dict(color=C.BAUART_FARBE[bauart]),
                                     hovertemplate="φ0 %{x}: %{y:.1f}<extra>" + "%d Fahrzeuge" % fz + "</extra>"), row=1, col=spalte)
        fig.update_xaxes(type="category", title="Anfangsfüllgrad φ0", row=1, col=spalte)
    fig.update_yaxes(title="Container je Brückenstunde", row=1, col=1)
    return _fest(fig, 380)


def woran(kosten: dict, kostenlos: dict, kern: float, um: dict):
    """Links: Umschlag über φ0 mit Kosten, kostenlos und der Kern (waagerecht). Rechts: Umstapelungen je Ladeauftrag, gemessen und exakt aus dem Anfangszustand.
    `kosten`, `kostenlos`: {φ0: Umschlag}; `um`: {φ0: {"je_auftrag", "exakt"}} (Mittel der sechs Einstellungen)."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=["Umschlag je Brückenstunde", "Umstapelungen je Ladeauftrag"])
    phis = [phi_name(p) for p in kosten]
    fig.add_trace(go.Scatter(x=phis, y=[kern] * len(phis), mode="lines", name="Kern (ohne Lager)", line=dict(color=C.FARBE_KERN, width=2, dash="dash"),
                             hovertemplate="Kern: %{y:.1f}<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=phis, y=list(kosten.values()), mode="lines+markers", name="Umstapeln kostet Zeit", line=dict(color=FARBE_KOSTET, width=2),
                             hovertemplate="φ0 %{x}: %{y:.1f}<extra>Mit Kosten</extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=phis, y=list(kostenlos.values()), mode="lines+markers", name="Umstapeln kostenlos", line=dict(color=FARBE_KOSTENLOS, width=2),
                             hovertemplate="φ0 %{x}: %{y:.1f}<extra>Kostenlos</extra>"), row=1, col=1)
    ps = [phi_name(p) for p in um]
    fig.add_trace(go.Scatter(x=ps, y=[v["je_auftrag"] for v in um.values()], mode="lines+markers", name="gemessen", line=dict(color=FARBE_KOSTET, width=2),
                             hovertemplate="φ0 %{x}: %{y:.2f}<extra>gemessen</extra>"), row=1, col=2)
    fig.add_trace(go.Scatter(x=ps, y=[v["exakt"] for v in um.values()], mode="lines+markers", name="exakt aus dem Anfangszustand", line=dict(color=C.FARBE_KERN, width=2, dash="dot"),
                             hovertemplate="φ0 %{x}: %{y:.2f}<extra>exakt</extra>"), row=1, col=2)
    fig.update_xaxes(type="category", title="Anfangsfüllgrad φ0")
    return _fest(fig, 380)


def loeschen(je: dict):
    """Löschumschlag gegen den Kern in Prozent, je Einstellung drei Balken (φ0 0,3 / 0,5 / 0,7). `je`: Text der Einstellung → {φ0: Abweichung in %}."""
    fig = go.Figure()
    farben = {0.3: "#9fb8d9", 0.5: "#5f87c0", 0.7: "#1f4e8c"}
    for phi in C.PHI_LOESCHEN:
        fig.add_trace(go.Bar(x=list(je), y=[v[phi] for v in je.values()], name="φ0 %s" % phi_name(phi), marker=dict(color=farben[phi]),
                             hovertemplate="%{x}: %{y:+.2f} %<extra>φ0 " + phi_name(phi) + "</extra>"))
    for y in (-2, 2):
        fig.add_hline(y=y, line=dict(color=FARBE_GRENZE, width=1, dash="dash"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Löschumschlag gegen den Kern (%)", zeroline=True)
    return _fest(fig, 380)


def folgeschiff(je: dict):
    """Links: Gewinn für das Folgeschiff durch flaches Einlagern (Pp von U₀), rechts: was es das erste Schiff kostet. `je`: Text der Einstellung → {"g30", "g50", "se50", "k30", "k50", "k70"}."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=["Folgeschiff lädt schneller (Pp)", "Erstes Schiff löscht langsamer (Pp)"])
    x = list(je)
    fig.add_trace(go.Bar(x=x, y=[v["g30"] for v in je.values()], name="φ0 0,3", marker=dict(color="#9fb8d9"), hovertemplate="%{x}: %{y:+.2f} Pp<extra>φ0 0,3</extra>"), row=1, col=1)
    fig.add_trace(go.Bar(x=x, y=[v["g50"] for v in je.values()], name="φ0 0,5", marker=dict(color="#1f4e8c"), error_y=dict(type="data", array=[2 * v["se50"] for v in je.values()], visible=True),
                         hovertemplate="%{x}: %{y:+.2f} Pp<extra>φ0 0,5</extra>"), row=1, col=1)
    for phi, name, farbe in ((0.3, "k30", "#9fb8d9"), (0.5, "k50", "#1f4e8c"), (0.7, "k70", "#0d2a4d")):
        fig.add_trace(go.Bar(x=x, y=[v[name] for v in je.values()], name="φ0 %s" % phi_name(phi), marker=dict(color=farbe), showlegend=phi == 0.7,
                             hovertemplate="%{x}: %{y:+.2f} Pp<extra>φ0 " + phi_name(phi) + "</extra>"), row=1, col=2)
    fig.add_hline(y=1, line=dict(color=FARBE_GRENZE, width=1, dash="dash"), row=1, col=2)
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Prozentpunkte von U₀", zeroline=True, row=1, col=1)
    fig.update_xaxes(tickangle=-35)
    return _fest(fig, 420)
