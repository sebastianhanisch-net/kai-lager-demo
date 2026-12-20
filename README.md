# Das Gedächtnis des Lagers: Was kostet ein volles Lager? – Streamlit-Demo

**Stand:** Die Demo ist lokal gebaut; das Repository `github.com/sebastianhanisch-net/kai-lager-demo` ist noch nicht angelegt, und die App ist noch nicht deployt (daher kein Link auf eine Live-Demo).

Sechstes Stück der Reihe zum Containerterminal, nach [Wie viele Fahrzeuge braucht eine Brücke?](https://sebastianhanisch-kai-entkopplung-demo.streamlit.app/),
[Zählen oder rechnen](https://sebastianhanisch-kai-zuteilung-demo.streamlit.app/), [Vorab auslagern](https://sebastianhanisch-kai-vorab-demo.streamlit.app/),
[Freiheit in der Ladefolge](https://sebastianhanisch-kai-ladefolge-demo.streamlit.app/) und [Schiff oder Lkw](https://sebastianhanisch-kai-schiff-lkw-demo.streamlit.app/).
In den ersten Stücken liegt jeder Container frei zugänglich (nichts liegt über ihm; die Greifhöhe folgt einer gezogenen Lage 1 bis 4): Wer ihn will, bekommt ihn. In einem echten Lager stehen Container in **Stapeln**, und wer einen unten liegenden Container will, muss die darüber
zuerst **umstapeln**. Das Lager hat ein **Gedächtnis**: Es weiß, wo jeder Container liegt und wie hoch jeder Stapel ist, und wer unten liegt, kostet Kranzeit für das Umstapeln darüber. Die Demo fragt, was ein volles Lager den Ladeumschlag
kostet, ob das Löschen es spürt und was es dem nächsten Schiff nützt, wenn das erste flach eingelagert hat.

**Alle Anlagenwerte sind angenommen. Das Modell ist nicht validiert; nichts davon ist an einem Terminal gemessen.** Die Zahlen zeigen, wie sich dieses Modell verhält.

## Warum dieses Problem

Bisher ließ das Modell jeden Container sofort greifbar sein. Ein Lager mit Stapeln verlangt etwas anderes vom Stapelkran: Er muss Container aus dem Weg räumen, die ihm nichts nützen, und die Zeit dafür fehlt
dem Schiff. Je voller das Lager, desto häufiger liegt etwas über dem gesuchten Container. Die Demo macht sichtbar, wie viel das im Modell kostet, woran es liegt und wo die Kosten **nicht** hängen.

## Befunde und Korrekturen gegenüber der Vormessung

Vor dem Bau lag eine Vormessung mit festgelegten Aussagen und Schwellen (andere Zufalls-Seeds, nicht Teil dieser Demo). Die Demo hat alles mit den Zufalls-Seeds 8000 bis 8049 neu gerechnet; die Zahlen unten sind nur die dieser Rechnung.
**Bestanden** haben F1 (Umstapeln kostet Ladeumschlag), F2 (der Verlust wächst mit dem Füllgrad), F3 (der Verlust kommt vom Umstapeln), F4 (das Löschen spürt das Lager wenig; in 5 von 6 Einstellungen,
das genügte, und eine Einstellung, ATT mit 3 Fahrzeugen, lag mit +2,1 % bei φ0 0,7 darüber), F5(a) (flach einlagern hilft dem Folgeschiff) und F6 (kein Stillstand, kein Überlauf). **Nicht bestanden** hat F5(b) („flach einlagern ist fast umsonst“). Dazu kommen ein Band und ein
Überschlag aus der Vormessung, die die Messung nicht getragen hat. Das steht auch auf der Seite, damit sie nicht nur die bestandenen Aussagen zeigt.

| Erwartung | Messung | Aussage |
|---|---|---|
| Das Löschen spürt das Lager wenig: Bei zufälliger Einlagerung weicht der Umschlag bei jedem φ0 (0,3, 0,5, 0,7) um weniger als 2 % vom Kern ab, in mindestens 5 von 6 Einstellungen (durfte ausbleiben). | In 5 von 6 Einstellungen erfüllt, das genügte nach der Schwelle (F4 gilt als erfüllt); ausgenommen ATT mit 3 Fahrzeugen je Brücke bei φ0 0,7 mit +2,10 %. | F4 |
| Flach einlagern ist fast umsonst: Beim Löschen kostet „flach“ gegen „zufällig“ bei φ0 0,5 höchstens 1 Pp Umschlag, in mindestens 4 von 6 Einstellungen (durfte ausbleiben). | Nur in 2 von 6 Einstellungen erfüllt; die Kosten liegen bei 0,2 bis 2,2 Pp (Rahmen und Straddle mit 6 Fahrzeugen: 0,2 bis 0,4 Pp, die übrigen vier Einstellungen: 1,5 bis 2,2 Pp). Die Einstellungen, in denen „flach“ höchstens 1 Pp kostet, sind die, in denen der Kern des Löschens bei mindestens 99,70 % der Brückengrenze liegt (in den übrigen bei höchstens 97,84 %); dort lässt die Grenze dem Lager wenig Spielraum (Deutung, nicht isoliert). | F5(b) |
| Plausibilitätsband: Die gemessenen Umstapelungen je Ladeauftrag liegen höchstens 15 % neben dem exakten Wert aus dem Anfangszustand. | Im Mittel der sechs Einstellungen liegen sie bei φ0 0,3 15,8 % darunter, bei φ0 0,5 5,9 %: Das Band ist bei φ0 0,3 nicht eingehalten. Naheliegende Deutung (nicht isoliert): Das Lager leert sich beim Laden; der exakte Wert aus dem Endzustand ist kleiner (0,360 / 0,765 / 1,069 / 1,301 bei φ0 0,3 / 0,5 / 0,7 / 0,9), und der Messwert liegt jeweils dazwischen. | Band |
| Auslastung des Krans: Die Überschlagsrechnung vor der Messung nahm 81 bis 93 % an (φ0 0,3 bis 0,7). | Gemessen sind 62 bis 63 % (Mittel der sechs Einstellungen; je Einstellung und Füllgrad 58 bis 66 %): Der Kran ist nicht ausgelastet, und der Umschlag fällt trotzdem. Der Überschlag nahm einen unveränderten Umschlag an. Skaliert man ihn mit dem gemessenen Verhältnis der Umschläge (Umschlag mit Lager durch Umschlag des Kerns), ergeben sich 65 bis 66 %: Rechnerisch folgt der größere Teil der Lücke daraus, dass die Läufe länger dauern; die Ursache der Lücke ist damit nicht geprüft. | Auslastung |
| Kein Lauf dauert 100 Stunden oder länger (Annahme zum Erkennen eines Stillstands). | Der längste Lauf dauert 30,3 h. | Schranke |

## Modell

Die Seeseite ist die der ersten Stücke mit deren Standardwerten: drei Brücken mit je 500 Containern, ein gemeinsamer Pool von Fahrzeugen (drei oder sechs je Brücke), sechs Blöcke mit je einem Stapelkran
und vier Übergabeplätzen, Laden oder Löschen, drei Bauarten (ATT mit Übergaberahmen, ATT ohne Rahmen, Straddle Carrier). Beim Laden hat eine Brücke höchstens 4 Container voraus
bestellt (Auftragsfenster W = 4, wie im dritten Stück; ohne Fenster verklemmte der Kern in einer Nebenmessung in 4 von 6 Einstellungen in jedem Lauf; Zählung unter „Ehrliche Grenzen“).

**Das Lager:** Jeder Block hat 400 Stapel (40 Bays × 10 Reihen) mit höchstens 4 Lagen, zusammen 9 600 Plätze in den sechs Blöcken. Ein Stapel hat keine Lücken. Der **Anfangsfüllgrad φ0** ist der Anteil
der belegten Plätze zu Beginn (0,3 bis 0,9); der Bestand wird gezogen, zufällig auf die Stapel verteilt oder flach auf die niedrigsten. Mit φ0 = 0 gibt es kein Lager: Jeder Container liegt frei zugänglich
(nichts liegt über ihm; die Greifhöhe folgt einer gezogenen Lage 1 bis 4), der Lauf ist der des Kerns.

**Laden:** Für jeden Auftrag zieht die Anlage einen Container zufällig und gleich wahrscheinlich unter allen belegten Plätzen des Blocks (kein Stauplan). Liegen m Container über ihm, stapelt der Kran
sie zuerst um: Er nimmt den obersten, setzt ihn auf den nächstgelegenen anderen Stapel mit freiem Platz (kleinste Fahrzeit des Krans, bei Gleichstand die kleinste Bay, dann die kleinste Reihe) und fährt
zurück. Jede Umstapelung braucht Fahren und Greifen nach den Formeln des Kerns; wahlweise kostet sie nichts (ein Gedankenexperiment: Die Umstapelungen werden gezählt, kosten aber keine Kranzeit).
**Löschen:** Der Kran stellt den Container auf einen Stapel, den die **Einlagerregel** wählt: zufällig unter allen Stapeln mit freiem Platz oder flach auf einen der niedrigsten.
**Folgeschiff:** Ein Schiff wird gelöscht (mit der gewählten Einlagerregel), danach lädt ein zweites aus dem Lager, das das erste hinterlassen hat. Ohne Lager ist der Lauf
bitgleich der Kern-Kopie dieser Demo (Kern der Reihe; gegen die früheren Stücke selbst ist das nicht geprüft; `tests/test_oracle_kai_lager.py`, `tests/test_kern_lager.py`).

**Hauptmaß:** Umschlag je Brückenstunde = 500 Container geteilt durch die Stunden, bis die letzte Brücke fertig ist. Der **Verlust** ist der Umschlag gegen den Kern ohne Lager mit demselben Zufalls-Seed,
in Prozent des Kerns. Als Obergrenze gilt die **Brückengrenze**: dasselbe Maß, wenn nie eine Brücke wartet; sie ist im Mittel über die Zufalls-Seeds 8000 bis 8049 39,6 Container je Brückenstunde (für die Ladeläufe des Folgeschiffs, Zufalls-Seeds 9000 bis 9049: 39,7) und hängt nicht vom
Lager ab.

## Methodik

132 Einstellungen (Betrieb × Bauart × Fahrzeuge je Brücke × Anfangsfüllgrad × Variante, dazu je eine Änderung einer Annahme), je 50 Zufalls-Seeds (8000 bis 8049), zusammen 6 600 Zellenläufe (132 × 50) in
`precomputed.json`. Beim Folgeschiff hat der Löschlauf den Zufalls-Seed s und der Ladelauf den Zufalls-Seed s + 1 000 (9000 bis 9049); in den 24 Folgeschiff-Zellen mit Lager kommt je Lauf der Löschlauf
davor hinzu (24 × 50 = 1 200 Läufe), gerechnet werden also 7 800 Simulationen. Die Vergleiche sind **gepaart**: Alle Fälle einer Einstellung bekommen dieselben Zufalls-Seeds, also dieselben Dauern der
Brücke und dieselben Zufallszahlen für die Wahl der Container (der gewählte Container hängt vom Lagerzustand ab und ist daher nicht in jedem Fall derselbe; der Kern zieht seine Container aus anderen
Zufallsströmen). Drei Vergleiche sind nicht gepaart: Der Anteil des Umstapelns am Verlust (F3), F4 und das Band vergleichen Mittel mit Mitteln derselben Zufalls-Seeds. „Deutlich“ heißt: mindestens 2 %
Unterschied und mindestens 2 Standardfehler (bei F1 und in der Tabelle der Experimente beziehen sich die 2 % auf den Umschlag des Kerns, bei den Vergleichen A gegen B auf der Seite auf den Umschlag von B).
Jeder der 6 600 Zellenläufe wurde mit Protokoll gerechnet und vom Protokollprüfer mit eigenen Formeln und den Lagersätzen (anderer Code, gleicher Urheber) geprüft; die zusätzlichen Löschläufe des Folgeschiffs
liefen ohne Protokoll und sind dem Lauf der Löschen-Zelle derselben Einstellung gleich, der dort geprüft ist. Der Verlust in den
Tabellen ist der Mittelwert der Verluste je Zufalls-Seed (gepaart); der Anteil des Umstapelns am Verlust ist [U(kostenlos) − U(Kosten)] / [U(Kern) − U(Kosten)] aus den Mitteln.

## Befunde (gemessen, keine Behauptungen)

Die Zahlen sind Mittel über 50 Zufalls-Seeds im Modell, außer den Zählungen („n von 6 Einstellungen“, „0 von 6 600 Zellenläufen“), dem längsten Lauf (F6), der Brückengrenze, den Anteilen des Kerns an der Brückengrenze und des Umstapelns
am Verlust (aus Mitteln gebildet) und den ausdrücklich genannten Nebenmessungen. Welche Zahl in welchem Test steht, zeigt die Tabelle „Zahl und Test“ im Abschnitt „Tests“; was dort fehlt, ist als „Messung dieser README, nicht im Test“ gekennzeichnet.

| Frage | Befund | Voraussetzung |
|---|---|---|
| Was kostet ein volles Lager? (F1) | Beim Laden mit Kosten für das Umstapeln liegt der Umschlag bei φ0 0,5 in 6 von 6 Einstellungen deutlich unter dem des Kerns; der Verlust beträgt 25,3 bis 25,7 % (Kern: 25,9 bis 28,9 Container je Brückenstunde, mit Lager: 19,3 bis 21,5) | Gezogener Anfangsbestand, zufällig aufgebaut mit bis zu 4 Lagen, Ziel der Umstapelung der nächste freie Stapel, Auftragsfenster W = 4; alle drei Bauarten, 3 und 6 Fahrzeuge je Brücke |
| Wächst der Verlust mit dem Füllgrad? (F2) | Im Mittel der sechs Einstellungen 18,9 % bei φ0 0,3, 25,5 % bei 0,5, 29,8 % bei 0,7 und 33,2 % bei 0,9; 0,9 minus 0,3: im Mittel 14,2 Pp, in 6 von 6 Einstellungen mindestens 1 Pp | Wie F1 |
| Woran liegt es? (F3) | Bei kostenlosem Umstapeln bleiben bei φ0 0,5 nur 1,5 bis 2,0 % Verlust statt 25,3 bis 25,7 %: 92 bis 94 % des Verlusts verschwinden, wenn das Umstapeln nichts kostet (6 von 6 Einstellungen); der Rest hängt an allem anderen, was das Lager vom Kern unterscheidet (zum Beispiel der Fahrweg zum gezogenen Stapel und die Greifhöhe nach der tatsächlichen Lage statt einer gezogenen Lage 1 bis 4; einzeln nicht getrennt gemessen) | Die Umstapelungen werden gezählt, kosten aber keine Kranzeit (Gedankenexperiment); der Anteil ist aus den Mitteln gebildet |
| Wie oft wird umgestapelt? | Im Mittel 0,48 Umstapelungen je Ladeauftrag bei φ0 0,3, 0,84 bei 0,5, 1,12 bei 0,7 und 1,36 bei 0,9; je Umstapelung braucht der Kran 64,8 bis 72,6 s | Mittel der sechs Einstellungen, Laden mit Kosten |
| Und das Löschen? (F4) | Bei zufälliger Einlagerung weicht der Löschumschlag in 5 von 6 Einstellungen bei jedem φ0 (0,3, 0,5, 0,7) um weniger als 2 % vom Kern ab (insgesamt −0,5 bis +2,1 %); Ausnahme: ATT mit 3 Fahrzeugen je Brücke bei φ0 0,7 mit +2,1 %. „Wenig“ heißt hier: unter 2 % (Mittel gegen Mittel); das sagt nicht, dass die Abweichung null ist. Der Kern des Löschens liegt in 4 von 6 Einstellungen bei mindestens 95 % der Brückengrenze 39,6 (Straddle mit 6 Fahrzeugen je Brücke: 99,96 %; Rahmen mit 6 Fahrzeugen je Brücke: 99,70 %; Straddle mit 3 Fahrzeugen je Brücke: 97,84 %; Rahmen mit 3 Fahrzeugen je Brücke: 95,45 %; ATT mit 6 Fahrzeugen je Brücke: 92,52 %; ATT mit 3 Fahrzeugen je Brücke: 75,16 %): Dort lässt die Grenze dem Lager wenig Spielraum (Deutung, nicht isoliert). Bei φ0 0,7 ist die Abweichung umso größer, je weiter der Kern von der Grenze entfernt liegt (die Rangfolge der sechs Einstellungen nach dem Abstand zur Grenze und nach der Abweichung ist gleich). Die Abweichung wächst in 6 von 6 Einstellungen mit φ0 (ATT mit 3 Fahrzeugen je Brücke: −0,2 / +1,2 / +2,1 % bei φ0 0,3 / 0,5 / 0,7). Deutlich ist das nur in 4 von 6 Einstellungen: Bei Rahmen und Straddle mit 6 Fahrzeugen je Brücke bleibt sie unter 0,2 % und liegt im Rauschen (Standardfehler 0,15 bis 0,18 %). | Mittel gegen Mittel, Kern des Löschens: 29,8 bis 39,6 Container je Brückenstunde |
| Was nützt flach einlagern? (F5a) | Wer beim Löschen flach statt zufällig einlagert, lädt das Folgeschiff bei φ0 0,5 (Füllgrad vor dem ersten Schiff; beim Laden des zweiten Schiffs ist das Lager zu 66 % gefüllt) um 2,1 bis 2,7 Pp schneller (6 von 6 Einstellungen mit mindestens 1 Pp), bei φ0 0,3 (dann zu 46 % gefüllt) um 3,9 bis 4,4 Pp | Prozentpunkte des Umschlags ohne Lager (Kern des Ladelaufs: 25,9 bis 29,0); zwischen den Schiffen vergeht keine Zeit |
| Und was kostet es? (F5b) | Das erste Schiff bezahlt dafür bei φ0 0,5 0,2 bis 2,2 Pp Umschlag; nur in 2 von 6 Einstellungen sind es höchstens 1 Pp (Rahmen und Straddle mit 6 Fahrzeugen: 0,2 bis 0,4 Pp, die übrigen vier: 1,5 bis 2,2 Pp). Die Einstellungen, in denen „flach“ höchstens 1 Pp kostet, sind die, in denen der Kern des Löschens bei mindestens 99,70 % der Brückengrenze liegt (in den übrigen bei höchstens 97,84 %); dort lässt die Grenze dem Lager wenig Spielraum (Deutung, nicht isoliert). Ein Saldo beider Schiffe ist nicht ausgewertet | Die beiden Schiffe sind getrennte Läufe |
| Wie sicher sind die Annahmen? (E1 bis E3) | E1 (Umstapelziel zuerst nur dieselbe Bay) ändert den Umschlag um höchstens 0,74 %; das Standardziel liegt aber bei φ0 0,5 in rund 95 % und bei φ0 0,7 in rund 80 % der Umstapelungen schon in derselben Bay (Nebenmessung, nicht in precomputed.json und nicht im Test: Standardläufe, Rahmen, 6 Fahrzeuge je Brücke, Zufalls-Seeds 8000 bis 8004), E1 ist also ein schwacher Test auf das Umstapelziel. Ein flach aufgebauter Anfangsbestand (E2) und höchstens 3 Lagen (E3) heben ihn bei φ0 0,5 und 0,7 um 4,0 bis 7,9 % (0,81 bis 1,69 Container je Brückenstunde); bei φ0 0,5 sind es 1,4 bis 1,7. E3 ändert zugleich die Zahl der Container: Bei φ0 0,5 liegen 3 600 statt 4 800 Container im Lager (φ0 bezieht sich auf die dann 7 200 Plätze). In einer Nebenmessung (nicht in precomputed.json und nicht im Test; Rahmen, 6 Fahrzeuge je Brücke, φ0 0,5, Zufalls-Seeds 8000 bis 8049) betrug der Verlust 25,7 % im Standard, 20,8 % bei E3 und 23,9 % bei E3 mit 4 800 Containern (φ0 2/3 bei 3 Lagen): Rund zwei Drittel des E3-Effekts (63 %) hängen demnach an der kleineren Containerzahl, nicht an der Lagengrenze (Deutung aus dieser Nebenmessung). | Nur ATT mit Rahmen, 6 Fahrzeuge je Brücke, Laden mit Kosten; E1 und E2 ändern je eine Annahme, E3 zwei Größen zugleich (Lagenzahl und Containerzahl) |
| Überschlag gegen Messung | Die gemessenen Umstapelungen je Ladeauftrag liegen 2,3 bis 15,8 % unter dem exakten Wert aus dem Anfangszustand (0,574 / 0,895 / 1,160 / 1,389 bei φ0 0,3 / 0,5 / 0,7 / 0,9). Naheliegende Deutung (nicht isoliert): Das Lager leert sich beim Laden; der exakte Wert aus dem Endzustand ist kleiner (0,360 / 0,765 / 1,069 / 1,301 bei φ0 0,3 / 0,5 / 0,7 / 0,9), und der Messwert liegt jeweils dazwischen. Die Kranauslastung liegt im Mittel der sechs Einstellungen bei 62 bis 63 % (je Einstellung und Füllgrad 58 bis 66 %) statt der 81 bis 93 % des Überschlags (aus der Vormessung übernommen, hier nicht nachgerechnet); skaliert mit dem Verhältnis der Umschläge ergäbe der Überschlag 65 bis 66 %, die Ursache der Auslastungslücke ist damit nicht geprüft | Mittel der sechs Einstellungen, Laden mit Kosten |
| Kein Stillstand (F6) | 0 von 6 600 Zellenläufen verklemmt, kein Fehler, kein Fund des Prüfers (beim Folgeschiff ist der Ladelauf geprüft; der Löschlauf davor ist dem Lauf der Löschen-Zelle gleich); der längste Lauf dauert 30,3 h | Mit Auftragsfenster W = 4 |

## Ehrliche Grenzen

| Was das Modell annimmt oder weglässt | Was daraus folgt |
|---|---|
| **Der Anfangsbestand ist gezogen** (zufällig oder flach aufgebaut), kein beobachteter Terminalbestand: Füllgrad und Verteilung der Lagen sind Annahmen | Die Zahlen gelten für diese gezogenen Bestände. Die Umstapelungen je Auftrag liegen im Mittel der sechs Einstellungen 2,3 bis 15,8 % unter dem exakten Wert aus dem Anfangszustand (φ0 0,3 bis 0,9). Naheliegende Deutung (nicht isoliert): Das Lager leert sich beim Laden; der exakte Wert aus dem Endzustand ist kleiner (0,360 / 0,765 / 1,069 / 1,301 bei φ0 0,3 / 0,5 / 0,7 / 0,9), und der Messwert liegt jeweils dazwischen. |
| **Kein Wissen um den Abholzeitpunkt:** Der Container eines Ladeauftrags wird zufällig gezogen; es gibt keinen Stauplan, kein Vorab und keine Freiheit in der Ladefolge | Ob Vorab oder Freiheit in der Ladefolge den Verlust auffangen, ist nicht gemessen. |
| **Das Umstapelziel** (der nächste freie Stapel im Block) ist eine einfache Regel | Nur „dieselbe Bay“ (E1) ist gemessen und ändert den Umschlag um höchstens 0,74 %; das Standardziel liegt aber schon bei φ0 0,5 in rund 95 % der Umstapelungen in derselben Bay (Nebenmessung, nicht in precomputed.json und nicht im Test), E1 ist also ein schwacher Test auf das Umstapelziel. Ein flach aufgebauter Anfangsbestand (E2) und höchstens 3 Lagen (E3) holen bei φ0 0,5 1,4 bis 1,7 Container je Brückenstunde zurück (Rahmen, 6 Fahrzeuge je Brücke); E3 ändert dabei zugleich die Zahl der Container (3 600 statt 4 800 bei φ0 0,5). |
| **Die Auslastung des Krans** liegt weit unter dem Überschlag | Gemessen sind 62 bis 63 % (Mittel der sechs Einstellungen; je Einstellung und Füllgrad 58 bis 66 %), der Überschlag nahm 81 bis 93 % an (aus der Vormessung übernommen, hier nicht nachgerechnet). Das ist nicht validiert; die Ursache der Lücke ist nicht geprüft. |
| **F5(b) wurde verfehlt; bei F4 lag eine von sechs Einstellungen über der Schwelle** (die Aussage F4 gilt mit 5 von 6 als erfüllt); die Aussagen gelten für diese Anlage mit dem Auftragsfenster W = 4 | Sie stehen unten mit ihren Zahlen. Ohne Fenster verklemmte der Kern in einer Nebenmessung (nicht in precomputed.json und nicht im Test; Laden, Zufalls-Seeds 8000 bis 8009, je Einstellung 10 Läufe) in 4 von 6 Einstellungen in jedem Lauf, bei ATT mit 3 Fahrzeugen je Brücke in 1 von 10 und bei Rahmen mit 3 Fahrzeugen je Brücke in keinem; mit Fenster verklemmte keiner der 60 Läufe. Was ohne Fenster mit Lager gilt, ist nicht gemessen. |
| **Lager über mehrere Tage** ist nicht Teil dieses Stücks: Das Folgeschiff ist das zweite Schiff, dessen Lager der Zustand nach dem ersten ist | Zwischen den Schiffen vergeht keine Zeit, es gibt keine Lkw an der Landseite und keine Umlagerung dazwischen. |
| **Keine Verklemmung gefunden, bewiesen ist nichts** | In den vorgerechneten 6 600 Zellenläufen kam keine vor; eine gezielte Suche vor dem Bau (2 835 Läufe mit Auftragsfenster, andere Zufalls-Seeds; liegt nicht in dieser Demo) fand auch keine. |

**Nicht validiert.** Keine Betriebsdaten; die Zahlen zeigen, wie sich dieses Modell verhält, nicht was ein bestimmtes Terminal leistet.

## Verifikation

* **Ohne Lager gleich dem Kern:** Mit φ0 = 0 entstehen dieselben Protokollsätze wie im Kern, in allen Betrieben und Bauarten (`tests/test_oracle_kai_lager.py`, `tests/test_auswertung.py`).
* **Orakel** (`tests/test_oracle_kai_lager.py`): eigene Formeln für die Dauer einer Umstapelung, das Umstapelziel (nächster Stapel nach der Fahrzeit des Krans, bei Gleichstand der kleinste Index), m = Höhe minus Lage,
  die Einlagerregeln (flach = der niedrigste Stapel), eine eigene Zählung der Stapelhöhen Schritt für Schritt aus dem Protokoll (Höhenbilanz) und den Umschlag „ganz“ aus den Sätzen. Vier Gegenproben
  verändern die Rechnung absichtlich (Gleichstand des Ziels, eine Millisekunde mehr Fahrzeit, „flach“ auf den höchsten Stapel, Kranzeit null) und müssen vom Orakel bemerkt werden.
* **Protokollprüfer:** ohne Befund für jeden Betrieb und jede Bauart (`tests/test_draufsicht.py`) und in jedem der 6 600 vorgerechneten Zellenläufe (`tests/test_precomputed.py`); beim Folgeschiff ist nur der Ladelauf geprüft, der Löschlauf davor ist dem Lauf der Löschen-Zelle derselben Einstellung in Dauer und Füllgrad am Ende in allen 1 200 Läufen gleich (`tests/test_claims.py`).
* **Kontrolle gegen die Rohdaten:** Die Bestätigungsmessung vor dem Bau hat dieselben 6 600 Zellenläufe gerechnet (mit dem Messbaustein, nicht mit `ts_lager`). `tests/test_kontrolle_zahlen.py` vergleicht sie Lauf für Lauf
  mit `precomputed.json` (Unterschied höchstens 1e-9) und rechnet F1 bis F6 aus den Rohdaten neu; die Rohdaten liegen nicht in diesem Repo, ohne sie wird übersprungen.
* **Draufsicht:** Sie ist die Kern-Vorlage, zur Laufzeit um die Stapelhöhen (je dunkler, desto höher), den Kran beim Umstapeln und die beiden beteiligten Stapel ergänzt (`lag_szene.py`); `tk_szene.py` und
  `tk_draufsicht.html` bleiben unverändert. Das Zeichenskript wird mit Node abgespielt (ohne Node übersprungen).
* **Zweite Umsetzung und Verklemmungssuche:** Der Baustein des Lagers wurde vor dem Bau von einer zweiten, nur nach der Beschreibung gebauten Umsetzung nachgerechnet und gezielt auf Verklemmungen abgesucht
  (Ergebnisberichte außerhalb dieses Repos; bis auf die Zahl der Suchläufe in den Grenzen steht keine ihrer Zahlen hier, und die Tests wiederholen sie nicht). Beide Umsetzungen sind KI-gestützt
  entstanden, vom selben Modell: unabhängig im Vorgehen, nicht im Urheber.
* **Oberfläche:** AppTest (Knöpfe, Auswahlen, Adresszeile, Betriebswechsel, Folgeschiff), Presets, Layout, Urteils-Texte als reine Funktionen.

## Tests

**273 Tests** (`pytest tests/`): Orakel, Auswertung, vorgerechnete Werte, Urteile, Kontrolle gegen die Rohdaten, Seite (AppTest), Layout, Presets, Fußzeile, Draufsicht, Kernkopie
(Prüfsummen, `tests/kern_pruefsummen.json`) und die Kerntests. Die Läufe der Seite rechnen live. Die Aussagen dieser README und der Seite sind in `tests/test_claims.py` und `tests/test_verdicts.py`
festgehalten, aber nicht jede einzelne Zahl: Die Tabelle nennt, welcher Test welche Zahl oder Aussage prüft, und welche Zahlen nur aus einer Messung stammen, die dieses Repo nicht wiederholt.
„Geprüft“ heißt hier: Die Zahl steht in `precomputed.json` (oder folgt daraus) und der Test rechnet sie neu und vergleicht sie mit dem Text; bei den Texten der Seite vergleicht er die Seite im AppTest.

| Zahl oder Aussage | Test |
|---|---|
| Raster: 132 Einstellungen × 50 Zufalls-Seeds = 6 600 Zellenläufe; 24 Folgeschiff-Zellen mit Löschlauf davor (1 200 Läufe, 7 800 Simulationen) | `test_raster`, `test_loeschlauf_im_folgeschiff_ist_der_der_loeschen_zelle` |
| Anlage: 400 Stapel, 9 600 Plätze, 500 Container, Auftragsfenster W = 4, „deutlich“ = 2 % und 2 Standardfehler | `test_anlage_konstanten` |
| Brückengrenze 39,6 (Zufalls-Seeds 8000 bis 8049) und 39,7 (Zufalls-Seeds 9000 bis 9049) | `test_brueckengrenze` |
| F1, F2, F3: Verlust, Wachstum mit dem Füllgrad, Anteil des Umstapelns | `test_f1_volles_lager_kostet_umschlag`, `test_f2_verlust_waechst_mit_dem_fuellgrad`, `test_f3_verlust_kommt_vom_umstapeln` |
| F4: Abweichung beim Löschen, 5 von 6 Einstellungen, die Ausnahme ATT mit 3 Fahrzeugen je Brücke bei φ0 0,7 | `test_f4_loeschen` |
| Anteil des Kerns an der Brückengrenze, Rangfolge der Abweichung, die beiden Einstellungen, in denen „flach“ höchstens 1 Pp kostet (Deutung, nicht isoliert) | `test_f4_deckeneffekt_kern_nahe_an_der_brueckengrenze` |
| F5(a), F5(b): Folgeschiff, Füllgrade vor dem zweiten Schiff, „nur 2 von 6“ | `test_f5_folgeschiff` |
| F4 gilt mit 5 von 6 als erfüllt, nur F5(b) ist verfehlt | `test_f4_wird_nirgends_als_verfehlt_bezeichnet`, `test_verfehlt_nennt_jede_verfehlte_aussage` |
| E1 bis E3, ihre Umschlagsänderungen und die Zahl der Container bei E3 | `test_empfindlichkeit`, `test_containerzahl_e3_nach_dem_baustein` |
| Umstapelungen je Auftrag, Zeit je Umstapelung, exakter Wert aus Anfangs- und Endzustand, Plausibilitätsband | `test_umstapelungen_zeit_exakt_und_auslastung` |
| Auslastung des Krans (62 bis 63 %, je Einstellung 58 bis 66 %, skaliert 65 bis 66 %) | `test_auslastung_je_einstellung_und_mit_umschlag_skaliert` |
| F6: kein Stillstand, längster Lauf 30,3 h | `test_f6_kein_stillstand` |
| Die Tabellen „verfehlte Erwartungen“ und „Ehrliche Grenzen“ stehen wortgleich in README und Seite | `test_verfehlte_erwartungen_stehen_auf_seite_und_in_readme`, `test_grenzen_stehen_wort_fuer_wort_auf_seite_und_in_readme` |
| Gepaarte Zufallszahlen, die drei nicht gepaarten Vergleiche, der Prüfer | `test_aussagen_ueber_den_zufall_gepaart_und_pruefer`, `test_aussagen_ueber_den_kern_und_den_pruefer` |
| Wie der Kern die Container beschreibt: frei zugänglich, nichts liegt über ihnen | `test_frei_zugaenglich_beschreibt_den_kern` |
| Zufalls-Seeds der Vormessung und der Demo | `test_seeds_der_vormessung_und_der_demo` |
| Der Zuschlag von 20 % auf die Fahrzeit der Fahrzeuge im PDF-Hinweis | `test_pdf_hinweis_nennt_den_zuschlag_der_fahrzeuge` |
| Jedes Paar der Seite bekommt genau eine der Aussagen „deutlich“, „klein, aber klar“ (mindestens 3 Standardfehler) oder „nicht erkennbar“; jede Vorlage (Preset) zeigt die Aussage, die die Regel ergibt | `test_paar`, `test_jedes_paar_der_seite_bekommt_genau_eine_der_drei_aussagen`, `test_jedes_preset_zeigt_genau_eine_vergleichsaussage_nach_der_regel` |
| Die Zählung ohne Auftragsfenster (Nebenmessung) steht als Zählung, nicht als Regel auf der Seite | `test_ohne_fenster_nebenmessung_steht_als_zaehlung_und_nicht_als_regel` |
| 2 835 Läufe der gezielten Suche vor dem Bau | `test_suchlaeufe_stehen_in_ergebnis_s2` (nur mit dem Ergebnisbericht neben dem Demo-Ordner, sonst übersprungen) |
| Rechenzeit 596 s (rund 10 Minuten mit 12 Prozessen); 81, 87 und 93 % Auslastung im Überschlag der Vormessung; die Nebenmessungen zu E1 (95 und 80 % in derselben Bay) und E3 (25,7 / 20,8 / 23,9 %, 63 %) | Messung dieser README, nicht im Test (für den Überschlag und die Nebenmessungen prüft der Test nur, dass Text und Konstante übereinstimmen: `test_auslastung_ueberschlag_ist_eine_konstante`, `test_empfindlichkeit`) |

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `lag_constants.py` | Regler, Raster, Presets, Farben |
| `lag_evaluation.py` | Einzellauf, Kennzahlen, vorgerechnete Werte, Zahlenformate |
| `lag_urteile.py` | Die Aussagen F1 bis F6, die Urteils-Texte der Seite, die Tabellen der Grenzen und der verfehlten Erwartungen |
| `lag_visualization.py` | Plotly-Abbildungen |
| `lag_presets.py` | Permalink, Schnellstart, Zufalls-Seed |
| `lag_szene.py` | Draufsicht mit Stapelhöhen: Ergänzung der Kern-Vorlage |
| `lag_pdf_export.py`, `lag_layout.py` | PDF-Bericht, fester Kopf |
| `ts_lager.py`, `ts_lager_maass.py`, `ts_lager_pruefer.py` | Der Baustein des Lagers (Unterklasse des Terminals), seine Kennzahlen und sein Protokollprüfer |
| `ts_takt.py`, `ts_sim.py` | Ereignisschleife (SimPy) und Abläufe |
| `tk_zufall.py`, `tk_anlage.py`, `tk_regeln.py` | Zufall, Anlage und Containerdaten, Schnittstelle der Regeln |
| `tk_protokoll.py`, `tk_masse.py`, `tk_pruefer.py` | Ablaufprotokoll, Maße, Prüfer |
| `tk_szene.py`, `tk_draufsicht.html` | Draufsicht: Protokoll → Zeitleisten, Zeichnen im Browser |
| `modul_frisch.py` | Neu laden nach einem Update |
| `precomputed.json`, `generate_precomputed.py` | Vorgerechnete Läufe (132 Einstellungen × 50 Zufalls-Seeds) |
| `tools/kern_abgleich.py` | Kopie des Kerns mit der Quelle vergleichen (nur dort, wo die Quelle liegt) |
| `tests/` | siehe Tests |

Die `tk_`- und `ts_`-Dateien (außer `ts_lager*.py`) und die `test_kern_*`-Tests sind unveränderte Kopien aus der gemeinsamen Quelle der Reihe (`tests/test_kern_kopie.py`).

## Bewusst nicht umgesetzt

Lager über mehrere Tage (zwischen den Schiffen vergeht keine Zeit), Lkw und Landseite, ein beobachteter Anfangsbestand, ein Stauplan oder Wissen um den Abholzeitpunkt, Vorab-Auslagern und Freiheit in der
Ladefolge zusammen mit dem Lager, andere Umstapelziele als der nächste freie Stapel (außer E1), Auftragsfenster ohne Begrenzung, mehrere Annahmen zugleich ändern.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Die Werte neu vorrechnen (rund 10 Minuten mit 12 Prozessen, gemessen beim Bau: 596 s; hängt vom Rechner ab): `python generate_precomputed.py 12`.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, SimPy, NumPy, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
