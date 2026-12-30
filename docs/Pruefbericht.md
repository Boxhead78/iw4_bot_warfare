# IW4x Bot Warfare – Prüfbericht vom 19. Dezember 2026

**Installiert und für die Rotation freigegeben sind 85 Karten mit je elf Modi.** Zu den 61 bisherigen Karten kommen 24 Portierungen hinzu. Der normale Einstieg bleibt `Start-Server.ps1`. Das klassische Shipment ist wieder in der Auswahl. Global Thermonuclear War hat auf allen Karten die zusätzliche Funktionsprüfung bestanden.

| Was geprüft wurde | Ergebnis | Daten |
|---|---|---|
| Erste vollständige Serie | 935 Kombinationen, 1.508 Runden, 935 Wechsel auf die Folgekarte | [Einzelpartien](validation/initial.csv) |
| Kontrollierte Missionsaufgaben | 765 Prüfungen, 1.268 Runden, zusätzlich alle 507 HQ-Standorte | [Aufgaben](validation/drills.csv) und [Freigabematrix](validation/matches.csv) |
| Zweite Serie | 100 Partien, 154 Runden, alle 85 Karten und alle elf Modi | [Stichprobe](validation/sample.csv) |
| Neue Wegpunkte | 13.863 von 13.863 Zielen erreicht, davon 13.813 gleich beim ersten Anlauf | [Laufversuche](validation/waypoints.csv) |
| Balance | 64 Paare mit je 18 Bots, 128 Partien auf acht Referenzkarten | [Vergleich](validation/balance.csv) |
| Startskript | 1.400 Rotationsvorschauen, zwei PowerShell-Versionen und echter LAN-Start mit dem ausgelieferten Paket | [Vorschauen](validation/previews.csv) |
| Stabilität | 45 min 54 s bei normaler Geschwindigkeit, 18 Bots, 20 Runden und zwölf Kartenwechsel | [Dauertest](validation/soak.csv) |

**Wichtig für die Einordnung** ist der zeitliche Ablauf. Die erste Serie lief während der Entwicklung. Die Tabelle enthält pro Kombination einen abgeschlossenen Lauf nach eventuellen Reparaturen. Der zweite Durchgang umfasst wie vereinbart 100 Partien mit 98 verschiedenen Kombinationen. Zwei Kombinationen wurden nach Überarbeitungen erneut gespielt. Die letzten vier Wegpunktkorrekturen erhielten eigene Laufprüfungen. Die 935 Kombinationen wurden somit über mehrere Entwicklungsstände geprüft. Ein vollständiger zweiter Durchgang mit dem endgültigen Paket fand nicht statt.

Die ersten Serverläufe erfassten den Kamerazustand und das Entfernen verzögerter Ergebnisanzeigen. Spätere Bildprüfungen im isolierten Client umfassen normale und finale Killcams, verschiedene Waffen sowie den Angriff eines Schäferhunds. Der [Nachtrag zur Waffenanzeige](#acht-weitere-scharfschützengewehre-und-die-waffenanzeige) beschreibt einen dabei behobenen Fehler. Diese Stichproben decken nicht jede Kombination aus Spielmodus und Kamera ab. Die Gleichwertigkeit mit handgesetzten Routen lässt sich durch Laufversuche und Taktikdaten nur teilweise beurteilen.

## Nachtrag zum Wechsel von Underground auf U-Turn

Beim Wechsel von Sprengkommando zu One-Flag CTF liefen beide Prozesse weiter. Zwischen dem Ladebildschirm und der eigentlichen Kartendatei von U-Turn vergingen auf dem Server 32,345 Sekunden. Der Client wechselte nach 19,817 Sekunden ins Menü. Beim erneuten Beitritt lud er dieselbe Karte erfolgreich. Das spricht für eine Zeitüberschreitung während des Wechsels. Der Wortlaut der Fehlermeldung wurde nicht protokolliert.

IW4x berechnet beim Erstellen der Kartenwechsel-Nachricht eine [Prüfsumme der lokalen Kartendateien](https://github.com/iw4x/iw4x-client/blob/main/src/Components/Modules/Maps.cpp#L617-L644). Der [LAN-Vergleich](validation/port_rotation.csv) zeigt, wie stark die gelesene Datenmenge mit den belegten Plätzen ansteigt. Mit zwölf Bots las der Server beim Wechsel auf die 392,67 MB große Karte 5.198,12 MB. Nach der Korrektur waren es 481,25 MB. Die Zeit vom Beginn der Rotation bis zum Einlesen der Wegpunkte sank von 30,075 auf 4,933 Sekunden. Die Messung erfasst Leseanforderungen des Prozesses einschließlich zwischengespeicherter Daten. Sie misst weder die Auslastung des Laufwerks noch die Ladezeit auf einem entfernten Client.

Die neue `Start-Server.ps1` markiert Übergänge zu Portierungen einschließlich des Rücksprungs zur ersten Karte. Die Bots bleiben bis zum Ende der Ergebnisliste erhalten. Erst am tatsächlichen Kartenwechsel gibt Bot Warfare seine eigenen simulierten Verbindungen frei. Bei fester Belegung kamen alle zwölf Bots wieder. Bei automatischer Belegung wechselte der Server von 16 Bots auf Underground zu acht auf U-Turn. In einem Kontrolllauf blieb von zwölf synthetischen Verbindungen eine von der Freigabe ausgenommen. Der Wechsel dauerte 6,972 Sekunden. Ein echter Netzwerkclient war in diesem Kontrolllauf nicht verbunden.

Der Start über die neue `Start-Server.ps1` auf einer privaten Kopie benutzte die reguläre Moddatei ohne die zusätzlichen Testskripte. Die Rotation war auf das betroffene Kartenpaar begrenzt. Der Server startete eine gemeinsame Wiederholung für die 16 Bots auf Underground. Der anschließende Wechsel auf U-Turn dauerte 4,835 Sekunden. Acht Bots traten dort bei.

Nach dem Einspielen stimmten alle 245 Dateien mit dem aktualisierten Installationsplan überein. Das Serverpaket und die Startdatei waren bytegleich mit den getesteten Dateien. Die installierte Fassung bestand 400 zusätzliche Rotationsvorschauen in Windows PowerShell 5.1 und PowerShell 7 mit und ohne GTNW. Alle vier Gruppen erfassten sämtliche 85 Karten. Auf einer getrennten Kopie ließen sich die drei geänderten Dateien erfolgreich zurücksetzen und erneut einspielen.

Die Änderung greift beim nächsten Start über das Startskript. Sie gilt für die dort erzeugte Rotation. Ein manueller Kartenwechsel außerhalb der Rotation kann weiterhin länger dauern.

## Start und Installation

In der PowerShell im Serverordner startet der erste Befehl eine normale Partie. Die weiteren Zeilen sind voneinander unabhängige Optionen.

```powershell
.\Start-Server.ps1
.\Start-Server.ps1 -Preview
.\Start-Server.ps1 -FirstMap mp_creek -FirstMode dom
.\Start-Server.ps1 -FirstMap mp_shipment -FirstMode dm
.\Start-Server.ps1 -DisableGtnw
```

- Der Starter liest [die Freigabeliste](https://github.com/Boxhead78/iw4_bot_warfare/blob/codex/human-like-ai-map-expansion/server/bw_maps.csv) lokal aus `userraw\bw_maps.csv` und berücksichtigt vorhandene Spieldateien und Wege. Er prüft die vollständige Kartenkennung. Die Varianten von Shipment sind getrennte Einträge.
- Die ersten Rotationstests verwendeten noch eine zufällige Teilauswahl je Start mit einem Limit von 800 Zeichen. Die neue [Rotation mit vollständigem Pool](#kartenpool-und-spiellobby) ersetzt diese Begrenzung. Die 1.400 Vorschauen enthielten jeweils mindestens 25 Karten. [Alle 24 neuen Karten](validation/launch.csv) ließen sich nach der Installation in beiden PowerShell-Versionen einzeln als erste Karte vorgeben. Innerhalb einer Liste wiederholt sich keine Karte. Modi mit bisher wenigen Einsätzen werden bevorzugt, direkte Moduswiederholungen vermieden. `-Preview` erzeugt eine eigene Vorschau ohne Schreibvorgänge.
- `-console` bleibt enthalten. Die beiden Modusvariablen werden vor dem ersten `map_rotate` gesetzt. Die lokale BAT-Datei liefert die Startwerte. Serverkonfiguration, private Einstellungen und Namenliste bleiben außerhalb von Git. Bei einem regulären Start wird weiterhin eine zufällige halbe Namensliste ohne Dubletten erstellt.
- Die ergänzende [Konfiguration](https://github.com/Boxhead78/iw4_bot_warfare/blob/codex/human-like-ai-map-expansion/server/bw_settings.cfg) aktiviert die neue Final Killcam, die Chance für einen Serien-Spezialisten und den zusätzlichen FFA-Spawnschutz. `-DisableGtnw` entfernt nur den Zonenmodus. Die als Killstreak erspielte Nuke bleibt unabhängig davon verfügbar.
- Nach der Installation stimmen alle 245 verwalteten Dateien mit dem Plan überein. Pro Installation sind 96 Kartendateien, 24 Routen und ein Modpaket enthalten. Der Server erhält drei weitere Dateien. Die 61 aktiven bisherigen Routen sind in beiden Installationen bytegenau erhalten. Für 16 neue Karten gab es pro Installation schon lose Wegpunktdateien. Sie liegen in der Sicherung.
- Die 17 aktiven Skripte und die 24 lokal erzeugten Kartenanpassungen stimmen auf Client und Server überein. Das separate alte Skript im Serverpaket bleibt erhalten und ist nicht der aktive Einstieg. Die Produktionspakete enthalten keine Teststeuerung. Die Dateiprüfung bestätigte auch, dass mit den drei Messskripten wieder exakt der getestete Skriptbestand entsteht.
- Der echte Probelauf in der isolierten Kopie nutzte das ausgelieferte Paket und den Starter mit privaten LAN-Einstellungen. Zwölf Bots spielten Creek in Herrschaft, 1.023 Wegpunkte wurden geladen, die Folgekarte war Seatown in Frei für alle. Die Wiederholung startete und endete genau einmal. Auf dem installierten Server wurde der Starter unter Windows PowerShell 5.1 und PowerShell 7 per Vorschau geprüft. Es wurde kein öffentlicher Server gestartet.

## Welche Karten hinzugekommen sind

| Ursprung | Karten und Kennungen |
|---|---|
| Call of Duty 2 | Toujane `mp_toujane_v2`, Matmata `mp_matmata_new` |
| Call of Duty 4 | Creek `mp_creek`, Backlot Winter `mp_backlot_snow`, Shipment Winter `mp_shipment_snow`, Vacant Winter `mp_vac_2_snow` |
| World at War | Castle `mp_waw_castle` |
| Black Ops | Summit `mp_summit` |
| Black Ops II | Carrier `mp_bo2carrier`, Rush `mp_bo2paintball`, Plaza `mp_bo2plaza`, Hijacked `mp_box_hjacked`, Yemen `mp_bo2yemen`, Frost `mp_ad_bo2frost` |
| Modern Warfare 3 | Bakaara `mp_bakaara`, Bakaara Winter `mp_winter_bakaara`, Seatown Winter `mp_seatown_snow` |
| Modern Warfare 3, Face Off | Aground `mp_aground_ss`, U-Turn `mp_burn_ss`, Erosion `mp_courtyard_ss`, Intersection `mp_crosswalk_ss`, Getaway `mp_hillside_ss`, Lookout `mp_restrepo_ss`, Vortex `mp_six_ss` |

Alle neun Karten der ersten Priorität sind enthalten. Die geprüften Dateiversionen und Bezugsseiten stehen im [Katalog](https://github.com/Boxhead78/iw4_bot_warfare/blob/codex/human-like-ai-map-expansion/tools/ports.json). Quellen waren das [IW4x-Archiv](https://emosewaj.eu/downloads/usermaps/), [CoD Utility](http://codutility.france.free.fr/store/IW4x_custom_maps.html) und der [CoD-Store](https://sites.google.com/view/cod-store/dlc/iw4x/custom-maps).

Die erste Plaza-Version brachte den Server bei CTF zum Absturz. Installiert ist die separat geprüfte Alternative aus dem CoD-Store. Sie bestand 18 zusätzliche Belastungs- und Funktionsläufe, darunter neun CTF-Prüfungen. Bei Frost waren ungültige Verweise zu ersetzen. Matmata erhielt fehlende Modusdaten. Die Wintervariante von Bakaara wurde ohne den sachfremden Audiotitel installiert. Varianten mit bekannten Vorbehalten wurden nur mit der geprüften Dateiversion freigegeben.

**Außerhalb der Rotation** blieben Aquarium, Splash, Micro, Nuk3town, The Pines, Greenband, Bio Lab, Overload und FallenX. Bei [DutyMapper](https://dutymapper.com/iw4x) erforderte der Download eine Anmeldung. Für Raid, Standoff und Slums fand sich bei der Recherche keine frei zugängliche, belastbar prüfbare IW4x-Version. Die Freigabe betrifft ausschließlich die Dateien im Katalog.

## KI im Gefecht

Die Analyse des vorhandenen KI-Protokolls umfasste einen Ausschnitt mit 432.846 Einträgen und 83 Rundenstarts auf 32 Karten in zehn Modi. Häufige kurze Rückwechsel, falsche Korrekturen bei Sichtverlust, Kletterabbrüche und sehr lange Deckungsaufenthalte wurden anhand von Spielereignissen untersucht. Die ursprüngliche Protokolldatei bleibt lokal erhalten.

### Sehen, hören und schießen

- Beim Anvisieren wird das Sichtfeld enger. Sichtprüfung, Deckung, Waffenoptik, Rauch und Blickrichtung beeinflussen die Erkennung. Die Wärmebildoptik benötigt einen passenden Blick durch das Visier und eine freie Sichtlinie zur Umgebung.
- Nach Sichtverlust bleiben die letzte Beobachtung, geschätzte Bewegung und ein wachsender Fehler. Die Schusskorrektur hinter Deckung greift auf die eigene Schussrichtung und die geschätzte Entfernung zurück. Auch nach einem verdeckten Abschuss erfolgt kein neuer Blick auf die aktuelle Gegnerposition.
- Ein Hitmarker darf ein kurzes Nachsetzen auslösen. Dafür muss ein gültiger Kugeltreffer vorliegen. Das Trefferfeedback liefert keine gegnerischen Knochenkoordinaten. Das Feuer nach Sichtverlust bleibt zeitlich begrenzt.
- Schritte, Schussrichtungen, Einschläge, Herzschlagsensor, UAV und Hinweise von Mitspielern liefern unterschiedlich verlässliche Informationen. Es gibt eine Reaktionsverzögerung zwischen Wahrnehmung und Bewegung. Ein hörbarer Schuss kann auch ohne funktionierendes Radar einen Hinweis geben. Schalldämpfer, leise Schritte, Verstärker, Wände und Eigenlärm beeinflussen die jeweilige Wahrnehmung.
- Die Bots können Geräusche am Bombenkoffer, den Beginn eines Entschärfungsversuchs sowie die abgeschlossene Platzierung wahrnehmen. Nachladegeräusche werden ebenfalls verarbeitet. Die Gegner erhalten dabei keinen laufenden Fortschrittswert. Ein kurzer Antäuschversuch kann daher eine Reaktion auslösen. Die Geräusche werden aus Spielereignissen modelliert. Es findet keine Analyse der Audioausgabe statt.
- Bei plausiblen Hinweisen sind kurze, gestreute Salven auf eine vermutete Position hinter Deckung oder im Rauch möglich. Waffenart, Materialdurchgang, Munition und Mitspieler in der Schusslinie begrenzen das Risiko. Ein tatsächlicher Treffer kann die Vermutung bestätigen. Ein neues sichtbares Ziel, Nachladen oder eine Blendung kann die Salve beenden.
- Zielwechsel berücksichtigen den bisherigen Fokus. Individuelle Schussprofile, Rückstoßkorrektur, Vorhalt und Nachziehen bleiben an Waffe und Persönlichkeit gekoppelt. Eine Blendung unterbricht das Feuer und die bisherige Verfolgung.

**Messungen** aus den [Wahrnehmungstests](validation/perception.csv) zeigen das Verhalten auch in echten Kämpfen. In sechs Gefechten mit 16 Bots gab es 491 Entscheidungen zum Nachfeuern und 203 verdeckte Trefferbestätigungen. Unabhängig davon führten die Bots 16 Salven ausschließlich auf Verdacht aus, davon zwei im Rauch. Bei 120 Schüssen ergaben sich zwei Treffer. Keine gemessene Verlängerung durch einen Marker überschritt das Zeitbudget.

In sechs kontrollierten Bombentests wurden 18 Interaktionen kurz angetäuscht und alle wieder losgelassen. In 15 Fällen registrierte der Server innerhalb von 500 ms ein passendes Geräusch. In 13 Fällen hörte es mindestens ein Gegner. Über alle Aktionen dieser Versuche, einschließlich der regulären Platzierungen, lagen die Hörverzögerungen zwischen 139 und 376 ms. In zehn freien Bombenpartien wurden nur zwei entsprechende Hörerereignisse protokolliert. Die Reaktion tritt also nicht automatisch über die ganze Karte auf.

### Entscheidungen, Bewegung und Ausrüstung

- Bestehende Klassen und Persönlichkeiten wirken sich auf Laufstil, Deckungswahl, Risikobereitschaft, Zielbindung, Rollen und die Entscheidung zum Nachsetzen aus. Wiederholte erfolglose Vorstöße ändern die Vorgehensweise innerhalb der Partie.
- Bots mit wenig Gesundheit lösen sich eher aus ungünstigem Kontakt. Beim seitlichen Hervorschauen prüfen sie Platz, Boden und belegte Wege. Beim Nachladen und bei wechselnden Gefahren geben sie ungeeignete Positionen wieder frei.
- Die Wegsuche berücksichtigt mehrere Einstiege in das Wegenetz, den bisherigen Weg, bekannte Gefahren und den Laufstil. Ein räumlicher Index beschleunigt die Suche auf großen Karten. Die KI prüft kurze Abkürzungen auf tatsächliche Begehbarkeit und bremst an gefährlichen Kanten.
- Beim Feststecken folgen kurze Befreiungsversuche und eine Neubewertung des Weges. Fehlerhafte Richtungen werden zeitweise gemieden. Klettererfolg wird auch erkannt, wenn die Figur das Hindernis während einer Drehung bereits überwunden hat. Leiterabstiege, Einbahnabsprünge, enge Treppen und wiederholte Glasversuche erhielten eigene Korrekturen.
- Träger können beim Laufen weiter feuern. Ein entfernter Gegner unterbricht die Route seltener. Bei unmittelbarer Gefahr, niedriger Gesundheit oder einem blockierten Weg kann der Bot weiterhin stoppen.
- Deckung vor Luftangriffen ist zeitlich begrenzt. Luftabwehr und Missionsrollen bleiben verfügbar. Luftschläge und Versorgungsabwürfe verwenden bekannte Kontakte oder geeignete Geländestellen. Geschütze werden bei ausbleibendem Kontakt oder akutem Missionsbedarf verlassen. Solange ein Bot am Geschütz sitzt, plant er keinen Laufweg.
- Bei C4 entscheiden beobachtete Kontakte und Sicherheitsabstände. Das Schildverhalten wertet Trefferfeedback aus. Eine fehlerhafte Granatendistanz wurde korrigiert. Die vorhandenen Spezialklassen, Nahkampf-, Messer-, Sprung- und Hinlegeaktionen bleiben Teil des Systems. Für einzelne Ausrüstungsarten liegt kein gesonderter Wirksamkeitsvergleich vor.

### Serien und Tactical Nuke

Die [Lobby-Balance](Classic_release.md#lobby-balance) ist in der
Serverergänzung für `bots_skill 9` aktiviert. Sie begrenzt die Anzahl sehr
starker Bots und setzt `bots_streak_chance` auf 40. Das ist die Chance
auf einen Spitzenplatz im Kader. Ob ein Bot eine Serie verdient und
einsetzt, entscheidet der Spielverlauf.

Im isolierten IW4x-Server prüfte `tools/validation/balance.gsc` 720
Kaderkombinationen sowie Grenzwerte für Spielzeit, Leistung und Serien.
Auf Rust übernahm ein Testbot die Rolle eines menschlichen Spielers.
Die Eingabe von 16 direkten Abschüssen und einem Harrier-Abschuss erhöhte
den direkten Zähler um 16. Bei 59 gespielten Sekunden blieb der Wechsel
gesperrt. Ab Sekunde 60 lag die simulierte Leistung über der Schwelle.
Ein Gegner der Stufe 3 starb im Spiel, verließ nach 0,3 Sekunden die
Partie und wurde im selben Team ersetzt. Der neue Bot der Stufe 6
spawnte 2,95 Sekunden nach dem Austritt. Trotz weiter bestehender Führung
gab es bis zum Ende der Aufzeichnung nur diesen einen gezielten Wechsel.

Der Test misst die Spielmechanik. Wie häufig längere Serien und Nukes
in Partien mit menschlichen Spielern vorkommen, bleibt offen.

**Frühere Profilverteilung**

Die ursprüngliche gewichtete Auswahl mit 17 möglichen Würfelergebnissen unter `bots_skill 9` und beide Elitevarianten bleiben bestehen. Pro Partie kann höchstens **ein** geeigneter Elite-Bot den zusätzlichen Platz für eine lange Serie erhalten. Er braucht unter anderem den passenden Rang, eine geeignete Klasse, erlaubte Belohnungen und schwächere Mitspieler in der Lobby. Bei Profil 7 sind die Bedingungen strenger. Eine zufällige Lobby ohne geeigneten Kandidaten bleibt unverändert.

`bots_streak_chance 36` ist die Obergrenze für die Auswahlentscheidung pro Partie. In den 64 Vergleichspartien mit der neuen KI wurde 13-mal ein Spezialist gewählt. Seine geplante Kette besteht aus Harrier, Chopper Gunner oder AC-130 und Tactical Nuke. Die KI wartet auf eine vertretbare Gelegenheit zum Einsatz. Die Regeln des Spiels entscheiden weiterhin über die Freischaltung. Andere Bots können regulär ebenfalls eine Nuke erreichen.

In [48 längeren Versuchen](validation/rewards.csv) wurde die normale Einstellung in 24 Spielen und eine Testeinstellung von 100 in den übrigen 24 verwendet. Bei 36 gab es in fünf der 24 Partien einen Spezialisten. Auf Scrapyard erreichte ein solcher Bot 25 protokollierte Abschüsse in einem Leben und löste die Nuke aus. Bei 100 gab es in 14 Partien einen Spezialisten. Auf Bakaara erreichte ein anderer regulärer Elite-Bot eine Nuke. Auf Rust wurde die Nuke unmittelbar nach einem Versorgungspaket bei null Abschüssen in diesem Leben verfügbar. Dieser Fall zählt getrennt. Das vorhandene Serverprofil erlaubt diese Paketbelohnung. Die 85 kontrollierten GTNW-Zündungen sind ebenfalls kein Nachweis für eine Abschussserie.

**Die Beispiele belegen, dass die Kette funktioniert.** Für eine verlässliche Steigerung der Nuke-Häufigkeit gegenüber dem früheren Stand reicht die Anzahl der seltenen Ereignisse nicht aus.

## Missionsspiel und Platzierung

Die [Freigabematrix](validation/matches.csv) trennt natürliche Kampfhandlungen von angeleiteten Missionsversuchen. Im kontrollierten Versuch laufen die Figuren über die echte Spiellogik und lösen die erforderlichen Interaktionen aus. Andere Kampf- und Strategiefäden sind dafür deaktiviert. Die normale Partie prüft unter anderem Rollen, Bewegung, Wertung, Rundenende und den Übergang zur nächsten Karte.

| Modus | Geprüfte Abläufe und Änderungen |
|---|---|
| Team Deathmatch und Frei für alle | Spawns, erneuter Einstieg, Kampf, Bewegung und Punkte. Auf zwölf besonders dichten FFA-Karten prüft die Auswahl bei nahen Sichtlinien Alternativen für alle Teilnehmer. |
| Herrschaft | Beide Teams können alle drei Flaggen einnehmen und zurückerobern. Der Bot erkennt schneller, wann er den Eroberungsbereich erreicht hat. |
| Hauptquartier | Alle 507 Funkstandorte wurden aktiviert, eingenommen, vom Gegner zerstört und der Wechsel zum Folgepunkt geprüft. Bloßer Zeitablauf zählt nicht als Zerstörung. |
| Suchen und Zerstören | Aufnahme, Verlust, Wiederaufnahme, beide Ziele, Platzierung, Entschärfung und Seitenwechsel. Verteidiger reagieren auf plausible Sicht- und Geräuschhinweise. |
| Sabotage | Beide Teams dürfen die lose Bombe verfolgen. Die Reservierung gilt pro Team. Der Träger wird abgesichert, die Gegenseite teilt Entschärfung und Deckung auf. |
| Sprengkommando | Beide Bombenplätze, Entschärfen, erneutes Platzieren und Zerstören. Die KI teilt Aufgaben zwischen A und B auf. Überzählige dritte Ziele der betroffenen Ports wurden entfernt. |
| Arena | Erreichbare neutrale Zone, Rollen, Eroberung, Sieg und Seitenwechsel. Ungünstige automatische Ausweichpositionen wurden durch gemessene Plätze ersetzt. |
| Capture the Flag und One-Flag CTF | Aufnahme, Verlust, Rückholung, Rückgabe und Wertung. Begleiter laufen seitlich versetzt. Bei fehlender eigener Flagge wartet der Träger in der Nähe der Basis in Deckung und reagiert auf die Rückgabe. |
| Global Thermonuclear War | Kontrolle, Wechsel der Kontrolle und Auslösung auf 85 von 85 Karten. Die KI nutzt die sichtbare Besitz- und Gefahrenanzeige, Erreichbarkeit, Gesundheit und die Aufgaben der eigenen Teammitglieder. |

**Was sich in freien Partien zeigte.** Im [Vergleich von Entwicklungsständen](validation/objectives.csv) stieg der Zeitanteil mit kontrollierter GTNW-Zone in je 24 Partien von 41,2 auf 43,9 Prozent. Die Zahl der begonnenen Eroberungsversuche stieg von 171 auf 234. In jeweils zehn kurzen Partien je Stand und Modus gab es nach der Überarbeitung bei CTF in zwei statt einer Partie eine erfolgreiche Lieferung, bei One-Flag in sechs statt fünf. Sabotage stieg von sechs auf sieben Platzierungen und Suchen und Zerstören von neun auf elf. Entschärfungen gingen von zwei auf eine beziehungsweise von fünf auf vier zurück. Gerade beim klassischen CTF bleiben abgeschlossene Läufe in kurzen Spielen selten.

### Startpunkte und faire Wege

- Die [Prüfung der Spawnpunkte](validation/spawns.csv) umfasste 17.301 unterschiedliche Positionen. 17.258 bestanden sofort. Neun vermeintliche Fehlstarts waren reguläre vertikale Abstiege. 34 blockierte oder gefährliche Positionen auf 16 Karten wurden korrigiert. Die 239 Nachprüfungen verliefen ohne verbleibenden Ausgangsfehler.
- Bei 83.605 untersuchten gegnerischen Startpaaren gab es nach den Korrekturen keine direkte freie Sicht auf Kopf oder Körper im geprüften Startmoment. Der Wert sagt nichts über die Sichtlinie nach den ersten Schritten aus.
- In den [48 FFA-Vergleichen](validation/ffa.csv) gingen nahe sichtbare Gegner bei Wiedereinstiegen von 485 aus 2.579 auf 79 aus 2.413 zurück, also von 18,8 auf 3,3 Prozent. Tode innerhalb von vier Sekunden nach dem Wiedereinstieg sanken von 22,9 auf 18,0 Prozent. In großen 18er-FFA-Lobbys bleibt die Gefahr früher Tode höher.
- Bei [31 gezielt korrigierten Zonen](validation/approach.csv) in Arena und GTNW fiel der Median der absoluten Differenz beider Team-Laufzeiten von 9,7 auf 1,0 Sekunden. Die Messung betrachtet 547 Ankünfte vor und 722 nach der Anpassung. Auf Pipeline in Arena sank die Differenz von 26,7 auf 0,4 Sekunden. Die beiden Storm-Varianten und Bog erhielten zusätzlich erreichbare GTNW-Zonen.

## Wegpunkte und Grenzen der Abdeckung

Die [acht handgebauten Referenzen](validation/reference.csv) Highrise, Terminal, Rust, Dome, Broadcast, Derail, Hardhat und Invasion umfassen 2.955 Punkte und 462 Haltepositionen. Die ursprünglichen Netze der neun Karten erster Priorität hatten zusammen 2.655 Punkte, fast ausschließlich Lauf- und Kletterpunkte.

Für die neuen Netze wurden Bodenhöhen, Durchgänge, Kopffreiheit, Absturzkanten, Sichtwinkel und Deckung überprüft. Die [24 Netze](validation/waypoints.csv) umfassen 37.956 gerichtete Verbindungen. Darin liegen unter anderem 2.279 Haltepositionen, 2.874 Duckpositionen, 88 Liegepositionen, 57 Kletterpunkte und zehn gezielte Sprunganweisungen. Dazu kommen 580 Claymore-, 257 Granaten-, 91 Granatwerfer- und 53 Javelin-Positionen. Haltepositionen können sich mit Haltungstypen überschneiden.

Alle neuen Netze sind in beiden Richtungen zusammenhängend. Jeder Zielpunkt wurde einem Bot im Spiel zugewiesen. Die größte zulässige Ankunftsdistanz lag bei 52 Spieleinheiten. Die 50 zunächst verfehlten Ziele wurden je dreimal wiederholt. 147 der 150 Versuche gelangen und jeder Punkt wurde mindestens einmal erreicht. Es gab in den gewerteten Läufen einen Nahkampftod auf U-Turn, keinen Sturz- oder Gefahrenzonentod. Von den Verbindungen wurden 25.942 unterschiedliche Richtungen nach strenger Start- und Endpunktprüfung in diesen Läufen direkt gemessen. Weitere gezielte Passagen wurden separat geprüft. Es gibt keinen Einzelnachweis für jede Richtung oder jeden theoretisch erreichbaren Winkel.

Besonders nachgearbeitet wurden der Bachhang auf Creek, der Hang auf Lookout, die Leitern und Stufen auf Yemen, die Klippe auf Summit, die Ränder auf Aground und die Wintervarianten von Shipment und Vacant. Für einzelne ältere Karten gelten eng begrenzte Korrekturen beim Laden. Dazu gehören die Sabotage-Zufahrt auf Sub Base, die Böschung auf Overgrown, der Zugang auf Estate und die Punkte hinter der Reling auf Wet Work. Die alten Dateien selbst bleiben unverändert.

## Balance mit 18 Bots

Der [Paarvergleich](validation/balance_matches.csv) umfasst je vier Wiederholungen von 16 Karten-Modus-Paaren mit identischen Spieleinstellungen. Darunter sind 32 Paare im Team Deathmatch sowie je 16 in Herrschaft und Frei für alle. Die Teams und Waffen wurden normal ausgelost. Dieselbe Konfiguration bedeutet daher keine identische Botbesetzung. Die Messung zwischen dem ursprünglichen Stand und einem späten Entwicklungsstand lief bei dreifacher Spielgeschwindigkeit. Spätere Änderungen betrafen insbesondere Geschütze, einzelne Routen und die Wiederholung von Explosionen nach dem Tod des Bombenlegers.

| Kennzahl | Vorher | Nachher |
|---|---:|---:|
| Abschüsse pro Spielminute, alle Bots | 41,55 | 42,71 |
| Tode pro Spielminute, alle Bots | 43,80 | 44,86 |
| Trefferanteil der Schussereignisse | 17,49 % | 18,95 % |
| Kopftrefferanteil an Abschüssen | 26,09 % | 25,93 % |
| Median von Zielwechsel bis Schussentscheidung | 300 ms | 300 ms |
| Unmittelbare Zielwechsel pro Minute | 80,64 | 68,31 |
| Rückwechsel zum vorherigen Ziel in höchstens 250 ms | 15,47 % | 9,35 % |
| Erfasste Klettererfolge pro begonnenem Versuch | 36,14 % | 51,74 % |
| Zeitüberschreitungen beim Ausrichten vor einem Hindernis | 25,37 % | 17,67 % |
| Gesamtweg pro Spielminute in Spieleinheiten | 102.425 | 102.109 |
| Tode in den ersten vier Sekunden pro Spawn | 17,99 % | 16,57 % |
| Eroberungen pro Minute in Herrschaft | 1,79 | 1,82 |
| Längste gemeldete Flucht vor einem Luftangriff | 87,75 s | 9,75 s |

Der Zähler für Abschüsse schließt Selbsttötungen aus. Der Trefferzähler erfasst pro Schussereignis höchstens einen zugeordneten Kugeltreffer innerhalb von 100 ms. Der Reaktionswert misst den ersten nicht blinden Schussentschluss zum ausgewählten Spieler innerhalb von drei Sekunden. Er bildet keine vollständige menschliche Reaktionsmessung ab. Der Anstieg der Klettererfolge umfasst auch die korrigierte Erkennung bereits gelungener Bewegungen.

Die Bots gaben zusammen 125.972 statt 137.295 Schussereignisse ab. Die absolute Zahl der zugeordneten Treffer blieb mit 23.870 gegenüber 24.016 ähnlich. Die Gesamtspielzeit war kürzer, daher sind die Raten pro Spielminute aussagekräftiger. Die höchsten beiden Profile kamen vorher 203-mal und nachher 199-mal bei jeweils 1.152 Botbesetzungen vor.

[10.000 paarweise Wiederholungsstichproben](validation/balance_intervals.csv) ergaben für den Unterschied der Abschüsse pro Minute einen 95-Prozent-Bereich von −0,19 bis +2,50 und für den Trefferanteil von +0,39 bis +2,47 Prozentpunkten. Die Schussauswahl hat sich messbar verändert. Die Abschussrate stieg im Team Deathmatch von 28,89 auf 31,46 und sank im FFA von 91,02 auf 88,45. Eine exakt gleiche Schwierigkeit für menschliche Gegner ist damit nicht bewiesen. Eine pauschale Änderung an Waffenwerten, Schwierigkeitsprofilen oder Teamgrößen wurde vermieden.

## Final Killcam

Die ursprüngliche IW4x-Funktion und das zusätzliche Skript konnten am selben Rundenende zwei Kameras starten. In zwölf Runden des früheren Stands kam das sechsmal vor. Außerdem konnte die Ergebnisanzeige ihre Listener erst nach dem ersten Ausblenden registrieren.

Das [Final-Killcam-Skript](https://github.com/Boxhead78/iw4_bot_warfare/blob/codex/human-like-ai-map-expansion/scripts/mp/final_killcam.gsc) speichert den letzten gültigen gegnerischen Abschuss, nutzt die archivierte Perspektive und räumt Kamera und Zuschauermodus beim Verlassen auf. Die normale Killcam nach einem Tod im laufenden Spiel bleibt separat.

Die Fassung vom Abend wartet die reguläre Ergebnisanzeige ab. Für Halbzeit und Verlängerung reserviert sie ein eigenes Zeitfenster vor dem Seitenwechsel. IW4 zeigt die lokalisierte Überschrift, die Spielerkarte des Schützen und den Zehntelsekundenzähler. Die Zeitlupe und der Zähler richten sich nach dem Treffer im tatsächlich verfügbaren Ausschnitt. Die 2D-Anzeige bleibt unter Kontrolle des Clients. Das Skript schließt alte Menüs und entfernt verspätete Ergebnisse sowie Hinweise aus der vorherigen Todesansicht.

### Gezielte Prüfung der Abendfassung

Die [Messwerte der Wiederholungen](validation/presentation.csv) trennen die acht Vorversuche zur Reihenfolge der Anzeigen (`timing`) von zwei Durchgängen mit der installierten Skriptfassung und zusätzlichen Beobachtern auf einem privaten LAN-Server (`switch` und `modes`). Diese zwei Durchgänge deckten alle elf Modi ab. Die Spielzeiten und Punktelimits waren für die gezielte Prüfung verkürzt.

- In 15 Runden lief jeweils eine fünfsekündige Wiederholung. Die 180 Zuschauerwechsel hatten 180 saubere Ausstiege. Die Prüfung umfasst 3.600 Stichproben zur Kameraperspektive. Der gezeigte Abschuss entsprach in jeder Runde dem letzten gültigen gegnerischen Abschuss.
- Auf jeweils einem der zwölf Testclients waren absichtlich eine alte Todesanzeige, ein geöffnetes Bot-Untermenü und eine Auszeichnung vorbereitet. In allen 300 Stichproben war der neu gestartete Zähler aktiv. Kein Überspringen-Hinweis, Untermenü oder altes Auszeichnungselement war sichtbar geschaltet. Der Zähler war bei jedem Ausstieg aus. Zusätzlich verschwanden alle 180 verspätet erzeugten Ergebniselemente.
- Im normalen Ablauf begann die Wiedergabe jeweils 50 Millisekunden nach dem Ende der Ergebnisanzeige. Bei Halbzeit und Verlängerung lief sie vor dem erzwungenen Neustart. Deshalb ist die Differenz zum Neustartsignal in diesen Zeilen negativ.
- In der Partie auf Shipment kürzte IW4x die verfügbare Aufnahme auf 9,9 Sekunden. Zu Beginn der Wiedergabe lag der Abschuss 7,15 Sekunden zurück. Der Zähler startete nach 50 Millisekunden mit 2,7 Sekunden bis zum Treffer. Die Zeitlupe passte sich ebenfalls an. Bei allen 15 Wiederholungen stimmte der berechnete Trefferzeitpunkt mit der tatsächlich verfügbaren Aufnahme überein.

Ein zusätzlicher GTNW-Lauf auf Rust (`nuke`) erreichte mit regulärem Punktelimit 100 zu 28. Zehn Abschüsse durch die Explosion blieben bei der Auswahl unberücksichtigt. Die Kamera zeigte den letzten gültigen Abschuss mit der schallgedämpften TAR-21. Er lag zu Beginn der Wiederholung bereits 16,15 Sekunden zurück. Alle zwölf Zuschauer durchliefen die vollen fünf Sekunden. Damit waren es mit der Abendfassung insgesamt 16 Runden und 192 vollständige Kamerawechsel.

Die Messwerte zeigen den Zustand der Kamera und der geprüften Spielelemente auf dem Server. Die Bildausgabe auf einem menschlichen Client bleibt ohne visuelle Prüfung offen. Alle 64 Offlineprüfungen der Abendfassung bestanden, einschließlich der Kontrolle von Kartenwechsel, Kamerazeiten, HUD-Rückständen und GTNW-Abschluss.

### Frühere Stichprobe und Dauertest

- **Auswahl.** Eigen- und Teamabschüsse, reine Stürze und die nachträglichen Massenabschüsse einer Nuke ersetzen keinen gültigen gegnerischen Abschuss. Bei einer verspäteten Bombenexplosion nach dem Tod des Legers bleibt die Wertung beim Leger. Die Kamera kann dann die aufgezeichnete Sicht des Opfers verwenden.
- **Puffer.** Angestrebt werden fünf Sekunden gemäß lokaler Einstellung. Eine kürzere Sequenz ist möglich, wenn der Client weniger Bildhistorie vorhält. Ohne gültigen Abschuss, bei fehlender Historie oder einem getrennten beteiligten Spieler kann die Wiederholung entfallen. Dadurch wird kein beliebiger anderer Abschuss vorgespielt.
- **Stichprobe.** In den [154 Runden](validation/replays.csv) wurden 153 Wiedergaben gestartet. 151 liefen fünf Sekunden. Zwei waren auf 4,30 beziehungsweise 3,95 Sekunden begrenzt. Bei zwei Runden waren die Bombenleger zum Explosionszeitpunkt bereits tot. Auf Bailout (`mp_complex`) wurde die Kamera übersprungen, auf Strike war die Perspektive unpassend. Beide Situationen wurden korrigiert und gezielt nachgestellt. Beide Explosionen liefen daraufhin fünf Sekunden mit jeweils sechs Zuschauern. Ein Durchgang ohne gültigen Abschuss wurde korrekt ausgelassen.
- **Oberfläche.** In den [gezielten HUD-Prüfungen](validation/perception.csv) waren vorher 24 von 24 verspäteten Ergebniselementen noch vorhanden, nach der Korrektur keines. Auch die 1.648 Prüfungen in der zweiten Serie meldeten kein verbliebenes Testelement. Die 1.658 gemeldeten Eintritte endeten mit 1.658 aufgeräumten Kamerazuständen. Im [Dauertest](validation/soak_replays.csv) folgte jede der 20 Runden genau dem gewerteten letzten Abschuss. Alle 360 serverseitig beobachteten Zuschauerabläufe dauerten fünf Sekunden und endeten sauber. Keine der 360 verzögerten Ergebnisanzeigen blieb stehen.
- **Bildprüfung.** Ein echter Client spielte in einer früheren Entwicklungsfassung über die Kartenwechsel von Creek zu Hijacked und Matmata bis Plaza mit. Ein späterer Clientversuch endete vor der Wiedergabe. Die endgültige Bildausgabe, insbesondere mögliche weitere clientseitige Menüs und Einblendungen, wurde nicht visuell bestätigt. Die nachfolgenden Prüfungen erfolgten ohne Computer Use.

## Last, Speicher und Stabilität

Der [gezielte Leistungsvergleich](validation/timing.csv) betrachtet 15 vollständige Paare mit 18 Bots bei dreifacher Spielgeschwindigkeit. Er vergleicht den ursprünglichen Stand mit einem frühen Stand der optimierten Wegsuche. Ein Highrise-Paar wurde wegen eines unvollständigen Wegpunktstarts auf einer Seite beidseitig ausgeschlossen. Das Laden der Wege wurde anschließend überarbeitet und aktuelle Prüfungen erkennen unvollständige Starts.

| Mittelwert | Ursprünglich | Optimierte Wegsuche |
|---|---:|---:|
| Wegsuche pro Aufruf | 5,66 ms | 3,76 ms |
| Zielsuche pro Aufruf | 0,725 ms | 0,611 ms |
| CPU-Sekunden pro Spielsekunde | 0,468 | 0,416 |
| Mittlerer Spitzenwert des Arbeitsspeichers | 501,34 MiB | 501,29 MiB |

Die Zahl der Wegsuchen ab 10 ms sank von 2.889 auf 1.177. Die entsprechende Zahl bei der Zielsuche stieg von 133 bei 892.132 Aufrufen auf 415 bei 941.808 Aufrufen. Die Skriptmessung verwendet die Millisekunden der Systemzeit und enthält Wartezeiten durch konkurrierende Prozesse. Einzelne lange Unterbrechungen lassen sich mit der millisekundenweisen Messung modulo 1.000 nur eingeschränkt einordnen.

Der [Dauertest](validation/soak.csv) mit dem späten Messpaket lief 45 Minuten und 54 Sekunden ohne Prozessneustart. Zwölf Karten wurden abgeschlossen, die dreizehnte meldete sich spielbereit. In allen 20 Runden waren am Ende jeweils 18 Bots vorhanden. Alle elf Modi wurden gespielt, einschließlich Verlängerung und Seitenwechsel. Es gab keinen Absturz und keinen erkannten Skriptfehler. Der Server benötigte 1.073 CPU-Sekunden. Das entspricht im Mittel rund 39 Prozent eines einzelnen logischen Prozessors. Der maximale Arbeitssatz lag bei 556,44 MiB, der höchste private Speicherwert bei 615,05 MiB. Über 15.470 Wegsuchen lag der Mittelwert bei 4,49 ms und über 652.011 Zielprüfungen bei 0,597 ms.

Auf der ersten Karte meldete der Server bei hoher paralleler Systemlast fünf Hänger. Der längste dauerte 14,78 Sekunden. Die Priorität und die verwendeten Prozessorkerne wurden nur für den isolierten Testprozess angepasst. Im weiteren Verlauf folgte keine weitere solche Warnung. Auf dem eigentlichen System wurden keine dauerhaften Änderungen an der Prozessplanung vorgenommen. Dieser Test gibt Auskunft über viele Kartenwechsel in einer Sitzung. Einen mehrtägigen Betrieb oder einen über alle Rechner hinweg identischen Zeitbedarf belegt er nicht.

## Nachvollziehbarkeit und Rücksicherung

Der Entwicklungszweig heißt [codex/human-like-ai-map-expansion](https://github.com/Boxhead78/iw4_bot_warfare/tree/codex/human-like-ai-map-expansion). Er baut auf dem ursprünglichen lokalen Stand `13ea2b9` einschließlich der sieben vorhandenen Commits auf. Die zuvor unversionierte Datei `maps/mp/bots/final_killcam.gsc` ist weiterhin lokal vorhanden. Der aktive Wiedergabepfad liegt in `scripts/mp/final_killcam.gsc`.

| Entwicklungsschritt | Ausgewählte Commits |
|---|---|
| Wahrnehmung, Deckung, Trefferfeedback und Geräusche | `9d09fad`, `a903bdb`, `bbfdbf8`, `b0298c3` |
| Teamaufgaben, Träger, GTNW und Geschütze | `451bcde`, `84b5221`, `3b46b9d`, `6305a76`, `f52df16` |
| Wege, Sprünge, Leitern und Kanten | `4cabc7b`, `d95a248`, `4a9d0ab`, `b68bc80`, `d67da3d`, `d1d7191`, `09b5b77`, `4c0e4f2` |
| Startpunkte, Ziele und FFA | `151884a`, `872ea37`, `eeafb67`, `db066ef`, `40111df` |
| Killcam, Oberfläche, Bombenexplosionen | `64f4b63`, `69eb344`, `5af0512`, `6ec93fe` |
| Übergang zu Portierungen und native Killcam vom Abend | `be6c484`, `60fcbd2` |
| Installation, Serverstart und Freigabe | `dff1d31`, `4dcb88e`, `4573f74`, `197a956` |
| Auswertung und Prüfdaten | `35cf02f`, `2fcdde7`, `d5fa29c`, `f945271`, `2182d62`, `57ba052`, `17734ba`, `a44cb69`, `ea85891` |

Die [Werkzeuganleitung](https://github.com/Boxhead78/iw4_bot_warfare/blob/codex/human-like-ai-map-expansion/tools/validation/README.md) beschreibt Installation, Wiederherstellung und erneute Tests. Die lokalen Originale wurden vor dem Einspielen mit 966 SHA-256-Prüfsummen gesichert. Die getrennte Installationssicherung enthält zusätzlich den Änderungsplan, die ersetzten Originale und die geprüften Pakete. Beim Zurücksetzen prüft das Werkzeug spätere Änderungen, bevor es Dateien ersetzt. Neu hinzugefügte und unveränderte Dateien werden in der Sicherung abgelegt.

Vor der Abendkorrektur erfasste der lokale Parserlauf mit GSC Tool 1.4.0 alle 24 versionierten GSC-Dateien. Die tatsächliche Laufzeitprüfung erfolgte auf IW4x. Die damals 57 Offlineprüfungen kontrollierten unter anderem die Testabläufe, die Freigabedaten, den Schutz der Installationen und das mehrfache Anwenden und Rücksetzen auf getrennten Testdateien. Der veröffentlichte Stand enthält Quellcode, eigene Wege, Start- und Prüfwerkzeuge sowie anonymisierte Ergebnisse. Lokale Spielarchive, extrahierte Kartendaten, Zugangsdaten und persönliche Rohprotokolle verbleiben außerhalb des Repositorys.

## Nachtrag vom 26. Dezember 2026

Der installierte Stand bis `f2e5c7b` enthält das gemeinsame Serienmenü mit
30 Einträgen für Assault, 16 für Support und zwölf für Specialist. Die 40
Freischaltpunkte gelten klassenübergreifend. Zwölf bereits bezahlte
MW2-Serien ließen im Test 28 Punkte übrig. Eine erneute Anforderung der
Tactical Nuke änderte den Stand nicht. Mit einem frischen Testprofil waren
alle 58 Zeilen erreichbar. Nach 40 Käufen und einem vollständigen Neustart
von Spiel und Server waren alle Käufe noch vorhanden.

Die [Prüfdaten zu den Paketen](validation/strike_packages.json) trennen
die normalen Botpartien von gezielt vergebenen Belohnungen. Je eine
Partie in allen elf Modi ergab zusammen 18 Runden mit 705 Abschüssen.
Alle 288 Wiederholungen endeten regulär. Die zusätzlich eingeblendeten
Testanzeigen verschwanden bei allen Zuschauern. Im isolierten Spielclient
wurden die letzten Abschüsse mit Death Machine, War Machine und dem
Schäferhund auch im Bild geprüft. Damit ist die optische Gleichwertigkeit
aller Ansichten und Animationen noch offen.

Der [Schäferhundtest auf 85 Karten](validation/field_survey.csv) bestätigte
das geladene Skelett, die Kopfposition und den Treffer auf den unsichtbaren
Kollisionskörper. Die 35.388 Wegpunkte blieben unverändert. Das Modell
und die Laufanimationen kommen aus den vorhandenen Mehrspielerdateien.
Drei vorhandene Hundelaute sind per Verweis angebunden. Weitere kurze
Geräusche wurden eigens für den Hund erzeugt. Ein Hörtest
der fertigen Mischung im Spiel steht noch aus.

Die fertigen Modarchive liefen ohne Testskripte mit einem verbundenen
Testclient und 16 Bots über drei Kartenwechsel. Yemen wechselte zu Rust,
Nightshift zu Nuketown und Carrier zu Matmata. Ein eigener Test mit
`devmap` auf Yemen und einer Kartenabhängigkeit führte beim Wechsel auf
beiden Serverversionen zu einem Absturz mit `0xC0000005`. Der reguläre
Start über `Start-Server.ps1` nutzt die erfolgreich geprüfte Kartenrotation.
Der Fehler im Entwicklermodus bleibt offen.

Vor dem Einspielen wurden 53 Originale separat gesichert, darunter die
48 gemeinsam genutzten `.arena`-Dateien auf Client und Server. Die Prüfung
aller 57 Installationsziele war erfolgreich. Profile, Servereinstellungen,
Startskript und die 48 Dateien für die Karteneinheiten behielten ihre
Prüfsummen. Der Server startete mit Demolition auf Toujane und bestätigte
zwölf Bots. Die [Waffenübersicht](Weapon_coverage.md) trennt vorhandene
Waffen, Varianten und noch fehlende Modelle. Die vollständige frühere
Kartenmatrix wurde für diese Paketversion noch nicht wiederholt.

## M1911 und Klassenauswahl in einer laufenden Partie

Die [Messwerte](validation/sidearm.json) zu `9c0ffed` stammen aus getrennten
Serverläufen mit r5510 und r5550 sowie einem verbundenen r5550-Testclient.
Beide Server prüften je 54 Freischaltgrenzen, 1.337 Kombinationen und 24
Waffenpaare. Der Client bestätigte alle 357 Waffenvarianten mit passender
Magazingröße. Die letzte Antwort und die Abschlussmeldung stehen vor dem
Zeitlimit im Protokoll. Ein Bot wählte die M1911 selbst als Zweitwaffe.

Die M1911 wird ab Stufe 9 verfügbar. Das eigene Modell verwendet die
Handanimationen und Waffenherausforderungen der USP. Die Ansicht über
Kimme und Korn, der Magazinwechsel, der Schalldämpfer und ein letzter
Abschuss mit drei Treffern wurden im Spiel aufgenommen und geprüft.
Eine Hörprobe der Schüsse in der Partie steht aus.

Beim ersten Aufruf des Assault-Menüs in einer laufenden Partie blieb
die Anzeige stehen. Nach der Korrektur antworteten alle 13 Prüfschritte
in 4:3 und 16:9. Abbrechen bei Osprey Gunner ließ alle 40 Punkte erhalten.
Die Auswahl reichte bis zur M.O.A.B. Bei den Pistolen funktionierten je
16 Prüfschritte einschließlich Sperre, Speichern, Wiederöffnen und der
letzten goldenen Desert Eagle. Die Spielskripte steuerten die Menüaktionen.
Acht zuvor fehlerhafte Bedienelemente stimmten auf den geprüften 21.888
Bildpunkten mit der Darstellung im Hauptmenü überein.

## Installationsstand M1911 und Teststand G3

Die Version mit der M1911 ist auf Client und Server installiert. Vor dem
Austausch der acht Moddateien wurden alle acht Vorgänger gesichert.
Die bereits installierten 48 Kartenverweise blieben unverändert. Ein
Testclient mit den unveränderten Auslieferungsarchiven blieb mit 16 Bots
auf Resistance und nach dem Wechsel auf Underground verbunden. Der
Server startete über `Start-Server.ps1` mit Domination auf Underground.

Für das [G3](validation/g3.json) wurden die Stufe 45, 11 Konfigurationen
und der Listenwechsel auf die 19. Zeile geprüft. Der verbundene Client
konnte das G3 speichern und beim erneuten Öffnen wiederfinden. In 4:3 und
16:9 blieb die AK-47 ganz unten sichtbar und fokussierbar. Der Test hat
die Menüaktionen im Spiel ausgeführt. Die letzte Version des G3 benutzt
eigene Modelle, die Hände und Herausforderungen der FAL und beim
Schalldämpfer den Sound der M4. Die erste Visierung saß zu hoch.
Nach der Korrektur zeigten Kimme, Korn und Rotpunkt auf die Bildmitte.

## G36C auf dem Testserver

Das [G36C](validation/g36c.json) gibt es für MW1 und MW3 als gemeinsame
Waffe. Bei 159.499 XP blieb sie gesperrt. Ab 159.500 XP ließ sie sich in
beiden Bildschirmformaten auswählen und wieder öffnen. Die Klasse behielt
die gespeicherte Auswahl beim Abbrechen. Im Spiel luden die drei getesteten
Ausführungen auf 30, 45 und 30 Schuss nach. Das Modell hat eigene Kimme,
Korn und Rotpunktvisier. Für Hände, Herausforderungen und gedämpfte Schüsse
verwendet es die M4A1. Die Tonmischung im Spiel ist noch offen.

Im ersten englischen Stufentest blieb beim G3 trotz gezogener Waffe der
Munitionsverbrauch aus. Nach dem Spawn war bei acht Bots die Sperre für
die normale KI-Steuerung aufgehoben. Seit der Test die Eingaben erst
direkt vor der Messung isoliert, bestanden zwei englische Durchgänge mit
allen 56 Waffen. Das Verhalten in normalen Partien blieb unverändert.

## MP44, Skorpion und Waffenwahl der Bots

Die [neuen Prüfungen](validation/vintage.json) decken die Skorpion auf
Stufe 39 und die MP44 auf Stufe 97 ab. Beide Waffen haben eigene Modelle,
Waffenkarten und spielbare Aufsätze. Sie verwenden die Handanimationen
und Herausforderungen der MP5K beziehungsweise der FAL. Die Schussgeräusche
verweisen auf vorhandene Skorpion- und MP44-Einträge. Die gedämpfte MP44
greift auf die M4 zurück. Der Hörvergleich im laufenden Spiel ist offen.

Die automatische FAL, die automatische FAMAS und die MP44 wurden von den
Bots zuvor wie ihre Basiswaffen bedient. Beim Wechsel prüft die KI jetzt
den Feuermodus der tatsächlichen Variante. G3 und M14 EBR verwenden das
Schussverhalten für Halbautomaten. Die Auswahl der Bots berücksichtigt
die Ausrüstung vor dem Losen. Wenn keine Variante die gewünschten Aufsätze
trägt, bleibt die normale Klassenwaffe erhalten.

Beide Serverversionen bestanden alle 401 Prüfungen von Feuermodus,
Waffenart, Schießen und Nachladen. Der separate Auswahltest lief mit
maximaler Stufe und 100 Prozent Auswahlchance. Beide Versionen zogen
alle 17 Varianten und konnten jede Kombination gezielt ausgeben. Die
normale Chance liegt weiter bei 32 Prozent. Der Testclient absolvierte
für beide Waffen je 16 Menüschritte in 4:3 und 16:9.

## Tarnungen der zusätzlichen Primärwaffen

Die [Tarnungsprüfungen](validation/finishes.json) umfassen die vier neuen
Modelle G3, G36C, MP44 und Skorpion sowie elf zusätzliche Waffenvarianten.
Jede Primärwaffe sammelt ihre eigenen Kopfschussabschüsse pro Prestige.
Wüste und Arktis sind von Beginn an verfügbar. Wald, Digital, Urban,
Blauer Tiger, Roter Tiger und Herbst folgen bei 5, 15, 30, 75, 150 und
250 Abschüssen. M1911 und MP9 32 haben als Sekundärwaffen keine Auswahl.

Beide Serverversionen prüften jeweils 135 Kombinationen aus Waffen und
Tarnstufen. Alle 90 Kombinationen mit Freischaltbedingung waren einen
Kopfschuss vor dem Ziel gesperrt und ab der Grenze verfügbar. Mit einem
eigenen Testprofil stieg das G36C durch einen echten Kopfschuss von vier
auf fünf. Die M4 Commando blieb bei zwei. Die normale M4 bekam einen
Abschuss für die Aufsatzherausforderung. Ihr Tarnungszähler blieb
unverändert. Nach dem Neustart beider Testprozesse trug das G36C in der
vierten Klasse weiter die freigeschaltete Waldtarnung.

Bei der MP44 bestanden jeweils 16 Menüprüfungen in 4:3 und 16:9.
Beim G3 stimmten alle 37 Rückmeldungen zu Auswahl, Übernahme, erneutem
Öffnen und Abbrechen eines Wechsels. Eine ältere Messung hatte bei drei
Varianten der SCAR-H 30 keinen Modellnamen erfasst. Der Wiederholungstest
bestand alle 27 Kombinationen dieser drei Varianten. Der vollständige
Netzwerktest mit Abfrage der Modellbereitschaft bestätigte anschließend
alle 401 Waffen- und Aufsatzkombinationen. Die übrigen Schwellenwerte
wurden mit vorbereiteten Testständen geprüft. Die Zähler des regulären
Spielers blieben dabei unangetastet.

Im isolierten englischen Client wurden nach der letzten Materialänderung
unter anderem das G36C mit Wald, Blauem Tiger, Rotem Tiger und Herbst, das
G3 mit Herbst, die MP44 mit Urban und die Skorpion mit Blauem Tiger
einzeln in der Egoansicht geprüft. Visier und Bedienelemente blieben
von der Beschichtung getrennt. Das ist eine Sichtprobe. Ein vollständiger
optischer Vergleich aller Ansichten und Animationen steht aus.

## Installation der Tarnungen

Der Stand `97292f5` wurde am 26. Dezember 2026 auf Client und Server
installiert. Die vier Pakete je Installation wurden vorher einzeln
gesichert. Die Prüfung aller 57 Ziele schloss die unveränderten
Kartenverweise, die 48 eingebetteten Entity-Anpassungen, die gesicherten
Profile und die Startkonfiguration ein. Der Start über `Start-Server.ps1`
ergab Trailer Park in Arena mit 14 Bots. Die Testpakete blieben im Labor.

Zuvor hatte der isolierte Client auf dem Testserver mit 16 Bots einen
Wechsel von Resistance nach Underground mit den fertigen Paketen
absolviert. Der Server meldete die vollständige Belegung in 108 und 93
Netzwerkantworten. Eine getrennte Messung auf Resistance, Nightshift und
Underground ergab mindestens 250 freie Materialplätze und 745 freie
Waffeneinträge. Das sind die Werte der drei Karten für diese Version.

## M60E4 und M249 SAW im Test

Das [M60E4 und die M249 SAW](validation/belts.json) stehen bei den
leichten Maschinengewehren. Sie werden bei 1.770.500 XP auf Stufe 61
und bei 3.220.400 XP auf Stufe 79 freigeschaltet. Für Aufsätze gilt
der Fortschritt des RPD beziehungsweise der M240. Jede Waffe hat einen
eigenen Kopftrefferzähler. Die Gurtkästen fassen 100 oder 150 Schuss.

Beide Serverversionen prüften jeweils 60 Freischaltgrenzen, 1.403
Ausrüstungen, 423 unabhängige Waffenprüfungen, 423 Bot-Ausgaben und
153 Kombinationen aus Primärwaffe und Tarnung einschließlich der
Grundmodelle. Bei 36 Ausrüstungspaaren blieben die Munitionsvorräte
in allen 72 Nachladevorgängen getrennt.

Die Sichtprüfung umfasste beide Waffen aus der Ich-Perspektive, mit
Visier, beim Nachladen und am Boden. Beide haben eigene Modelle,
Gurtglieder und Symbole. Die Handbewegungen stammen vom RPD und von
der M240. Für Schüsse und Nachladen sind die vorhandenen M60- und
M249-SAW-Verweise eingebunden. Für gedämpfte Schüsse dient der
gemeinsame MG-Ton. Der Spielton war beim Sichttest ausgeschaltet.

Jede der vier Menüprüfungen bestand 17 Schritte. Dazu gehören die
Sperre einen XP vor der Freigabe, die Auswahl mit Tarnung, Abbruch,
Wiederöffnen und der letzte Eintrag. Der Test lief in 4:3 und 16:9.
Die 40 Freischaltpunkte des Testprofils blieben erhalten.

Im ersten schnellen Waffenwechseltest kamen drei Antworten bei der
automatischen FAL verspätet oder mit der falschen Waffe. Der längste
Abstand zwischen zwei Antworten betrug 8,15 Sekunden. Mit längerer
Wartegrenze vor dem nächsten Wechsel stimmten alle 423 Waffen und
Magazingrößen überein. Der längste gemessene Wechsel im zweiten Lauf
dauerte 450 ms. Die Ursache des ersten Hängers ist ungeklärt.

### W1200 und R700

Die W1200 ist ab Stufe 67 als Sekundärwaffe verfügbar. Sie hat sieben
Patronen, mit größerem Magazin zehn. Die R700 ist ab Stufe 87 eine
Primärwaffe mit vier oder sechs Patronen und eigenem Kopftrefferzähler.
Beide laden einzeln nach. Die acht Nachladetests pro Server prüften auch
den Abbruch durch einen Schuss und den verbleibenden Munitionsvorrat.

Der deutsche und der englische Testserver prüften jeweils 62
Waffenfreigaben, 1.421 Waffenbezeichnungen mit Statistikzuordnung und
441 Kombinationen mit Aufsätzen. Bei 40 Waffenpaaren blieben die
Vorräte in 80 Nachladevorgängen getrennt. Die Ausgabe an Bots umfasste
alle 21 Zusatzoptionen. Der Server übernimmt jetzt bei einem Wechsel der
Primärwaffe die Scharfschützenrolle für die Spawnwahl. Ein Wechsel der
Sekundärwaffe lässt die Rolle unverändert. Geprüft wurde die Zuordnung,
keine statistische Änderung der tatsächlich gewählten Spawnorte.

Im Menü des Testclients gelangen je 16 Schritte für die W1200 und 17
für die R700 in 4:3 und 16:9. Dazu gehörten die Freigabe auf den Punkt,
der letzte Eintrag, Abbruch, Speichern und Wiederöffnen. In sechs
Testausrüstungen waren Zielen, Schießen und das Nachladen aus leerem
Zustand zu sehen. Vier abgelegte und sechs von Bots getragene
Ausrüstungen wurden gesichtet. Die Handbewegungen stammen von SPAS-12
und M40A3. Die Tonverweise wurden überprüft. Der Testclient war stumm.

Im privaten Testprofil standen M60E4, M249 SAW und R700 anfangs jeweils
bei vier Kopftreffern. Im Kontrolllauf erhöhte nur der tatsächliche
Kopftreffer mit dem M60E4 den Zähler. Im zweiten Lauf auf kürzere Distanz
erzielte der Testspieler mit jeder Waffe einen Kopftreffer gegen einen
Gegner mit 36 Lebenspunkten. Alle drei Waffen schalteten unabhängig
Waldtarnung frei. Die Expert-Zähler von RPD, M240 und Intervention blieben
auf null. Ihre normalen Abschusszähler stiegen auf eins. Nach dem Neustart
von Client und Server trug die R700 weiterhin Waldtarnung. Die W1200
blieb beim Waffenwechsel ohne Tarnung, auch bei einem Änderungsversuch.

Bei den drei Prüfungen der Kartenbelastung blieben auf Resistance
mindestens 234 Materialplätze und auf Nightshift mindestens 705
Waffenplätze frei. Beide Karten und Underground erreichten mit vier Bots
den Kartenwechsel. Die Textmessung fand bei je 601 festen Beschriftungen
und 429 Beispielen auf Deutsch und Englisch keinen Überlauf.

Beim ersten Durchlauf kamen alle 441 Antworten des Spielclients an.
Die Waffe und die vom Server ausgelesene Magazingröße waren korrekt.
Im zweiten Durchlauf prüfte der Client zusätzlich vor jeder Bestätigung
selbst die aktuelle Waffenkennung. Alle 441 stimmten überein. Nach
spätestens 500 ms war die Waffe aktiv. Der längste Abstand zwischen
zwei Antworten lag im zweiten Test bei 750 ms. Die Magazingröße
wurde weiterhin auf dem Server ausgelesen.

## L118A, L96A1, Stakeout und Remington 870 MCS

[Die Messwerte](validation/patrol.json) enthalten je Serverfassung
66 Rangprüfungen, 48 Waffenkombinationen mit 96 getrennten
Nachladevorgängen, 1.457 Waffen- und Statistikabfragen, 477 Prüfungen
zur Bedienung und 477 erzwungene Bot-Auswahlen. Alle 25 Profile kamen
in beiden Läufen vor. Die Prüfungen der Tarnung deckten 20 Primärwaffen
mit je neun Darstellungen und alle fünf ausgeschlossenen Sekundärwaffen
ab. Hinzu kamen jeweils 16 normale und unterbrochene Nachladesequenzen,
48 Bearbeitungen, 33 Prüfungen gespeicherter Klassen und 108 Übertragungen
bei 18 belegten Plätzen.

Im englischen Spielclient gelangen bei 1280×720 und 1024×768 jeweils
66 Menüprüfungen. Geprüft wurden unter anderem der letzte Eintrag,
gesperrte Waffen, Freischalten, Abbrechen, Speichern und Wiederöffnen.
Der gemeinsame Punktestand blieb erhalten. Bei der Textmessung passten
in beiden Sprachen je 621 feste Texte und 437 Beispiele in ihre Felder.
Die eigene Waffenabfrage im Client und die Kontrolle der Waffe und
Munition auf dem Server stimmten bei allen 477 Kombinationen überein.
Die längste gemessene Zeit bis zum Ausrüsten betrug 500 ms, der größte
Abstand zwischen zwei Bestätigungen 1.050 ms. Auf Resistance, Nightshift
und Underground blieben mindestens 218 Materialplätze und 669 Waffenplätze
frei. Alle drei Karten erreichten mit vier Bots den Kartenwechsel.

Im privaten Testprofil hatten R700, L118A und L96A1 je vier Kopftreffer.
Je ein weiterer Kopftreffer gegen einen Testbot mit 36 Lebenspunkten
schaltete die Waldtarnung einzeln frei. Der Expert-Fortschritt der
Intervention blieb bei null. Die drei Abschüsse zählten gemeinsam für
Marksman. Nach dem Neustart von Testclient und Testserver blieben alle
drei Zähler erhalten. Der Wechsel zwischen L96A1 mit Waldtarnung und
Remington 870 MCS ohne Tarnung funktionierte in beide Richtungen.
Der Versuch, der Flinte Wüstentarnung zu geben, wurde abgewiesen.

Der Testclient erfasste nach der Korrektur der Magazinbewegung 19
Sequenzen für Zielen, Schießen und Nachladen. Neben 13 Klassenwaffen
waren beide schweren Belohnungen dabei, für die der Test zusätzliche
Munition vergab. Nach dem Hinzufügen der einzelnen Patronen erfolgten
weitere vier Nachladeprüfungen. Die Munition nahm schrittweise zu,
die Reserve entsprechend ab. Die Prüfung der Außenansicht umfasste
acht schießende Bot-Ausrüstungen und acht abgelegte Kombinationen
mit Aufnahmeanzeige. Die Handbewegungen stammen von SPAS-12, M40A3
und Intervention. Der Ton war stumm. Die Verweise auf die Geräusche
wurden in beiden Installationen geprüft.
Der Vergleich mit der eingebauten SPAS-12 bei 1280×720 zeigte auch die
Patronen der Remington und R700 in der Hand. Der seitliche Halter und
das Zielfernrohr verdecken einen Teil der Bewegung.

## Zwölf zusätzliche Maschinenpistolen

[Die Messwerte](validation/smg.json) enthalten für beide Serverstände
je 78 Levelprüfungen, 72 Waffenkombinationen mit 144 Nachladevorgängen,
1.589 Katalogabfragen, 609 Schießprüfungen und 609 Waffenauswahlen
durch Bots. Bei erzwungener Auswahl auf Höchstlevel kamen alle 37
Profile vor. Die Chicom CQB feuerte bei allen elf Ausstattungen in
850 Millisekunden mit gehaltenem Abzug genau drei Schuss. Die Server
prüften 288 Darstellungen für 32 Primärwaffen. Alle fünf zusätzlichen
Sekundärwaffen blieben ohne Tarnung. Außerdem bestanden pro Server
16 Prüfungen der einzeln geladenen Patronen, 48 Bearbeitungen, 33
Prüfungen gespeicherter Klassen und 108 Übertragungen bei 18 Spielern.

Bei 1280×720 und 1024×768 bestanden im englischen Testclient zusammen
408 Menüprüfungen für die zwölf neuen Waffen. Je 14 weitere Prüfungen
führten vom normalen Primärwaffenmenü über die letzte Maschinenpistole
zu Aufsätzen und Tarnung, wieder zurück und bis zur gespeicherten
Klasse. Der Titel folgt der aktuellen Seite. Pro Sprache passten 681
feste Texte und 461 Beispiele in ihre Felder. Beim Aufstieg von 36.499
auf 36.500 EP stieg das Testprofil auf Level 11. Die Meldungen für
Beförderung und MPL blieben je 3,5 Sekunden sichtbar. Die Meldung zum
zusätzlichen Freischaltpunkt für Abschussserien blieb 4,8 Sekunden.

Im Testprofil startete jede Waffe mit vier Kopftreffern. Der fünfte
Kopftreffer gegen einen gegnerischen Testbot schaltete die Waldtarnung
jeweils nur für die benutzte Waffe frei. Expert der Basiswaffe blieb
bei null. Marksman zählte den Abschuss. In allen vier Dreiergruppen
blieben die Klassen und Zähler nach Neustart beider Prozesse erhalten.
Bei einer Gruppe fehlte eine zusätzliche Protokollmeldung zur
Waffenzuordnung. Bei der Wiederholung kamen alle drei Meldungen an.
Ein vom Schild abgefangener Treffer zählte nicht.

Für alle zwölf Waffen wurden Zielen, Schießen und Nachladen mit offener
Visierung und Rotpunkt geprüft. Nach einem Hänger mit einer verbliebenen
Patrone in der EVO bestand die Wiederholung der betroffenen Sechsergruppe.
Außenansichten zeigten alle zwölf abgelegten Waffen und schießende Bots
abwechselnd mit und ohne Waldtarnung. Nach dem Vergleich mit MP5K,
Mini-Uzi und G18 verwenden MAC11 und PM63 die engere Zweihandhaltung.
Bei zwei weiteren Prüfungen schossen Bots mit Death Machine und War
Machine. Die Munition sank von 150 auf 148 bzw. von sechs auf fünf.
Die Verweise auf Geräusche sind geprüft. Der Testclient war stumm.

66 Bilder zeigen die 21 neuen Rotpunktvisiere in ruhiger Zielhaltung.
Als Vergleich dienten 36 Bilder von neun eingebauten Waffen auf derselben
Karte bei 1280×720. Pro Bild zählt die größte zusammenhängende rote Fläche
in der Mitte. Rote Stellen an der Ausrüstung eines Bots neben dem
Leuchtpunkt blieben so unberücksichtigt. Der größte Median der
Abweichung pro Achse betrug bei den zusätzlichen Waffen 3,11 Pixel und
bei den vorhandenen 5,12 Pixel. Die Leuchtfläche lag im Median je nach
Waffe bei 122 bis 196 bzw. 115,5 bis 220,5 Pixeln. Eine kleinere Fläche
für die Projektion verkleinerte das Leuchten im Spiel nicht durchgehend.
Die Messung erfasst das Visier samt Waffenschwanken. Sie lässt keine
Aussage über den Einschlag der Geschosse zu.

Beim letzten Netzwerktest stimmten Waffe und Munition bei allen 609
Kombinationen überein. Das Ausrüsten dauerte höchstens 500 Millisekunden.
Zwischen zwei Bestätigungen vergingen höchstens 1.200 Millisekunden.
Resistance, Nightshift und Underground liefen mit je vier Bots bis zum
Kartenwechsel. Mindestens 170 Materialplätze und 537 Waffenplätze waren
noch verfügbar.

## Zusätzliche Pistolen, Revolver und Maschinenpistolen

Die [Messwerte](validation/sidearms.json) trennen Serverprüfungen,
Menü und Spielszenen. Auf r5510 und r5550 liefen jeweils 90 Rangprüfungen,
1.670 Katalogeinträge, 690 Schussfolgen und 93 Waffenkombinationen mit
186 Nachladevorgängen. Die B23R gab in allen elf Ausführungen genau drei
Schüsse ab. Bei erzwungener Profilwahl zogen die Bots alle 49 Profile.
Die Prüfung der tatsächlich ausgegebenen Waffe erfolgte separat für
alle 690 Varianten. Die 288 Ansichten der Primärwaffen mit und ohne
Tarnung blieben verfügbar. Alle 17 Sekundärwaffen lehnten Tarnungen ab.

Für jede der zwölf neuen Kurzwaffen prüfte der englische Client 16
Schritte bei 1280×720 und 1024×768. Die 384 Bestätigungen umfassen
Sperre, Freischaltung, Aufsätze, Speichern und Rückkehr zur bisherigen
Auswahl. Die letzten Einträge Gold Desert Eagle und MP9 32 waren
erreichbar. Bei zwei weiteren Durchgängen mit je 17 Schritten blieben
MP7 und Executioner nach dem Klassenwechsel erhalten. In der Vorschau
ersetzte die FMG9 den Revolver. Nach dem Abbruch erschien wieder die
Executioner. Der Test führte Menüaktionen ohne Maussteuerung aus.

Der Client schoss mit zwölf Grundmodellen und zwölf Varianten mit
Aufsätzen und lud jede Waffe aus leerem Zustand nach. Die Reserve sank
jeweils um die geladene Menge. Auf dem Boden waren Modell, Name und
Symbol zu sehen. Ein Bot führte alle zwölf ausgerüsteten Varianten und
schoss mit ihnen. Die MP412 nutzt die vorhandene Animation mit seitlich
ausgeschwenkter Trommel. Ein Kipplauf fehlt. Die Tonverweise wurden
geprüft, der Spielclient blieb stumm.

Die War Machine wirft sechs Hülsen aus und lädt sechs Granaten nach.
Der erste Entwurf zeigte die neuen Granaten seitlich versetzt. Nach
der Korrektur sitzen sie in der Trommel. Bei der Death Machine bewegt
sich der Gurt. Die Munition sank beim Schießen aus der Hüfte von 150
auf 135 und beim Zielen auf 123. Ein Versuch mit rotierenden Läufen
versetzte die Hände und wurde verworfen. Die Läufe stehen noch still.

Beim Aufstieg nutzt die Meldung jetzt das Klassenbild im Seitenverhältnis
2 zu 1. Im Spiel behielten MPL, M1911 und L96A1 ihre Proportionen. Das
anschließende Abzeichen der M4 blieb quadratisch. Dadurch entfallen
37 zusätzliche Materialien.

Die Auswahl der Sekundärwaffen ist im Hauptmenü geladen. Beim direkten
Einstieg in die Unterkategorie während des Spiels fehlte die übergeordnete
Überschrift. Direkt beim Programmstart konnte der Test den Spielerstand
noch nicht lesen. Nach einer privaten Partie öffnete er deshalb den
Klasseneditor mit geladenem Profil auf Stufe 100. Die Überschriften
blieben auf beiden Wegen bis zu den Aufsätzen, beim zweimaligen
Zurückgehen und beim erneuten Öffnen korrekt.

Der Client bestätigte alle 690 Waffen in der erwarteten Reihenfolge.
Bei allen 690 stimmte die Magazinfüllung auf dem Server. Schon bei der
ersten Messung nach 500 Millisekunden war jeweils die richtige Waffe
aktiv. Zwischen zwei Bestätigungen vergingen höchstens 1.050 Millisekunden.
Auf Resistance, Nightshift und Underground mit je vier Bots blieben
mindestens 159 Materialplätze und 456 Waffenplätze frei.

## Zusätzliche Sturmgewehre

Die [Server- und Clientmessungen](validation/assault_rifles.json) erfassen
beide IW4x-Versionen separat. Die beiden Server prüften jeweils 102
Ranggrenzen, 1.795 Katalogeinträge samt Statistikzuordnung, 815 aktive
Konfigurationen und 116 Waffenpaare mit 232 Nachladevorgängen. Die KI
erkannte alle 37 Salvenvarianten der vier neuen Salvengewehre. Bei 850 ms
gehaltenem Abzug verschossen SWAT-556, Type 95 und G11 jeweils drei Kugeln,
die M8A1 vier.

Bei erzwungener Profilwahl auf dem höchsten Rang kamen alle 61 Profile
in der Zufallsauswahl vor. Die separate Prüfung der Ausgabe umfasste alle
815 Konfigurationen. Hinzu kamen je Server 396 Primärwaffenansichten mit
und ohne Tarnung, 17 ausgeschlossene Sekundärwaffen, 16 vollständige oder
unterbrochene Nachladefolgen, 48 Prüfungen im Klasseneditor, 33 Prüfungen
der Voreinstellungen und 108 Klassenübertragungen.

Im isolierten Client haben alle zwölf Waffen den Test in 1280 × 720
und 1024 × 768 bestanden. Die 408 Aktionen umfassten gesperrte und
freigeschaltete Einträge, Auswahl, Abbrechen, Wiederherstellen,
Klassenwechsel und das Ende der Liste mit der AK-47. Die Waffenkarten
und das Listenende wurden in beiden Formaten gesichtet. Mit Standardvisier
und Rotpunkt wurden Schüsse, Magazin, Reserve und Nachladen geprüft.
Beim Aufstieg auf Stufe 53 folgten auf die Beförderung die Hinweise
auf B23R, SWAT-556 und den gemeinsamen Punkt. Mit einem weiteren XP
ab 1.282.099 XP waren beide Waffen verfügbar und der Saldo stieg von
21 auf 22.

Vier getrennte Versuche mit Neustart prüften die Kopftreffer. Jeder
der zwölf gezielten Treffer erhöhte nur den Zähler der benutzten Waffe
von vier auf fünf. Der ursprüngliche Expert-Zähler blieb auf null.
Die gemeinsamen Abschüsse stiegen je Treffer um eins. Bei Galil und
CM901 kam der SCAR-Zähler von 75 auf 77. Die erste verdiente Tarnung
blieb nach einem Neustart erhalten. Der Wechsel zur Remington 870 MCS
und zurück funktionierte in allen vier Gruppen. Die Schrotflinte erhielt
keine Tarnung.

Die Fassung mit eigenen Materialien pro Waffe scheiterte zweimal beim
Laden von Paris am Limit von 4.096 Materialien. Beide Versuche blieben
im Testverzeichnis. Die neue Fassung verteilt 48 Waffen auf zwölf
gemeinsame Texturseiten. Die Farbblöcke bis 4 × 4 und alle Stufen der
Glanztexturen sind bytegleich. Die kleinsten gemeinsamen Farbstufen
können die letzten Einzelwerte der vier Waffen nicht getrennt erhalten.
Im Lauf über Paris, Crosswalk, Underground, Plaza, Seatown, Bravo und
Nightshift mit vier Bots belegte Paris nach dem Laden 3.937 von 4.096
Materialien. Die höchste Zahl der Waffeneinträge war 2.069 von 2.400.
Die Messung erfasst keine vorübergehenden Belegungen beim Laden.

Zwei Durchläufe über die lokale Netzwerkverbindung bestätigten jeweils
815 Waffennamen und Magazingrößen sowie alle neun Tarnzustände. Beim
zweiten Durchlauf brauchten zwei Wechsel serverseitig mindestens
3,1 Sekunden. Der längste Abstand zwischen zwei Rückmeldungen lag bei
7,7 Sekunden einschließlich Lade- und Testzeit. Auch die Menüprüfung
wurde mit dem überarbeiteten Paket wiederholt. Bei 36 ruhigen Ansichten
in 1280 × 720 lag der Rotpunkt höchstens 1,71 Pixel waagerecht und
1,61 Pixel senkrecht von der Bildmitte entfernt. Die 84 getragenen
und abgelegten Waffenmodelle verwenden zusammen 430.212 statt 1.785.178
Dreiecke. Dabei entfallen feine Details in der Außenansicht. Alle zwölf
neuen Gewehre wurden auf dem Boden, in den Händen von Bots und in zehn
normalen sowie zwei abschließenden Killcams gesichtet.

Die AN-94 hat bei den ersten beiden Schüssen weniger Rückstoß und
eine feste Feuerrate. Die G11 nutzt ein festes Visier ohne Vergrößerung
oder einen Rotpunkt, ein oben liegendes Magazin mit 48 Schuss und die
Handbewegung der P90. FMJ ist wählbar. Schalldämpfer und ein größeres
Magazin sind bei dieser Waffe nicht vorgesehen. Die Tonverweise wurden
auf beiden Installationen geprüft. Die isolierten Bildtests liefen
stumm. Der Klang im Spiel und die abschließende optische Gleichwertigkeit
bleiben offen.

Beim Beitritt direkt aus der Startkonfiguration meldete der Testclient
mit zwei künstlichen Profilen „Unable to read your stats“. Die längere
Befehlsfolge beseitigte den Fehler nicht. IW4x begrenzt diese
[Wartezeit beim Verbinden](https://github.com/iw4x/iw4x-client/blob/r5550/src/Components/Modules/Party.cpp)
auf zehn Sekunden. Ein lokales Testmenü gab den Verbindungsbefehl erst
beim Öffnen des Hauptmenüs. Die Spiel- und Menüarchive enthielten keine
Diagnoseerweiterungen. Mit dem ursprünglichen Testprofil erreichte der
Client die Teamauswahl auf Paris und wechselte mit dem Server und
16 Bots regulär nach Underground. Automatisches Verbinden schon während
des Clientstarts bleibt unzuverlässig.

## Acht weitere Scharfschützengewehre und die Waffenanzeige

Die [Messdaten](validation/sniper_rifles.json) erfassen PSG1, Ballista,
AS50, SVU-AS, MSR, RSASS, DSR-50 und XPR-50. Jedes Gewehr hat sieben
Aufsatzkombinationen und neun Ansichten einschließlich der Grundausführung.
Beide IW4x-Versionen bestanden vor und nach der Umstellung auf das
kompakte Paket jeweils 110 Freischaltgrenzen, 1.851 Katalogeinträge,
871 Schussprüfungen und 132 Waffenkombinationen mit zweimaligem
Nachladen. Im früheren Lauf wurden auch die 69 eigenen Botprofile
mit allen Aufsatzkombinationen geprüft.

Im isolierten Client auf dem Testserver gelangen alle 272 Menüschritte bei
1280 × 720 und 1024 × 768. Dazu gehörten gesperrte Waffen, der letzte
Eintrag, Speichern und Zurückkehren. Drei Gruppen mit je drei Klassen
umfassten die acht Gewehre und eine Wiederholung der RSASS. Bei jeder Waffe
stieg der eigene Kopftrefferzähler von vier auf fünf. Der Expertenzähler
der zugrunde liegenden MW2-Waffe blieb unverändert. Nach dem Neustart
waren auch der Wechsel von der XPR-50 in Waldtarnung zur ungetarnten
870 MCS und der Rückwechsel im Testprofil sichtbar.

Beim Wechsel der Handschuhe konnte die Waffe verschwinden. Das betraf auch
die originale Barrett in der Killcam. Eine Gegenprobe ohne schwere Rüstung
und Minigun zeigte denselben Fehler. Ein späterer Start der Waffenliste
verhinderte die vollständige Registrierung. Jetzt werden die Modelle beider
Teams und die zur Umgebung passenden Tarnanzüge zuerst geladen. Die
Waffen folgen in derselben Startphase. Danach blieben die FAMAS, die AS50
in Waldtarnung und die 870 MCS bei fünf Handschuhsätzen in allen 15
Kombinationen sichtbar.

Geprüft wurden das Zielen und Nachladen mit und ohne Schalldämpfer, alle
acht getragenen und abgelegten Waffen sowie sechs normale und zwei finale
Killcams. Die Augenmuschel der PSG1 und die Montage der RSASS wurden
nachgebessert. Die DSR-50 verbindet die Magazinbewegung der WA2000 mit
dem Repetieren der Intervention. Für die Vergrößerung nutzen die acht
Gewehre das M40A3-Fadenkreuz. Der direkte Vergleich mit den Vorbildern
und der Klang im Spiel bleiben gesonderte Prüfungen.

Das kompakte lokale Paket enthält den Schäferhund und die Laufanimation
der Death Machine. Alle 85 Karten luden in der normalen Rotation mit vier
Bots und ihren ursprünglichen Karteneinträgen. Paris belegte 3.583 von
4.096 Materialplätzen, Nightshift 2.125 von 2.400 Waffenplätzen. Gemessen
wurde nach dem Laden. Kurzfristige Spitzen beim Laden bleiben unbekannt.

In zwei vollständigen Netzwerkdurchläufen bestätigte der Client alle
871 Varianten mit dem erwarteten Waffennamen und der korrekten
Magazingröße. Im zweiten Lauf dauerte die Ausgabe auf dem Server maximal
500 Millisekunden. Zwischen zwei Bestätigungen vergingen höchstens
1,05 Sekunden, im ersten Lauf 5,75 Sekunden. Die Messung schließt die
Arbeit von Testskript und Client ein. Die Bildprüfungen liefen stumm.

Die regulären Spiel- und Menüdateien bestanden im isolierten Client den
Beitritt auf Paris und den Wechsel nach Underground mit 16 Bots. Mit den
ursprünglichen Karteneinträgen gelang auf beiden Versionen auch der
früher problematische Wechsel mit `devmap` von Yemen nach Rust bei
vierfacher Geschwindigkeit und vier Bots. Das gilt für das kompakte
Paket. Wer weiter eine ganze Karte als Abhängigkeit lädt, behält die
Vorsichtsmaßnahme im Testwerkzeug.

### Waffenauswahl am Ende der Liste

Der Test mit 871 zusätzlichen Konfigurationen deckte die ursprünglichen
Waffen am Ende der Liste nicht ab. Der verbundene Client konnte einen
Seriengegenstand besitzen und ihn trotzdem nicht auswählen. Deshalb lädt
der Server die ursprünglichen Serien und Steuerwaffen vor den Aufsatzpaaren.
Der Test mit dem Osprey erreichte danach den Bordschützen, gab Schüsse ab
und gab den Sitz wieder frei.

Dieser Entwicklungsstand ist keine Installationsfreigabe für die volle
Kombinationsliste. IW4x hält 2.400 Waffendefinitionen im Speicher. Die
normale Übertragung enthält für einige Waffenfelder nur elf Bit und kann
daher die Nummern 0 bis 2.047 darstellen. Das betraf auch die Dragunov
und Kombinationen der AK-47 Classic. Eine Kontrollmessung ohne zusätzliche
Aufsatzpaare funktionierte. Spätes Nachladen trennte den Testclient.

In einer separaten Testversion mit zwölf Bit und eigener Protokollnummer
bestätigte der Client alle 111 abgefragten Originalwaffen. Die Dragunov
und die AK-47 Classic mit Schalldämpfer und erweitertem Magazin bestanden
auch Schießen, Nachladen, Ablegen, Aufheben und Respawn. Für die Gegenprobe
lagen beide Waffen an getrennten Stellen. Die regulären Programmdateien
blieben unverändert.

Die Standardversion lädt sämtliche zusätzlichen Waffen und jeden
einzelnen Aufsatz. Sie begrenzt nur die Paare für die neuen Waffen.
Im Menü erscheint der Hinweis auf eine unzulässige Kombination direkt
nach der ersten Auswahl. Das gilt auch bei umgekehrter Reihenfolge.
Bei einer älteren Kombination außerhalb der Auswahl bleibt der erste
nutzbare Aufsatz aktiv. Der alte Eintrag bleibt bis zum erneuten Speichern
unverändert. Die MW2-Klassen und ihre Aufsätze behalten ihre Regeln.

## Klassenauswahl und gemeinsame Abschussserien

Bei 3440 × 1440 lag ein Teil der sichtbaren Klassenzeilen außerhalb der
anklickbaren Menüfläche. Die Hervorhebung funktionierte dort bereits.
Der Klick erreichte die Klasse erst weiter rechts. Im isolierten Test
auf Shipment Long mit GTNW genügte nach der Korrektur ein Klick auf
die linke Seite der Zeile. Nach dem Beitritt kam die Type 25, nach dem
Wechsel aus dem Pausenmenü beim nächsten Spawn die MP5K. Auch die
automatische Teamwahl nahm den linken Klick an.

Die Abschussserien gelten pro Spieler und Prestigestufe. Ein Wechsel der
Klasse oder der Waffen lässt die Auswahl bestehen. Der Test übernahm aus
fünf älteren Klassen die erste zulässige Kombination. Ein bewusst
geänderter Specialist-Satz wirkte ab dem nächsten Spawn und blieb nach
dem Neustart von Client und Server sowie in einer Standardklasse erhalten.
Alle fünf alten Klassendateien und das Punktekonto blieben bytegleich.
Auf dem Testserver behielten drei Spieler ihre Support-Auswahl beim
Kartenwechsel von Rust nach Terminal.

Die Eingaben kamen ausschließlich aus dem Menütest im isolierten Client.
Der Test umfasste auch Mausrad, Klicks auf die Scrollpfeile, Seitenwechsel, die
letzten Einträge und das Zurückgehen aus der Waffenauswahl. Für den
Breitbildhintergrund liegen zusätzlich Bilder bei 1024 × 768 und
1280 × 720 vor. Die [Testdaten](validation/player_packages.json) trennen
die Prüfungen im Menü und auf dem Server. Der Test allein belegt keine
Installation in den regulären Spielordnern.

## Nachladen und Munition

Die Type 25 erhielt im ersten Versuch trotz vorhandener Tondateien
keine hörbaren Magazinwechsel. Die Verknüpfungen zu den einzelnen
Ereignissen der Handbewegung fehlten. Im isolierten Spiel sind jetzt
Herausziehen und Einsetzen hörbar. Bei der G36C und M1911 bestätigte
die Gegenprobe, dass die zu den MW2-Handbewegungen gehörenden
Geräusche der M4 und USP funktionieren. Bei den übrigen Waffen wurden
die Verknüpfungen technisch geprüft. Das ersetzt keine vollständige
Hörprüfung jeder Variante.

Die Type 25 startet mit 30 Schuss und 60 in Reserve. Mit erweitertem
Magazin sind es 40 und 50. Plünderer Pro füllt bei beiden die Reserve
auf 180. Die maximalen Vorräte hängen von der jeweiligen Waffe und
ihrem Standardmagazin ab. Die Prüfung umfasst 1.742 Waffenausgaben
an Bots sowie 264 Nachladevorgänge mit Kontrolle der jeweils anderen
Waffe. Alle 79 gemessenen Originalvarianten blieben unverändert.

Bei L118A, L96A1, MSR und Ballista wird lokal nach dem letzten Schuss
zuerst das Magazin gewechselt, dann der Verschluss betätigt. Bei der
L118A stimmen im Testbild die Handbewegung und der Wechsel der Anzeige
überein. Das lokale Paket benötigt die bereitgestellte MW2-Datei.
Ohne sie bleibt in der öffentlichen Fassung ein früherer Munitionswechsel
bei diesen vier leeren Waffen. [Messwerte](validation/reload.json)

Vor der Korrektur ignorierten die Zusatzwaffen die schnellere
Nachladebewegung von Fingerfertigkeit. Jetzt erhält die Type 25 die
Munition mit diesem Perk nach 0,80 statt 1,50 Sekunden, die G36C nach 0,70
statt 1,35 Sekunden. Die beiden MW2-Kontrollwaffen blieben unverändert.
Beim Abbruch vor dem Einsetzen blieben ein Schuss im Magazin und 60 in
Reserve. Nach dem Einsetzen waren es 30 und 31.

## Standard-IW4x mit vollständiger ursprünglicher Waffenliste

Die [Messwerte](validation/standard_inventory.json) betreffen den Stand
mit 69 zusätzlichen Waffen, 290 Einzelaufsätzen und 225 Aufsatzpaaren.
Der verbundene Testclient bestätigte alle 584 Waffenvarianten und die
passende Magazingröße. Auch die 111 geprüften ursprünglichen Waffen am
Listenende und in Stichproben davor waren auswählbar. Bei 56 Prüfungen älterer Klassen
blieben die ursprünglichen Waffenplätze erhalten. Die Dragunov und
die AK-47 Classic mit Schalldämpfer und erweitertem Magazin behielten
beim Ablegen und Aufheben die richtige Munition. Die Installation verwendet
weiterhin die regulären IW4x-Programmdateien.

Im isolierten Eingabetest bei 3440 × 1440 erreichte das Mausrad nach zehn
Schritten die Type 25. Die Auswahl von FMJ und erweitertem Magazin
funktionierte in beiden Reihenfolgen. Ein unzulässiger zweiter Aufsatz
ließ die gültige Auswahl bestehen. In GTNW auf Shipment Long übernahm
das Spiel die eigene Klasse mit SCAR 5.56 beim Beitritt und die
Standardklasse mit FAMAS beim nächsten Spawn. Das gemeinsame Specialist-Paket
blieb aktiv.

## Elf weitere leichte Maschinengewehre und Originalgeräusche

Die [Messwerte](validation/light_machine_guns.json) umfassen je Server
121 Freischaltgrenzen, 1.652 Katalogeinträge, alle 672 aktiven
Konfigurationen und 154 Klassen mit 308 Nachladevorgängen. Die Bots
zogen auf der höchsten Stufe alle 80 Zusatzwaffen. Bei der Ausgabe
wurde die Munition 1.344-mal mit und ohne Plünderer Pro geprüft.

Bei 76 Waffen prüfte der Server den Zeitpunkt, zu dem sich die
Magazinfüllung ändert. Die vier Fälle waren ein teilweise gefülltes
und ein leeres Magazin, jeweils mit und ohne Fingerfertigkeit. Alle
304 Zeiten stimmten auf beiden Servern bis auf den Spieltakt von
50 Millisekunden. Das Einlegen einzelner Patronen wurde separat geprüft.

Der isolierte Spielclient bestätigte 374 Schritte bei 1280 × 720 und
1024 × 768. Dazu gehörten gesperrte Waffen, Auswahl bis zum letzten
Eintrag, Speichern und Rückkehr. In zwei GTNW-Partien auf Shipment Long
mit 3440 × 1440 funktionierten die linke Seite der Team- und Klassenzeilen,
der Weg über die Waffengattung zur HAMR, die Wüstentarnung und der
Klassenwechsel während des Spiels. Beim nächsten Spawn blieb das
Support-Paket des Spielers erhalten.

Für alle elf Waffen gab es Schuss- und Nachladeversuche mit offener
Visierung sowie mit Rotpunkt und erweitertem Magazin. Geprüft wurden
auch die abgelegten und von Bots getragenen Waffen mit und ohne Optik
sowie acht normale und drei finale Killcams. Die Kimme der HK21 verdeckte
anfangs zu viel vom Bild. Die M60 erhielt ein eigenes Klappvisier.
Bei der PKP gab der versetzte Tragegriff den Blick auf das Korn frei.
Für die drei geänderten Waffen folgten weitere Spielszenen und sechs
Wiederholungen. Die LSAT hat ein festes Display. Die HAMR hat bei den
ersten sieben Schüssen weniger Rückstoß und eine feste Feuerrate.
Der abschließende Vergleich mit allen Vorbildern bleibt offen.

Mit dem ersten Satz Visierungen luden alle 85 Karten. Nach dem Laden
belegte Paris 3.607 von 4.096 Materialplätzen und Nightshift 1.926 von
2.400 Waffenplätzen. Auf beiden Servern gelang der Wechsel mit
`devmap` von Yemen nach Rust. Beim letzten Durchgang mit überarbeiteten
Visierungen bestätigte der verbundene Client 672 Zusatzvarianten und
111 MW2-Varianten. Die Dragunov und die AK-47 Classic behielten beim
Ablegen und Aufheben ihre Munition. Mit den regulären Spielskripten
und 16 Bots gelangen der Beitritt auf Resistance und der Kartenwechsel
nach Underground.

Das optionale lokale Paket enthält 114 Geräusche aus den bereitgestellten
Dateien. Zwei Aufnahmen auf Rust enthalten die Type 25, HAMR, QBB LSW und
LSAT. Die vier BO2-Schussgeräusche ließen sich in der Ausgabe des
isolierten Spielclients nachweisen. Beim Nachladen waren die zu den
MW2-Handbewegungen gehörenden Magazin- und Gurtgeräusche hörbar.
In aufeinanderfolgenden Testbildern sank die Reserve von 60 auf 57,
150 auf 148, 150 auf 147 und 100 auf 96 Schuss. Der Mitschnitt meldete
keine Tonaussetzer. Geprüft wurde die Perspektive des Schützen bei
diesen vier Waffen. Eine vollständige Hörprüfung aller Geräte, Entfernungen
und Abbruchfälle steht noch aus.

## Klassenwahl beim Beitritt und während der Partie

Im [Vergleich vor und nach der Korrektur](validation/class_choice.json)
ließen sich drei Ursachen für eine geschlossene Auswahl ohne Einstieg
oder mit einer falschen Klasse nachstellen.

* Trifft die Auswahl gleichzeitig mit einer Profilantwort ein, kann das
  Spiel die Auswahl übersehen. Nur eine übersehene, weiterhin gültige Wahl
  wird nach einem Serverbild einmal erneut an das normale Menü gemeldet.
* Bei zwei Auswahlen im Abstand von 100 Millisekunden kam früher die erste
  Klasse zum Einsatz. Jetzt gilt die zuletzt bestätigte Wahl, selbst wenn
  die Daten der ersten Klasse noch unterwegs sind.
* War die Klasse vor dem ersten Einstieg schon vermerkt, verwarf das Spiel
  einen erneuten Klick auf dieselbe Klasse. Bei erlaubtem Einstieg kann
  dieser Klick jetzt den ersten Spawn auslösen.

Über den Einstieg entscheidet weiterhin das Spiel. Beim späten Beitritt
auf Sub Base in Suchen & Zerstören blieb der Spieler bis zum Rundenwechsel
Zuschauer. Er wechselte noch in der Zuschauersicht von Klasse 4 auf 3
und startete in der nächsten Runde mit der Type 25.

Nach dem Neustart bestätigte der Server Prestige 10 im Testprofil.
Jede der 15 eigenen und fünf vorgegebenen Klassen lieferte nach einem
Klick die erwartete Waffe. Mit zwei aktiven eigenen Klassen lösten die
13 übrigen Plätze keine unbeabsichtigte Auswahl aus. Beim Speichern
und Auswählen in GTNW blieb die M4 bis zum Tod aktiv. Beim nächsten
Spawn kam die HAMR mit demselben Support-Paket zum Einsatz. Im Testprofil
fehlten allerdings die Namen der letzten fünf eigenen Klassen im Menü.

## Sichtbare Namen bis zur letzten Klasse

Die Spielversion unterstützt 15 eigene Plätze, hat aber nur zehn
vordefinierte Klassennamen. Bei leerem Namen ergänzt die Anzeige jetzt
die Platznummer in der Sprache des Spiels. Erst beim Öffnen im MW2-Editor
speichert das Spiel diesen Titel, sofern der Name leer ist. Eigene
Bezeichnungen bleiben erhalten. Der [erneute Test](validation/class_labels.json) umfasste die
letzte Klasse im Hauptmenü bei 1024 × 768 und 3440 × 1440 sowie den
Editor während der Partie bei 1280 × 720. Nach dem Zurückgehen blieb der
zuletzt angewählte Platz markiert. Im Spiel erreichten alle 20 Auswahlen
wieder mit einem Klick die passende Ausrüstung beim nächsten Spawn.

Beim erneuten Start waren der neue Titel für Platz 15 und der eigene
Name auf Platz 12 gespeichert. Platz 13 und 14 waren weiterhin unbenannt.
Auch in der Ein-Mann-Armee erschien die letzte Klasse. Abbrechen ließ
die aktive Ausrüstung unverändert. Alle Versuche liefen in Testprofilen.

## Mehr Platz für Waffen und Aufsatzkombinationen

Der optionale [gemeinsame IW4x-Stand](Inventory.md) erhöht die Grenze
von 2.400 auf 3.072 Waffeneinträge und überträgt die Waffennummer mit
zwölf Bit. Der bisherige Übertragungsweg konnte trotz des größeren
Speichers nur die Nummern 0 bis 2.047 darstellen. Das neue Protokoll
17051 verlangt dieselbe Version auf beiden Seiten. Ein normaler IW4x-Client
und ein solcher Server sind untereinander inkompatibel.

Für einen [Belastungstest](validation/inventory.json) lagen auf Rust
2.564 Definitionen im Speicher. Die zusätzlichen 320 Testeinträge wurden
danach wieder entfernt. Die Dragunov hatte nach Schießen, Nachladen,
Ablegen und Aufheben zehn Schuss im Magazin und 19 in Reserve. Die AK-47
Classic mit Schalldämpfer und erweitertem Magazin hatte 45 und 42.
Beide Male kam nach dem Tod wieder die vorgesehene FAMAS zum Einsatz.

Mit dem normalen Waffenbestand bestätigte der verbundene Testclient
992 Konfigurationen. Dabei stimmte die Magazingröße in jedem Fall.
Zu den 80 Grundvarianten kommen 334 einzelne Aufsätze und 578
Aufsatzpaare. Alle 111 geprüften MW2-Kombinationen ließen sich auswählen,
auch die AUG mit Vollmantelgeschossen und Wärmebildvisier, an der der
frühere Test gescheitert war. Ein verbundener Client und 16 Bots
wechselten ohne Testskripte von Resistance nach Underground. Mit 17
belegten Plätzen kamen 84 bzw. 118 Serverantworten an.

Bei einem Zusatzversuch auf Rust fehlte zunächst der Hinweis zum
Aufheben der AK-47 Classic im Container. Auf freier Fläche gelangen
beide Aufnahmen. Das Versetzen eines abgelegten Gegenstands per
Testskript ergab wechselnde Resultate. Die direkte Gegenprobe im
unveränderten IW4x r5562 und im erweiterten IW4x verlief gleich.
Die versetzte AK konnte der Spieler aufnehmen, die anschließend
versetzte Dragunov an keiner der beiden Positionen und auch nach
dem Versetzen nach draußen nicht. Damit ist für diesen Fall kein
Unterschied der beiden Versionen belegt.

In der Abschlussprobe blieben beide Waffen dort liegen, wo sie aufkamen.
Im Container und draußen gelangen alle vier Aufnahmen auf Anhieb.
Magazin und Reserve blieben erhalten. Warum der erste Hinweis fehlte,
ist offen. Das Spiel hebt die Waffe weiterhin nur auf Anforderung auf.

Der zweite Namenstest berücksichtigt das IW4x-Präfix
`* ` vor belegten Namen. Bereits das erste Hauptmenü des normalen
Testclients lieferte beide Namen und die beiden leeren Werte. Die
Prestige-Abfrage ergab dort noch keine 10. Im geladenen Klassenmenü
bestätigte der Eingabetest am selben Testprofil auch die Prestige-Stufe.
Auf Platz 12 blieb „Frost“ stehen, 13 und 14 blieben leer und auf 15
stand „Custom Class 15“. Das Spiel trägt den lokalisierten Standardnamen
nur beim Öffnen einer leeren Klasse zum Bearbeiten ein.

## Sieben weitere Schrotflinten

[Messdaten](validation/shotguns.json) und [Freischaltstufen](Arsenal.md#additional-shotguns)
gehören zur Version mit 3.072 Waffenplätzen und Protokoll 17051. Über
„Sekundärwaffen“ sind USAS 12, KSG 12, S12, Olympia, HS10, KSG und M1216
erreichbar. Die MW3-KSG verschießt Schrot. Die BO2-KSG verschießt ein
einzelnes Geschoss. Beide laden hinter dem Griff nach. Die Flinten
verwenden wie die übrigen MW2-Sekundärwaffen feste Oberflächen.

Beide Testserver haben je 1.060 Konfigurationen, 167 Waffenpaare,
2.120 Munitionsausgaben und 348 Nachladeabläufe mit Zeitmessung bzw.
Einzelschritten geprüft. Die Zufallsauswahl zog im englischen Lauf alle 87 Profile,
im deutschen 86. Die Executioner war dort in der gezielten Prüfung
enthalten. Auf allen 85 Karten passten die Daten in die
vorgesehenen Speicherbereiche. Paris hatte noch 471 Materialplätze frei.

Beim Test der KSG war die Wartezeit für neun einzelne Patronen zu kurz.
Die Prüfung richtet sich jetzt nach der Zahl der fehlenden Patronen.
Die Obergrenzen der Reserven von USAS 12 und S12 sind auch mit großem
Magazin wirksam. Die Anzeige bei beiden Waffen und der M1216 folgt dem
Einsetzen des Magazins. Im Spiel habe ich die Position der Hand an der
M1216 und den Durchblick durch die Visierung der USAS 12 korrigiert.
Die Bewegungen der Hände beruhen auf angepassten MW2-Animationen.
Bei der M1216 bildet ein Viererstoß den Wechsel zwischen vier Röhren ab.
Die Drehstellung bleibt beim Waffenwechsel nicht gespeichert.

Die erste BO2-KSG verbrauchte Munition, ohne trotz freier Schussbahn
Schaden zu verursachen. Zwei Projektile konnten dagegen aus der Hüfte
doppelten Schaden anrichten. Jetzt nutzt die KSG die Einzelschussberechnung
der Engine. Mit allen elf Aufsatzvarianten verbrauchten 44 Schüsse aus
der Hüfte oder über die Visierung je eine Patrone. Der Testgegner verlor
jedes Mal 147 Lebenspunkte. Stopping Power war dabei deaktiviert.

Ein verbundener Client bestätigte alle 1.060 Konfigurationen und die
Magazingrößen. 111 originale Waffenvarianten dienten zum Vergleich.
Schießen, Nachladen, Aufheben und Wiedereinstieg wurden getrennt geprüft.
Der Kartenwechsel von Paris zu Underground gelang mit 16 Bots und
ohne Testskripte im Spielpaket.

Im Klassenmenü liefen 224 Prüfschritte in zwei Seitenverhältnissen.
Im endgültigen Textstand erreichten Mausrad und Pfeile den letzten
Eintrag in 3440 × 1440 und 1024 × 768. Die M1216 öffnete die Aufsätze
erst nach Freischaltung. Im GTNW-Test mit temporärem Profil blieb nach
„Speichern und auswählen“ das aktuelle M4A1 bis zum Wiedereinstieg in
der Hand. Danach erschienen Type 25 und M1216. Das Support-Paket
blieb bei allen vier Kontrollen erhalten.

Die optische Prüfung umfasste 14 Ansichten mit und ohne Aufsätze,
die anderen Spieler, fallengelassene Waffen sowie reguläre und finale
Killcams. Vier getrennte Tonaufnahmen stammen aus dem Testclient.
Im Ton sind unter anderem die vier M1216-Schüsse und die drei
unterschiedlichen Geräusche beim Weiterdrehen, Herausnehmen und
Einsetzen nachweisbar.

Bei einem Hänger von ungefähr fünf Sekunden ging im Test ein kurzer
Schussbefehl verloren. Der Client zeigte Nachladen, während der Server
noch eine Patrone im Magazin führte. Im Wiederholungslauf stimmten
Schüsse, Munition und Nachladen überein. Zwei Kartenwechsel nach
Rundenende benötigten ebenfalls mehr Zeit. Beide Wiederholungen mit
längerem Zeitfenster zum Laden liefen durch. Die Zeitwerte für Schüsse
und Nachladen blieben bei den Wiederholungen unverändert.

## Startseite, Multiplayer und Mod-Auswahl

Die [Prüfdaten](validation/frontend.json) trennen den Menütest mit
simulierten Eingaben vom Start der fertigen Spielversion.

* Ein direkter Start von `iw4x.exe` lädt `mp_bots`. Das Bearbeiten von
  Klassen und Abschussserien ist vor dem ersten Beitritt möglich. Unter
  „Mods“ wechselt ein Klick oder die Eingabetaste zur markierten Mod.
  „Entladen“ öffnet das normale Profil. Ein Grafikneustart aktiviert die
  Bot-Mod anschließend nicht erneut. Die beiden Profilstände bleiben
  getrennt. Der normale Server startet weiterhin über `Start-Server.ps1`.
* Die Startseite verwendet den vorhandenen MW2-Schriftzug. Das Bild der
  Soldaten entstand aus der zugesandten Vorlage und einem Einzelbild des
  Videos. Die überarbeitete Bilddatei hat 1935 × 812 Pixel. Die Darstellung
  im Spiel wurde auch in 3440 × 1440 geprüft. Die Datei ist eine
  Rekonstruktion. Das hochaufgelöste Originalbild aus BO2 fehlt.
* Für die Musik stimmen fünf verglichene Abschnitte der MP4 mit dem
  FLAC-Titel aus der bereitgestellten BO2-Soundbank überein. Das Spiel
  verwendet die 48-kHz-Stereoaufnahme. Der Übergang nach 110,4 Sekunden
  liegt in der isolierten Testaufnahme. Alle 25 Messfenster vor und nach
  dem Übergang ergaben denselben Zeitversatz.
* Die Erde dreht sich alle zwei Minuten einmal. Die Beleuchtung schätzt
  aus 139.106 Orten, Bevölkerungsgröße und Ortszeit, wo viele Menschen
  wach sein dürften. 48 Vergleiche der Zeitverschiebung an zwölf Orten
  einschließlich Sommerzeitwechsel stimmen. Die Simulation läuft offline.
  Sie misst weder Schlaf noch Spielerzahlen. Die aktuelle Zeittabelle
  reicht bis 2050. Neue Beschlüsse zur Ortszeit erfordern eine Aktualisierung.
* Die Prüfung im Spiel umfasste 4∶3, 16∶9 und 3440 × 1440. In der Lobby
  und bei der Klassenauswahl rückt die Erde aus dem Textbereich. Nach
  einem Grafikneustart blieb sie sichtbar. Andere Mods behalten ihre
  eigene Menügestaltung.

[Bedienung, Datenquellen und Bildauftrag](Front_end.md)

### Direktbeitritt und Final Killcam als Zuschauer

* Bei zwei Kaltstarts lag zwischen dem Verbindungsbefehl und dem Laden
  des Menüs jeweils mehr als elf Sekunden. Dadurch konnte die Frist für
  die Profilprüfung vor dem ersten Zugriff ablaufen. Der Direktbeitritt
  wartet jetzt auf das Menü. Die reguläre Profilprüfung bleibt aktiv.
* Im isolierten Spiel trat der Client per Startbefehl ohne Modangabe bei.
  Auf Paris und Underground spielten jeweils 16 Bots. Der Zuschauer blieb
  bis zum Rundenende in der Teamauswahl. Zuvor lagen die Überschrift und
  die Spielerzeilen über der Wiederholung. In 32 geprüften Bildern auf
  Paris und 21 auf Underground blieb die Tabelle ausgeblendet. Vor und
  nach beiden Wiederholungen war sie sichtbar. Der letzte Treffer auf
  Underground kam von einer M79-Granate nach dem Tod des Schützen.
* Auf Rust prüfte ein weiterer Test mit einem beigetretenen Spieler die
  gewöhnlichen Wiederholungen nach KSG- und Type-25-Treffern und die
  abschließende HS10-Wiederholung. 263 automatische Tests bestanden.

[Messwerte zu Start, Musik, Menüs und Killcams](validation/frontend.json)

### Bots bei Pump-, Repetier- und Unterhebelwaffen

* Bots warten nach einem tatsächlich abgegebenen Schuss die Bewegung
  ihrer Waffe ab. Bis dahin löst ein weiterer Feuerwunsch weder einen
  neuen Abzug noch ein zusätzliches Herauslehnen aus. Nach der Bewegung
  entscheiden die Bots erneut, ob sie noch schießen sollen.
* Bei der KSG waren anfangs für vier Schüsse 14 Betätigungen des Abzugs
  nötig. Bei der Ballista waren es 22. In der letzten Messung führten bei
  19 Konfigurationen alle 76 Betätigungen zu einem Schuss. Der Test auf
  Rust rief die Feuerentscheidung alle 50 Millisekunden auf. Er umfasste
  elf neue Waffen mit manuellem Durchladen, sieben Konfigurationen von
  vier vorhandenen Waffen und als Kontrolle die halbautomatische HS10.
* Die Model 1887 begann vorher gelegentlich kurz vor dem nächsten Schuss
  mit vier verbliebenen Patronen nachzuladen. Eine kurze Wartezeit
  verhindert die Überschneidung. Bei zwölf Testfolgen auf drei
  Schwierigkeitsstufen kam jeder der 48 Schüsse beim ersten Versuch.
  In einer Feuerpause lud die 1887 nach 1,75 Sekunden nach, mit leerem
  Magazin nach 0,5 Sekunden. Beim Wechsel zur USP blieb sie im Holster.
  Bei der Akimbo-Prüfung mit und ohne Vollmantelgeschosse blieben links
  und rechts jeweils drei von sieben Patronen. Die USP-Kontrolle verbrauchte
  ebenfalls vier je Hand.
* Acht Pistolen waren auf zwei Botstufen nach dem Ziehen beim ersten
  Abdrücken schussbereit. Einmal musste der Test vor Beginn der Messung
  die DSR-50 erneut auswählen, weil die vorige Pistole noch aktiv war.
* Die Schussmessungen erfassen Eingaben und tatsächlich ausgelöste Schüsse.
  Sie erlauben keine Aussage über die Trefferquote oder die Gewinnchancen.
  Schaden, Kadenz der Waffen, Munitionsvorräte und Spielersteuerung
  blieben unverändert. 264 automatische Tests bestanden.

[Messwerte zu Abzug, Waffenwechsel und Nachladen](validation/bot_actions.json)

Auf Paris und Underground blieben 16 Bots und der isolierte Client
über den Kartenwechsel verbunden. Die abschließende Partie lief ohne
Testskripte im Modarchiv. Ihre 38 Abschüsse enthielten keine der hier
gemessenen Repetierwaffen. Der Nachweis der Abzugszeiten stammt aus den
gezielten Tests auf Rust.

## MP5, MP9, SCAR und schwere Abschussserien

[Messwerte zu Ausrüstung und Abschüssen](validation/field_motion.json)

* MP5, MP9, SCAR-L und SCAR-H 30 haben eigene Modelle. Die Hände an den
  getragenen Maschinenpistolen sitzen jetzt am Griff. Bei der MP9 blieb
  die Mündung beim Anlegen frei. Die 134 Rückmeldungen aus der Klassenwahl
  in 4:3 und 16:9 decken auch gesperrte Waffen, Aufsätze, Abbruch, Speichern
  und erneutes Öffnen ab. MP5 und beide SCAR haben je eigene Tarnungen.
  Für die MP9 als Sekundärwaffe gibt es diese Auswahl nicht.
* Zwei Testserver prüften auf Deutsch und Englisch je 1.060 Varianten.
  Bei der zufälligen Auswahl kamen auf beiden alle 87 Zusatzwaffen vor.
  Sechs normale Killcams und zwei Schlusskameras zeigten die richtige
  Waffe, darunter Varianten mit Aufsätzen.
* Der MW2-Anzug aus Spec Ops war beim normalen und beim aufklärenden
  Juggernaut sichtbar, auch in der Wiederholung. Der Aufklärer hat
  Funkgerät und Schild. Die Ego-Ansicht verwendet weiter die Klassenhände.
  Nach dem Tod kehrte jeweils die gewählte Klasse zurück. Die Prüfung
  umfasste außerdem zehn vorherige Ausrüstungen, 24 Außenansichten und
  32 gezielte Treffer. Der separate Radarbereich des Aufklärers bleibt
  für die nächste Überarbeitung offen.
* Die Death Machine dreht die Läufe beim Feuern. Bei der War Machine
  bewegt sich die Munition beim Nachladen mit der Hand. Durch einen
  fehlenden Winkel verletzte zuvor nur ein direkter Treffer den Gegner.
  Mit dem korrigierten Winkel ergaben die Tests in rund 32 Einheiten
  Abstand 149 bis 150 Schaden und in 86 Einheiten Abstand 103. Außerhalb
  der Reichweite blieb es bei null. Die Schlusskamera folgte der Granate
  auch nach einem tödlichen Treffer durch die Druckwelle.
* Vor der Korrektur von Griff und Explosionswinkel luden alle 85 Karten
  mit insgesamt 35.388 Wegpunkten. Die Prüfung erfasste die Trefferzone
  des Hundes und den Kartenstart. Sie wiederholt keine kompletten
  Spielpartien in allen Modi. Der abschließende Test ohne Prüfskripte
  umfasste Paris, Underground und den Wechsel dazwischen.
  269 automatische Tests und der separate C++-Test bestanden.

## Absturz beim Laden größerer Karten am 27. Dezember

Mit dem bisherigen Client- und Serverpaar brach die Modellregistrierung auf Paris, Terminal und Highrise ab. Das ließ sich auch beim direkten Kartenstart in einer isolierten Installation auslösen. Die letzte Protokollzeile zur Skriptinitialisierung benannte die zeitlich letzte Meldung. Die Fehleraufzeichnung im Testserver zeigte anschließend einen ungültigen Zugriff bei der Suche nach einem freien Modellplatz. Die Konfiguration erlaubte 1.024 Plätze, die Suche konnte darüber hinauslaufen. Die Korrektur stimmt die Suche und die [Netzwerkbelegung](Inventory.md#model-registration-on-busy-maps) auf 2.304 Modellplätze ab. Das Waffenlimit bleibt bei 3.072.

Der korrigierte Server mit Protokoll 17052 erreichte mit 16 Bots alle Karten beider Folgen.

* Paris, Rust, Terminal, Underground und wieder Paris
* Toujane in Suchen und Zerstören, Highrise in Herrschaft, Paris in Sprengkommando und wieder Toujane in Suchen und Zerstören

Ein gesonderter englischer Testclient blieb beim Wechsel von Terminal auf Paris mit dem deutschen Server verbunden. Die erfolgreichen Übergänge bestätigen die Korrektur dieses Fehlers. Für die Abbrüche der regulären Sitzung lag kein vollständiges Speicherabbild vor. Weitere Ursachen bleiben möglich.

## Serienauswahl, Bombenziele und Serverdiagnose am 27. Dezember

### Auswahl und Vergabe

Im englischen Spielclient ließ sich der Verlust der Auswahl reproduzieren.
Nach dem dritten Haken zeigte Assault die neuen Symbole. Escape verwarf
die drei Einträge. Beim erneuten Öffnen und beim nächsten Spawnen erschien
die vorherige Auswahl. Der Fehler lag vor der Vergabe der Belohnung.

* Escape und „Back“ speichern jetzt eine geänderte Auswahl mit drei Einträgen.
  „Apply Package“ bleibt verfügbar. Ein bloßer Besuch, eine abgebrochene
  Freischaltung oder weniger als drei Einträge ersetzen den Satz nicht.
  Die Auswahl gilt für alle Klassen beim nächsten Spawn.
* Der Test mit 1.280 × 720 und Escape sowie der mit 1.024 × 768 und
  Mausklick übermittelten jeweils genau eine Speicheranforderung.
  Beim ersten Leben blieb die bisherige Auswahl aktiv. Nach dem Respawn
  erschienen Hellstorm, Dragonfire und Reaper bei 6, 8 und 9 Punkten
  jeweils in der Anzeige und im Vorrat. Der Test schrieb Punkte über
  die reguläre Zählfunktion gut. Die Serien wurden dabei nicht abgefeuert.
* Nach dem Neustart beider Testprozesse trug eine andere Klasse sofort
  denselben Satz. Eine anschließend mit zwei statt drei Einträgen
  geschlossene Änderung löste keine Speicherung aus. Alle drei Belohnungen
  wurden erneut vergeben. Die sechs Klassendateien und die Kaufhistorie
  blieben in allen vier Durchläufen bytegleich.

### Wege an Bombenkisten

Der [Kartenbericht](validation/bomb_routes.csv) enthält die jeweils
85 im privaten Server geladenen Karten für Suchen und Zerstören,
Sprengkommando und Sabotage. Die Prüfung umfasst 510 Standorte.
Die Zahlen beziehen sich auf gerichtete Verbindungen. Hin- und Rückweg
zählen einzeln.

| Modus | Angepasste Standorte | Umgeleitete Verbindungen | Versetzte Punkte | Neue Punkte | Geprüfte Verbindungen an den Änderungen |
|---|---:|---:|---:|---:|---:|
| Suchen und Zerstören | 78 | 451 | 74 | 787 | 4.373 |
| Sprengkommando | 90 | 532 | 65 | 947 | 5.430 |
| Sabotage | 89 | 496 | 80 | 958 | 5.214 |

Jeder Modus startete mit 35.388 Wegpunkten. Die Anpassungen liegen im
Arbeitsspeicher der Runde. Die von Hand bearbeiteten Wegpunktdateien
bleiben unverändert. Die Laufwege an den neuen und versetzten Punkten
bestanden die Kollisionsprüfung mit dem Spielerkörper. Von allen Punkten
führte weiter ein Weg zurück. Die Prüfung der Erreichbarkeit erfasst
keine vorübergehenden Hindernisse durch andere Spieler.

Auf Toujane lagen die Punkte 5 und 6 in den beiden Bombenkisten.
Mit der Umleitung konnten Testbots an beiden Zielen die Bombe legen und
entschärfen. Zuvor konnten Bots nach einer Entschärfung dem ausgeblendeten
Auslöser unter die Karte folgen. Die neue Zielprüfung verwirft diesen
Auftrag. Bei der Sabotage auf Brecourt ist der Einstieg zur Leiter über
eine seitliche Verbindung erreichbar. Der Aufstieg selbst blieb erhalten.

### Diagnose im Testbetrieb

Ein zweiter Serverfehler trat beim Schreiben einer Bot-Momentaufnahme
auf. Der Skriptspeicher hatte Platz für 13.838 weitere Einheiten, der
größte zusammenhängende Block umfasste 64. Für die Zeichenkette mit
844 Byte verlangte das Spiel 128. Die ausführliche Diagnose bleibt im
normalen Spiel ausgeschaltet. Im Testbetrieb schreibt das Skript kurze
Abschnitte ohne Unterbrechung und gibt die temporären Daten vor dem
nächsten Messzeitpunkt frei. Das Protokollformat bleibt gleich.

Auf Frost enthielten 20.743 Zeilen aus einem Test mit 16 Bots insgesamt
3.878 vollständige Momentaufnahmen mit je 43 Feldern. Die längste Zeile
umfasste 900 Byte, die größte einzelne Schreiboperation 336 Byte.
Der Versuch erreichte sein Zeitlimit. Er belegt die Aufteilung und
Lesbarkeit des Protokolls, keine abgeschlossene Partie.

Ohne Prüfskripte und mit ausgeschalteter Bot-Diagnose erreichte der
Testserver mit 16 Bots nacheinander Toujane (S&D), Invasion
(Sprengkommando), Brecourt (Sabotage) und wieder Toujane (S&D).
Auf Brecourt meldete der Server einzelne Verzögerungen bis 21,52 Sekunden.
Er setzte die Runde fort und beantwortete nach dem Wechsel auf Toujane
erneut Anfragen mit 16 Bots. Die automatisierten Tests bestanden in
281 von 281 Fällen.

### Speicher beim Rundenwechsel auf Invasion

Der Belastungstest mit aktivierter Diagnose zeigte eine zweite, unabhängige
Fehlerstelle. Beim erneuten Laden von Invasion wollte IW4x die gesamte
Wegpunktdatei in einem Stück einlesen. Obwohl insgesamt noch 26.294 Plätze
frei waren, passten die dafür benötigten 4.096 Plätze in keinen freien
Block. Der größte freie Block hatte noch 2.048 Plätze.

Der IW4x-Adapter liest nun vollständige Zeilen über den Dateistream ein.
Er prüft die angegebene Anzahl und schließt die Datei vor dem Aufbereiten
der Punkte. Die längste Zeile der 85 untersuchten Karten hatte 95 Byte.
Die Wegpunktdateien bleiben unverändert.

Der Wiederholungstest in Sprengkommando mit 16 Bots und eingeschalteter
Diagnose lud auf Invasion dreimal je 605 Wegpunkte und wechselte anschließend
auf Rust. In 42.522 Protokollzeilen enthielten alle 6.665 Momentaufnahmen
je 43 Felder. Die größte einzelne Schreiboperation umfasste 333 Byte.
Auf Creek las der Server dreimal je 1.023 Punkte ein und erreichte ebenfalls
Rust. Beide Durchläufe blieben ohne den Script-Speicherfehler.

Ein zweiter Serverlauf mit den für den Einbau vorgesehenen Archiven,
ohne Testskripte und mit ausgeschalteter Bot-Diagnose, erreichte Invasion
(Sprengkommando), Toujane (S&D) und erneut Invasion (Sprengkommando).
Die Wechsel wurden nach 50,7 und 91,8 Sekunden beobachtet. Auf jeder
Karte antwortete der Server mit 16 Bots. Die automatisierten Prüfungen
bestanden in 282 von 282 Fällen. Längere Spielsitzungen können weitere
Fehler zeigen, die diese Durchläufe nicht erfasst haben.

## Serien nach einem Neustart am 27. Dezember

Ein Testprofil mit neun offenen Punkten und den drei bestätigten Serien
Hellstorm, Dragonfire und Reaper wurde vor dem ersten Beitritt in 16∶9
geöffnet. Nach der Wahl von I.M.S. für einen Platz, einer Freischaltung
im Hauptmenü und dem Schließen des Spiels vor dem Beitritt enthielt die
4∶3-Vorschau weiterhin die neue Auswahl. Die Anzeige stand wieder bei
neun Punkten. I.M.S. musste erneut bestätigt werden. Abbrechen, Esc und
ein Beitritt änderten weder Kaufdatei noch aktives Paket.

Bei erneuter Bestätigung in der isolierten Partie kam genau I.M.S. hinzu.
Der nächste Beitritt mit diesem Teststand behielt das geänderte Paket und
acht Punkte. Die Dateien für Käufe, Paket und Tarnung blieben bei diesem
Beitritt bytegleich. Die Testkopie wurde danach auf den vorherigen Stand
zurückgesetzt. Keiner dieser Testkäufe gilt im normalen Spiel.

Mit dem Auslieferungsmodul in 3440 × 1440 zeigte die Partie die drei
ursprünglich bestätigten Serien und neun Punkte. Neun kontrollierte
Punktereignisse lösten Hellstorm bei sechs, Dragonfire bei acht und
Reaper bei neun aus. Ein getrennter Serverlauf ohne Testskripte erreichte
mit 16 Bots nacheinander Toujane (S&D), Highrise (Herrschaft), Paris
(Sprengkommando) und wieder Toujane. Beim ersten Anlauf überschritt der
Start die kurze Prüffrist. Mit längerer Startfrist wurden die vier Karten
nach 0, 50,8, 101,3 und 145,1 Sekunden ab der ersten Serverantwort gemessen.

287 automatische Prüfungen und der native Lese- und Schreibtest bestanden.
Der getrennte Test prüfte unter anderem abgeschnittene Dateien, doppelte
Schlüssel, unterschiedliche Prestige-Werte, eine unvollständige Klasse,
einen belegten temporären Dateinamen und eine zweite Dateiverknüpfung.

## Lobby und Ladebilder vom 28. Dezember

Zwischen zwei vollständigen Partien öffnet sich die Lobby für 60 Sekunden.
Die Abstimmung bleibt 55 Sekunden offen. Die beiden Karten samt Modus und
die weiteren Möglichkeiten für „Zufall“ stammen aus der Rotation von
`Start-Server.ps1`. Ein Spieler kann seine Stimme umsetzen. In den letzten
fünf Sekunden steht das Ergebnis fest. Das Startskript und die handgesetzten
Wegpunkte bleiben unverändert.

Beim Test in 3440 × 1440 wechselte die Testperson von Terminal auf Highrise.
Am Ende standen vier Stimmen für Terminal, sieben für Highrise und drei für
„Zufall“. Nach der Anzeige des Siegers startete Highrise mit Herrschaft.
Sechzehn Bot-Identitäten der letzten Lobby ließen sich auf der Folgemap
wieder zuordnen. Drei Bots hatten während der Wartezeit Platz für andere
gemacht. Die Wiedergabe der letzten Abschusskamera und die Auswertung
behalten ihre bisherige Position vor der Lobby.

Eine zweite Serie auf Toujane prüfte drei Runden Suchen und Zerstören mit
Seitenwechsel. Im ersten Versuch gingen die Merkmale der Bots beim Wechsel
verloren. Die Korrektur erhält sie in den Rundendaten. Im Wiederholungslauf
blieben die 16 Identitäten über beide Wechsel erhalten. Es gab eine einzige
Lobby über genau 60 Sekunden. Fünf Stimmen für Crossfire, fünf für Matmata
und eine für „Zufall“ führten per Los zu Matmata mit GTNW. Dort kamen alle
16 Bots vom Ende der Lobby mit ihren Merkmalen an.

Die frühere Ladeansicht ließ auf dem 3440 × 1440 großen Bildschirm in Rust
links und rechts je 440 Pixel des vorherigen Menüs stehen. Für alle 85 Karten
gibt es jetzt zwei lokal gerenderte Ansichten mit gleicher Kameraposition.
Die zweite Projektion zeigt bei 32:9 mehr von der Spielwelt. Die Auswahl
und der Bildausschnitt richten sich nach dem tatsächlichen Seitenverhältnis.
Die Geometrie bleibt erhalten. Der Rand einer Aufnahme kann je nach Format
außerhalb des sichtbaren Bereichs liegen. Die Kameraliste steht in
[briefing_views.csv](validation/briefing_views.csv).

Der Vergleich mit der vorgesehenen Projektion über einen mittleren Streifen
des Bildes passte bei allen 29 Stichproben auf Rust mit 1024 × 768, bei
19 mit 2560 × 720, bei zehn mit 3440 × 1440 und bei 18 auf Highrise mit
3440 × 1440. Dazu kamen Sichtprüfungen ganzer Bilder und die rechnerische
Prüfung von 110.222 Breiten- und Höhenpaaren. 32:9 lief in einem eigenen
Testfenster mit 2560 × 720. Eine physische Anzeige mit 5120 × 1440 wurde
nicht getestet. Die breite Projektion verwendet 3440 gespeicherte Bildpunkte
pro Zeile und hat deshalb auf einem solchen Bildschirm weniger horizontale
Details als ein dort direkt gerendertes Bild.

Bei einer längeren Aufnahmeserie meldete der Testclient einen Verlust des
Grafikgeräts. Der separate Server blieb erreichbar. In kürzeren Serien
mit begrenzter Bildrate gelangen auch die ausstehenden Karten. Der einzelne
Vorfall beim Aufnehmen ist kein Beleg für die Ursache früherer Serverfehler.

Für den Menütest mit verkürzter Lobbyzeit wurde die zweite Testklasse von
Spectre auf MP5 umgestellt. Die Python blieb erhalten. UAV, Hellstorm und
Dragonfire ersetzten im Test Hellstorm, Dragonfire und Reaper. Nach ESC und
dem Kartenwechsel gab der Server die neue Zusammenstellung aus. Diese
Änderungen betrafen nur das isolierte Profil.

Bei zwei Klicks im Abstand von 750 ms ging zunächst die zweite Stimme
verloren. Der Client prüft jetzt die bestätigte Wahl und wiederholt bei
Bedarf höchstens zweimal die jeweils letzte Anfrage. Im Wiederholungslauf
bestätigte der Server nacheinander Terminal, Highrise, „Zufall“ und
Highrise. Die letzte Änderung verschob den Stand von 5/5/5 auf 5/6/4.
Das Menü zeigte Highrise mit Herrschaft als Sieger. Der gesonderte
C++-Test für die Rückmeldung prüfte auch ungültige Eingaben, die gesetzte
Sperre, das Verlassen der Lobby und die Begrenzung der Wiederholungen.

Mit der Auslieferungsversion bestanden alle 297 automatischen Prüfungen.
Der getrennte Server ohne Testskripte erreichte bei abgeschalteter Lobby
Toujane (S&D), Highrise (Herrschaft), Paris (Sprengkommando) und wieder
Toujane nach 0, 49,3, 100,5 und 152,9 Sekunden seit der ersten Antwort.
Bei eingeschalteter Standardlobby mit der unveränderten Vorschau des
Startskripts folgte auf Toujane nach 96,6 Sekunden Crossfire mit
Sprengkommando. In beiden Läufen erreichte jede Karte 16 Bots. Die Zeiten
gelten für verkürzte Partien und enthalten Spiel- und Ladezeiten.
Die Engine kennzeichnet `sv_mapRotationCurrent` als veraltet. Der
geprüfte Build verarbeitet die einmalige Auswahl weiterhin.

## 28. Dezember 2026 – Handbewegungen und Ton aus MW1 und Black Ops

Die erste Gruppe umfasst elf Waffen aus MW1 und 26 aus Black Ops. Der
[Einzelnachweis](validation/weapon_motion.csv) unterscheidet den eingestellten
Zeitpunkt der Munitionsgutschrift von den gemessenen Zeiten ab Eingabe.
Beim Leertest kommt zunächst der letzte Schuss, beim Einzelpatronenladen
die gesamte Folge bis zum vollen Magazin hinzu. Deshalb ist die zweite
Zeit oft länger als die eigentliche Nachladeanimation.

* Die 37 Waffen belegen 443 der 1.093 Kombinationen. Alle 443 Definitionen
  haben die geprüften Zuordnungen. Der lokale Bau ergänzt 450 Bewegungen
  und 548 Tonzuordnungen mit 838 Aufnahmen bzw. gemischten Varianten.
  Darin sind beispielsweise Ziehen, Wegstecken, schneller Wechsel,
  Sprint, Hüftschuss, gezielter Schuss, Leerklicken und Nachladen enthalten.
* Alle 37 Grundwaffen wurden auf Rust in der Egoansicht gezogen, anvisiert,
  mit einer fehlenden Patrone sowie nach dem letzten Schuss nachgeladen.
  Alle 74 Endstände stimmten. W1200, Stakeout, HS10 und R700 zählten
  einzeln bis 7, 4, 4 und 4 hoch. Die Zeitwerte stammen aus der jeweiligen
  Bildprüfung. Ein erneuter Einzeltest ersetzt die frühere Messung.
* Bei M249 und M60E4 folgt die Anzeige dem Schließen des Deckels.
  Die M60 behält ihren eigenen Zeitpunkt. Bei der Commando führt die
  rechte Hand den Schaft seitlich am Blickfeld vorbei. Bei der RPK liegt
  der Drehpunkt des gebogenen Magazins im Griffbereich der Hand.
* Zu neun Waffen liegen Spieltonaufnahmen aus mehreren Testständen vor.
  Der Vergleich umfasst M4, G3, Commando, Galil, RPK, W1200, M249, Python
  und Olympia. Bei der M249 waren fünf mechanische Geräusche messbar.
  Bei der W1200 ließen sich alle sieben Patronen und das Durchladen
  nachweisen. Der leise Ansatz unmittelbar nach dem Schuss war im
  Spielton nicht eindeutig trennbar. Die übrigen Waffen wurden in dieser
  Serie auf vorhandene und decodierbare Audiodaten geprüft.

Die Bewegungen sind an die IW4-Arme und die Geometrie der jeweiligen
Waffe angepasst. Die Übergänge ins Visier und das Messer bleiben bei
IW4. Bei 21 Waffen liegen passende gedämpfte Schussgeräusche für Spieler
und Umgebung aus dem jeweiligen Quellspiel vor. Bei den übrigen
Schalldämpfervarianten bleiben die vorhandenen gedämpften Paare aktiv.
Beim Kiparis fehlt in der gelieferten Bank der kurze Griffakzent zwischen
Entnahme und Einsetzen. Beide Magazingeräusche und das Durchladen sind
vorhanden. Die übrigen Spiele und die Außen- und Wiederholungsansichten
brauchen eine eigene Prüfung. Die [Bauanleitung](Field_assets.md) hält
die Prüfung auch für zukünftige Waffen fest.

Bei den Kontrollaufnahmen mit Reflexvisier ragten an der MK 46, MK 48 und
LSAT Teile der Montage in den Durchblick. Nach dem Wechsel auf eine
bewegliche Befestigung am Deckel blieben alle drei Durchblicke frei. Die
Visiere klappen beim Nachladen mit dem Deckel hoch. Die frühere fehlerhafte
Zuordnung des Prüfstands für diese drei Waffen hatte im ersten Anlauf nur
Standardwaffen angefordert. Gewertet wurden die neuen Aufnahmen mit der
bestätigten Waffenkennung.

Der deutsche und der englische Testserver mit Protokoll 17052 prüften
jeweils 131 Freischaltgrenzen, 2.073 registrierte Varianten, 594
Tarnungszuordnungen und 1.093 Kombinationen beim Ziehen, Zielen, Schießen
und Nachladen. 81 davon hatten einen begrenzten Feuerstoß. Die unabhängige
Zufallsauswahl der Bots erreichte in 1.093 Ziehungen je Lauf 89 bzw. 90
der 90 Waffen. Alle 90 wurden gezielt ausgerüstet. Pro Sprache stimmten
2.186 Ausgaben von Magazin und Reserve, 346 Nachladevorgänge für 173
Waffenpaare, 332 Magazinprüfungen und 28 Folgen mit Einzelpatronen.
Die Munition der Type 25 wurde im Messraster ab Botbefehl nach 1,50 s
gutgeschrieben, mit Fingerfertigkeit nach 0,80 s.

Zwei ältere Testannahmen fielen dabei auf. Ein Vergleich mit den
unveränderten IW4-Zeiten beanstandete 82 Messungen. Der neue Vergleich
verwendet die angepassten Zeitwerte nur mit dem dazugehörigen lokal
geprüften Paket. Bei 16 Varianten erwartete der Test nur das Verbergen
des Korns. Bei M249, MK 46, MK 48 und LSAT müssen Korn und die getrennt
bewegliche Kimme verschwinden. Beide Tests wurden nach der Korrektur
in beiden Sprachfassungen erneut im Spiel ausgeführt. Alle 303
automatisierten Projekttests bestanden ebenfalls.

Mit dem privaten Waffenpaket durchlief der deutsche Testserver alle 85
Karten der Startliste in fünf Gruppen mit kurzen Team-Deathmatch-Partien.
Alle erreichten vier Bots. Auf jeder Karte wurden der Wegpunktbestand,
die Freigabe des Hundemodells, sein Kopfgelenk und der Treffer am
vorgesehenen Ziel geprüft. Die 1.336 Netzwerkantworten der 85 Karten
enthalten die zusätzlichen Abschlusskarten der Gruppen nicht. Die längste
Zeit zwischen zwei Kartenmeldungen betrug ab Highrise 45,38 Sekunden
einschließlich der kurzen Partie. Der Lauf endete ohne Abbruch,
Skriptfehler oder gemeldete Überschreitung der Ressourcengrenzen.

Im Entwicklermodus meldete IW4x bei 11.303 unterschiedlichen Bildern
eine unbekannte Kategorie. Alle Namen, darunter drei Texturen mit
`crashed_satellite`, kamen auch in vier früheren Läufen über dieselben
Karten vor. Es kam kein neuer Name hinzu. Der Vergleich prüft das
Protokoll. Er belegt nicht, dass jede einzelne Bildfläche sichtbar ist.

Vor dem Einbau folgten zwei Läufe mit der regulären DLL ohne Testskripte.
Mit ausgeschalteter Lobby wechselte der Server von Toujane (S&D) zu
Highrise (Herrschaft) nach 40,4 s, zu Paris (Sprengkommando) nach 89,5 s
und zurück zu Toujane nach 131,1 s. Alle vier Starts erreichten 16 Bots,
247 Antworten wurden aufgezeichnet. Mit der vom Startskript erzeugten
Rotation und aktiver Lobby folgte nach 102,6 Sekunden einschließlich
verkürzter Partie auf Toujane die Karte Crossfire mit Sprengkommando.
Zwischenzeitlich fiel die Belegung bis auf 14 Bots und stieg wieder auf
16. Dieser Lauf ergab 194 Statusantworten, vier Warnungen zu langen
Frames (0,725 bis 3,133 s) und den bekannten Hinweis zu
`sv_mapRotationCurrent`. Keiner der beiden Läufe brach ab.

Der Stand [531f35e](https://github.com/Boxhead78/iw4_bot_warfare/commit/531f35eddeee942d6a9006894dd0e23f2dc741ff)
wurde auf Client und Server installiert. Je drei Moddateien wurden
ausgetauscht, alle sechs vorher gesichert. Die Prüfung bestätigte 64
Installationsziele, 170 zusätzliche Ladeansichten, beide Profile und
neun Spielerdateien sowie Startskript, Startkonfiguration, Kartenmetadaten
und deren Originalkopien. Der reguläre Server blieb aus.

### Suchen und Zerstören auf Toujane – Klasse und Beobachter

Im bisherigen Menü stimmte die Wahl auf dem Server. Die erste Vorschau beim
Öffnen sprang dennoch dreimal auf Grenadier. Das ließ sich mit einer isolierten
Kopie der Spielerdateien nachstellen. Alle 15 eigenen Einträge teilen sich in
der Vorlage denselben Namen, und der Öffnungsbefehl wählte immer die erste Zeile.
Die Zeilen erhalten jetzt ihre jeweiligen Antwortnamen. Der Server meldet nur
dem Besitzer seine bestätigte native Klasse. Beim Öffnen steuert das Menü damit
direkt die passende Zeile an. Es gibt keinen zusätzlichen Klassenwechsel und
keinen Schreibzugriff auf Klassennamen oder die Freischaltungen.

- In `previewOwner54c` erschien vor der nächsten Runde Klasse 4 mit FAMAS Auto
  und Striker. Nach der Wahl von Klasse 2 startete der Spieler mit der Spectre.
  Nach dem Tod zeigte die Vorschau sofort Spectre und Python, während der
  beobachtete Spieler die B23R trug. Die neue Wahl von Klasse 4 kam ebenfalls
  beim Server an. Die getrennten Profilkopien wurden danach wiederhergestellt.
- Im Team-Zuschauermodus von `watchGuns54c` stimmten bei elf kontrollierten
  Wechseln die Waffe des Bots, das sichtbare Modell und die untere Anzeige
  nach dem Ziehen überein. Geprüft wurden AK-47 Classic, Type 25, B23R, Mk 48,
  M40A3, Peacekeeper, Dragunov, PP90M1, AK-74u, LSAT und AK-47 mit zwei
  Aufsätzen. Beim Entziehen der B23R und Ausgeben der AK-47 stand einer von
  229 Messwerten kurz auf 0, während der neue Wert schon übertragen war.
  Die Bilder zeigen die B23R, leere Hände beim Ziehen und anschließend die
  AK-47. Eine dauerhaft falsche Waffe unten ließ sich hier nicht nachstellen.
  Zwei frühere Versuche mit freier Kamera lieferten keine Waffensicht und
  zählen nicht als Nachweis.
- Die Prüfung des letzten Platzes zeigte eine Lücke zwischen Menü und Server.
  In einer isolierten Sitzung mit Prestige 0 konnte eine künstlich eingeblendete
  Klasse 15 bisher als native Klassenauswahl angenommen werden. Jetzt prüft der
  Server den Platz vor der Übergabe an MW2. In `watchSlot15c54` blieben beide
  Versuche gesperrt. In `watchSlotLock54a` öffnete sich die Liste erneut und
  die nachfolgende Wahl von Klasse 3 kam an. Eine vom Spielmodus ausdrücklich
  erzwungene Klasse bleibt möglich.
- Mit einem bereits vor dem Beitritt auf Prestige 10 stehenden Testprofil
  zeigten `watchSlot15e54` und `watchSlot15f54` bei 1024 × 768 die letzte
  Klasse mit Einsatzschild und PP2000. Platz 15 blieb bis nach dem Tod und beim
  erneuten Öffnen erhalten. Das Schild wurde beim Spawn tatsächlich ausgegeben.
  Den Hinweis zum nächsten Respawn blendet jetzt die native HUD-Eigenschaft
  während der Menüanzeige aus. Das Spiel verwaltet weiterhin Text und Zeit.

### Musik beim Rundenstart auf Toujane

Die 18 geprüften Fraktionsdateien im lokalen Spielarchiv und in der
Testkopie sind bytegleich. Die sechs Starttitel sind als Spiel-Aliase
aufgelöst. Die Tonprüfung lief als Prozessaufnahme ausschließlich für den
isolierten Client. Die Messung vergleicht kurze Abschnitte mit der lokal
vorhandenen Musik. Es werden keine Musikdateien verteilt.

| Test auf Toujane | Ergebnis im Spielton |
| --- | --- |
| `musicToujane54a`, Team-Deathmatch | Ranger-Titel beim Einstieg sowie bei der getrennten Kontrollwiedergabe nachweisbar. |
| `musicToujane54sd`, S&D vor der Korrektur | Der Spieler trat als Zuschauer in sein Team ein. Beim nächsten Rundenstart wurde er im selben Serverframe verbunden und gespawnt. Der Anfang des Titels fehlte. Bei der Kontrollwiedergabe 3,7 Sekunden später lag die Korrelation der ersten beiden Ausschnitte bei 0,984 und 0,978. |
| `musicToujane54c` und `musicToujane54release`, S&D | Bei beiden Wiederholungen war der Anfang des Ranger-Titels bereits beim Spawn nachweisbar. Die ersten beiden Ausschnitte erreichten jeweils mindestens 0,979. Die eigens für den Test ausgelöste Kontrollwiedergabe folgt erst danach. |
| `musicToujane54d`, Team-Deathmatch | Die Gegenfraktion bekam ihren eigenen Titel. Beim Respawn 5,3 Sekunden später begann das Stück nicht erneut. |

Der native erste Startaufruf wartet bei einem sofortigen Spawn bis 500 ms
nach der Verbindung zur Runde. Bei späterer Klassenwahl entfällt die Wartezeit.
Tod, Zuschauerwechsel, Verbindungsabbruch und Rundenende beenden den noch
ausstehenden Aufruf. Modus- und Aufgabenansagen laufen unabhängig davon.
Alle fünf Aufnahmen meldeten null Aussetzer. Die Audiositzungen waren bei
Testbeginn bereits aktiv. Die Prüfung umfasst beide Fraktionen auf Toujane.
Für die anderen Karten ist das Verhalten über denselben Spieleinstieg angebunden.
Eine Einzelhörprüfung jeder Kombination steht aus.

### Prüfung des Klassenmenüs vor dem Einbau

`watchSlot15g54` bestätigte im Spiel die letzte eigene Klasse mit Schild und
PP2000. Bei offenem Menü verschwanden die schwebenden A/B-Zielmarkierungen
und die Respawn-Meldung. Die Ziele blieben auf der Pausenkarte verfügbar.
Nach dem Schließen waren Ziele und Rundenhinweis unverändert vorhanden.
Ein vom Client gezeichneter Name eines Teammitglieds blieb in einer Ansicht
schwach durch den Hintergrund sichtbar. Die Profilkopie wurde wiederhergestellt.
308 automatisierte Tests bestanden. In `guardOwner54` antwortete der isolierte
Server 253-mal. Er wechselte mit jeweils 16 Bots von Toujane (S&D) über
Highrise (Herrschaft) und Paris (Sprengkommando) zurück nach Toujane.
Mit der vom Startskript erzeugten Rotation und aktivierter Lobby wechselte
`guardOwnerRooms54` nach 98,8 Sekunden von Toujane zu Matmata (GTNW).
201 Statusantworten, zuletzt 16 Bots. Die geprüften Protokolle enthalten
keine neuen Skript-, Speicher- oder Ladefehler.

Der Stand [1bc4741](https://github.com/Boxhead78/iw4_bot_warfare/commit/1bc4741b4b7522887aa1cc2e73d37cad969f3e21)
wurde in beiden Installationen eingespielt. Gesichert und ersetzt wurden
jeweils das Skriptarchiv und das Klassenmenü. Die Nachprüfung bestätigte
64 Installationsziele, 170 zusätzliche Ladeansichten, alle 48 Kartenadapter,
die ursprünglichen Arenadateien und elf unveränderte Spielerdateien.
Der Server blieb ausgeschaltet. Das Startskript blieb unverändert.

`watchGuns54d` wiederholte mit dem eingebauten Paket die elf Waffenwechsel
nach dem Wechsel in die Zuschauermannschaft bei freier Zuschauerwahl.
Alle elf Vergleiche nach dem Ziehen stimmten. Fünf einzelne Messungen
während des Ausrüstens hatten bereits die nächste Waffe im Spielzustand,
während die vorherige an der Hand entfernt war. Keine dauerhaft falsche
Zuordnung im unteren HUD in dieser Testfolge.

### Zusätzliche Waffen, Ton und Nachladen

Mit dem vollständigen lokalen Paket bleiben alle 37 direkt aus IW3 und T5
übertragenen Profile erhalten. Die übrigen 53 haben jetzt auf die jeweilige
Waffe zugeschnittene IW4-Bewegungen. 556 angepasste Abläufe ergänzen die
450 übertragenen Abläufe. Der Vergleich erfasst 1.093 Kombinationen der
90 Zusatzprofile und 29 bestehende Definitionen aus IW4x einschließlich
GP-25. Die fünf schon vorhandenen Waffen erhalten keinen zweiten Eintrag.
Das geprüfte IW4x-Archiv bleibt unverändert. Die Bedienung der Waffe und
die Bewegung für Anbauteile werden beim Paketbau je Kombination auf
vollständige Zuordnung geprüft.

Für die 53 Profile gibt es 30 einzelne T6-Schüsse mit passender
Waffenbezeichnung, den KSG-Schuss aus T6 auch für die KSG 12 und
22 angepasste Mischungen aus T6-Aufnahmen. Die Zuordnung von MP7 und
AS50 bezeichnet die T6-Aufnahme. Für diese beiden ist die Identität mit
MW3 nicht nachgewiesen. Für sechs der 51 dämpfbaren Waffen dieses Satzes
ist eine individuelle gedämpfte Aufnahme vorhanden. Bei den übrigen
45 verwende ich einen passenden Dämpferschuss und die kurze Mechanik der
jeweiligen Waffe. Leerklicken, Handhabung, Klingenbewegung und Teile des
Nachladens verwenden teils gemeinsame Aufnahmen. Wenn kein eigener
Außenton vorliegt, bildet eine räumliche Abmischung den Ton für andere
Spieler. Sprint, Anlegen und Wechsel verwenden je nach Funktion eine
angepasste oder gemeinsame Bewegung. Für MW3 und BO2 sind das keine
direkt aus diesen Spielen exportierten Bewegungen.

AK-47 Classic, AK-74u, M40A3 und Dragunov nutzen die vorhandenen
Bewegungen mit Effekten aus dem bereitgestellten MW1-Material. Bei der
Peacekeeper kommt der Schuss aus der zusätzlich bereitgestellten
BO2-Patchbank. Magazin und Verschluss sind zeitlich angepasste T6-Effekte.
Bei der AK-74u fällt der Munitionswechsel auf 1.750 ms, bei der
Dragunov auf 1.920 ms und bei der Peacekeeper auf 1.220 ms. Die
Type 25 verwendet 1.487 ms und die MP9 1.242 ms. Teilweises und leeres
Nachladen müssen in IW4 denselben Zeitpunkt unterstützen. Der Ablauf
der Hände ist bei den 53 Profilen im Inneren der Bewegung darauf
abgestimmt. Für W1200, Stakeout und HS10 verwenden beide Felder nach der
ersten Patrone die passende Einsetzbewegung. Die Drehung bei MP7 und
MSMC lässt den Blick auf Griff und Magazin frei.

Bei vier Starts mit den neuen Rohdaten und dem alten Verhalten der
Engine wurden 12 oder 13 Tonverweise beim Laden mit anderen Zeichenketten
belegt. Die dazugehörigen Tondateien waren vorhanden. Die korrigierte
Version hält pro lokaler Tonkennung eine zusätzliche Referenz, solange
die Waffendefinitionen im Speicher bleiben. Wiederholungen und Varianten
erhöhen die Zahl gehaltener Referenzen für denselben Namen und dieselbe
Kennung nicht. Der eigenständige C++-Test prüft 10.000 gültige Namen,
wiederholte Zugriffe, ungültige Namen und den Austausch eines Handles.
Das Netzwerkformat 17052 bleibt erhalten. Der Installer verlangt bei
dieser Kombination das geprüfte Modul auf beiden Seiten.

**Prüfung der Darstellung.** Auf Rust wurden mit fünf vorhandenen und
53 zusätzlichen Waffen Ziehen, Zielen, Teilwechsel und vollständiges
Nachladen durchgeführt. 116 von 116 Abläufen endeten mit dem erwarteten
Magazin und Restvorrat. Bei einzeln geladenen Waffen kam jede Patrone
einzeln hinzu. Beim Bildvergleich habe ich auch den Gurtdeckel,
Trommeln und Magazinsitz kontrolliert. Für MP7 und MSMC sowie die
alternativen Felder von W1200, Stakeout und HS10 gab es einen
Wiederholungstest. Die Stichproben liegen lokal als PNG vor. Die
Zeitangaben in [der Tabelle](validation/weapon_handling.csv) sind
Servermessungen einschließlich Eingabe, Schusspause und Abtastung.
Kein Anspruch auf Bildgenauigkeit bei jedem Einzelbild oder jeder
Aufsatzkombination.

**Wechsel im Spiel.** In der instrumentierten Testkopie auf Rust,
Highrise und Toujane wurden pro Karte 1.124 geladene Waffeneinträge
einschließlich der zwei schweren Serien geprüft. Die 29 vorhandenen
Definitionen, 1.006 angepassten Animationen und 102 unterschiedlichen
Gruppen von Ladebewegungen und Geräuschen waren korrekt zugeordnet.
Alle 1.047 untersuchten Tonverweise waren vorhanden. Beim ersten
Durchgang fiel die Testfigur auf Highrise mit einer festen Rust-Position
aus der Karte. Dieser Nachladeversuch zählt nicht. Mit den regulären
Spawnpunkten waren zwei Ladevorgänge der Dragunov pro Karte und
beide Kartenwechsel erfolgreich. Die Prüfung der Verweise allein belegt
weder Hörbarkeit noch akustische Gleichheit.

**Hörprüfung.** Auf Rust wurde jeweils ein Schuss mit anschließendem
leeren Nachladen der Type 25, Peacekeeper und Dragunov abgehört. Nur die
Ausgabe des Testprozesses wurde erfasst. Kein Aufnahmeaussetzer im
jeweils verwendeten Mitschnitt. Bei den drei markanten Magazin- und
Verschlussgeräuschen der Type 25 lagen die Korrelationsspitzen 2, 12
und 0 ms vor dem berechneten Zeitpunkt. Bei der Peacekeeper entsprachen
die Peaks dem lokalen Mix bei 0,43, 1,22 und 1,81 s nach Ladebeginn.
Der erste Schussversuch der Peacekeeper traf noch auf die Ziehbewegung.
Der wiederholte Test wartete auf das Ende dieser Bewegung und zählte
den vollständigen Ladevorgang. Für die Dragunov sind Lift,
Magazinentnahme, Einsetzen und Verschluss einzeln im aufgenommenen
Signal nachweisbar. Die lokalen WAV- und MP3-Proben sind Auszüge aus
dem Spiel, für den Vergleich angehoben. Die übrigen 55 Waffen dieses
Satzes sind technisch und im Bild geprüft, ohne getrennte Hörabnahme
jedes einzelnen Geräuschs und jeder Außenperspektive.

**Projektprüfungen.** 315 von 315 Tests aus einem getrennten,
anschließend entfernten Prüfstand, zusätzlich der eigenständige
C++-Test für die Lebensdauer der Kennungen. Das vollständige private
Paket wurde zweimal bytegleich aus den Eingaben erzeugt. Die 1.122
Waffendefinitionen im Menüpaket stimmen mit der Ausgabe des Paketbaus
überein. Kein Originalarchiv und keine Aufnahme im Repository.

**Servertests mit dem Auslieferungsmodul.** Die Prüfläufe auf Deutsch
und Englisch verwenden dieselbe r5562-Bibliothek mit Protokoll 17052.
Neun Prüfungen je Sprache rotierten bis zum nächsten Kartenstart. Je
Version waren es 1.093 Kombinationen in der Handhabung, 2.073 Varianten
einschließlich der vorhandenen Waffen bei der Vergabe und Statistik,
131 Freischaltgrenzen, 173 Paare mit 346 Nachladevorgängen, 594
Tarnmodellprüfungen, 2.186 Munitionsausgaben, 332 Magazinprüfungen und
28 Nachladesequenzen mit einzelnen Patronen. Bei der Type 25 maß der
Server vom Bot-Befehl bis zur Übernahme 1.550 ms, mit Fingerfertigkeit
800 ms. Die Zeit vom Beginn der eigentlichen Bewegung bis zum Einsetzen
des Magazins beträgt bei normaler Geschwindigkeit 1.487 ms.

Bei 1.093 Ziehungen mit maximalem Rang und erzwungener Wahl einer
Zusatzwaffe kamen auf Deutsch alle 90 Profile vor. Auf Englisch wurden
zunächst 89 verschiedene Profile gezogen. Die MP412 war für die
gezielte Vergabe verfügbar. Bei einer erneuten englischen Stichprobe
von 1.093 Ziehungen traten alle 90 Profile auf, die MP412 zweimal. Die
gezielte Ausgabe wurde separat für jede der 1.093 Kombinationen geprüft.
Das belegt die Erreichbarkeit bei passendem Rang. Die Häufigkeit in
regulären Spielen hängt von der jeweiligen Situation ab.

**Kartenwechsel.** Der Serienstand des Moduls lief in fünf getrennten
Durchgängen mit der vollständigen privaten Zone. Alle 85 Einträge der
Serverliste erreichten im Team-Deathmatch vier Bots und bestätigten
über 1.337 Statusantworten den Kartenwechsel. Bei jedem Eintrag wurden
auch Wegpunkte, das Laden des Hundes, sein Kopfpunkt und seine
Ansprechbarkeit als Ziel geprüft. Die zusätzliche Abschlusskarte jedes
Durchgangs zählt nicht als neue Karte. Keine Lade-, Skript- oder
Speicherfehler in den beiden untersuchten Protokollen. Das war eine
Prüfung der Paketverträglichkeit, keine erneute komplette Partie in
jedem Spielmodus.

Bei 16 Bots und ohne Prüfmenü ging es in 142,5 Sekunden von Toujane
(Suchen und Zerstören) über Highrise (Herrschaft) und Paris
(Sprengkommando) zurück nach Toujane. 264 Statusantworten, jedes Mal
wieder 16 Bots. Mit aktiver 60-Sekunden-Lobby und dem vom Startskript
erzeugten Rotationsausschnitt folgte auf Toujane nach 94,5 Sekunden
Gesamtzeit Crossfire (Sprengkommando). Die Besetzung ging zwischenzeitlich
auf 14 zurück und erreichte wieder 16. In diesem Lauf wurden 192 Antworten
aufgezeichnet. Beide Server antworteten am Schluss noch, bevor der
Prüfstand sie planmäßig beendete. Kein Hinweis auf einen Abbruch oder
einen Skriptfehler. Langzeitstabilität in jeder möglichen Konstellation
lässt sich aus diesen Kurzläufen nicht ableiten.

## Klassen, Fahrzeuge und Funk vom 28. Dezember

### Die M14-Familie

Das klassische M14 erhält ein eigenes Gehäuse, einen Holzschaft und
ein Dioptervisier. Das klassische M21 hat eine erhöhte Wangenauflage
und ein Zielfernrohr. Beim MK14 sind Schaft, Schienensystem und die
Positionen der Anbauteile anders. Die vorhandene M21 EBR bleibt eine
eigene Waffe. Die Auswahl der beiden Sturmgewehre und des klassischen
Scharfschützengewehrs wurde bei 1280 × 720 und 3440 × 1440 im Testprofil
geprüft. Alle 51 Prüfpunkte für Ranggrenzen, Aufsätze, Tarnungen,
Speichern und Zurücksetzen sind im Protokoll erfasst.

Auf Rust durchliefen sieben Ausstattungen je eine Teil- und Leerladung.
Beim MK14 prüfte der Test unter anderem den Herzschlagsensor und die
Wärmebildoptik zusammen. Außenansichten und normale sowie finale
Wiederholungen zeigen die Waffen im Einsatz. Das Labor prüfte die
Kamera auch nach einem Wechsel der Aufsätze. Diese Tests decken
ausgewählte Kombinationen ab.

### Fernsteuerung

In der ersten Prüfung bewegte sich das Fahrzeug, während die Kamera
beim Spieler blieb. Der nächste Versuch zeigte eine weitere Ursache.
Die Engine blendete den Boden im Nahbereich des kleinen Fahrzeugs
aus. Die Ansicht folgt jetzt dem Kameragelenk. Die Anpassung des
Nahbereichs gilt nur für die mit diesem Gelenk verbundene Ansicht.
Im Spiel folgten alle neun geprüften Kameraansichten der Drehung und
gaben die Steuerung anschließend an den Spieler zurück. Der Spieler
erhielt seine vorherige Waffe. Beim Reaper sank der Vorrat durch den
Testschuss von zwölf auf elf.

Für die Assault Drone erfasste der Test acht Glieder der Kette in beiden
Fahrtrichtungen und im Stillstand. Die gemessene Bewegung betrug vorwärts
169,12 und rückwärts 169,19 Spieleinheiten pro Sekunde. Im Stand bewegten
sich die Glieder und Räder nicht weiter. Der Osprey behält seine eigene
Form, seine vier Abwürfe und die passende Meldung. Der normale Chopper
Gunner verwendete weiterhin das Apache-Modell ohne diese Abwürfe.

### Englischer Funk

Die 86 neuen kurzen englischen Sprachmeldungen wurden eigens für die
Erweiterung mit einer synthetischen Stimme erzeugt.
Im Labor erhielt ein Spieler die Bereitschaftsmeldung für Napalm, brach
die Zielwahl ab und behielt die Serie. Die eigene Mannschaft hörte die
Aktivierung erst nach der bestätigten Zielwahl. In weiteren Rollenprüfungen
wurden Meldungen für Verbündete und Gegner unterschieden und zeitkritische
Warnungen in der Warteschlange vorgezogen. Verdeckte Einsätze und Fallen
verrieten sich nicht durch eine zusätzliche Warnung. Alle 86 Dateien
wurden einzeln angehört. Die Rollenprüfungen im Spiel deckten eine Auswahl
der Meldungen ab.

Auf Rust folgte auf „Osprey Gunner standing by“ die Durchsage
„Friendly Osprey inbound“. Die Spielerdatenkarte zeigte den Osprey,
die unpassende Apache-Durchsage blieb aus. Der anschließende
Kontrolllauf mit dem normalen Chopper Gunner verwendete das
MW2-Fahrzeug, dessen ursprüngliche Anzeige und die Apache-Durchsage.
Beide Piloten konnten mit der Bordwaffe feuern.

## Übergabe der Bewegung und des Tons für 53 Waffenprofile

Die Prüfung begann mit dem Abgleich beider privaten Übergaben. Die erste
basierte auf genau dem lokalen Paket mit den drei unterschiedlichen
M14-Ausführungen und dem neuen Funk. Die zweite passte zum inzwischen
korrigierten Bewegungsstand. Alle 17 bzw. 39 Prüfsummen stimmten. Beim
zweiten Paket stimmten auch die sechs Eingabedateien des Zwischenstands,
das Waffenarchiv und der daraus rekonstruierte Zuordnungsplan. Es gab
keinen Rückbau auf einen älteren Entwicklungsstand.

Die [Prüftabelle je Waffe](validation/weapon_transfer.csv) erfasst 21
MW3- und 32 BO2-Profile in 650 Varianten, darunter 219 mit Schalldämpfer.
Sie nennt jeweils die geprüften Abläufe in der Ego- und Außenansicht.
Eine Zeile kann mehrere Fälle mit verschiedenen Aufsätzen zusammenfassen.
Die ursprünglichen Modelle, Klassenplätze und Freischaltungen bleiben
erhalten. Auch ältere MW1- und BO1-Profile waren Teil der Gegenproben.

### Bewegung und Munition

Von 556 übernommenen Aktionen verwenden 514 die übertragenen Bewegungsdaten
unverändert. Bei 42 Aktionen von 19 Profilen musste ich Handkontakt,
Deckel, Trommel, Gurtkasten oder Patronenführung korrigieren. Bei der
Executioner griff die Hand zunächst neben die Ladehilfe. Beim FAL OSW
änderte sich die Position des Magazins mit dem Herzschlagsensor. Die MSR
sprang unmittelbar vor dem Einrasten sichtbar zur Aufnahme. Bei MK46,
LSAT und MK 48 brauchte auch der Ärmel eine Korrektur. Die
Einzelnachladungen von KSG 12, KSG und R870 haben nun am Übergang von
der Einleitung zur Schleife, zwischen den Wiederholungen und am Ende
passende Gelenkpositionen. Beim Repetieren folgt die linke Hand der
Bewegung des Vorderschafts. Alle sechs Bewegungen dafür erhielten
eine eigene Korrektur.

Die beiden Tonänderungen bewahrten die 1.430.441 geprüften Positions-
und Rotationswerte vor der letzten Griffkorrektur. Danach wurden 1.430.469 Werte und
8.864 Gelenkstände zu Beginn und Ende der korrigierten Bewegungen
geprüft. Die größte Abweichung von der Ausgangsstellung an diesen
Übergängen lag unter 0,003 Modelleinheiten. Bei den Prüfungen
im isolierten Spiel wurden über die Entwicklungsstände hinweg 95
Durchläufe mit jeweils einer Teil- und einer Leerladung ausgewertet.
Sie verteilen sich auf 58 verschiedene Waffenkonfigurationen.
Die Gegenansicht umfasste alle 53 Profile und zusätzlich eine zweite
Perspektive beim FAL OSW. In der Außenansicht steuert das IW4-Skelett
die Figur. Die übertragenen Fingerbewegungen sind für die Egoansicht
bestimmt.

### Schüsse und Geräusche beim Nachladen

Die private Endfassung verbindet die Waffen mit 560 zeitlich gesetzten
Geräuschen. Die Korrektur der 101 BO2-Ereignisse bewahrt ihre Zeitmarken.
Die Multiplayer-Zuordnung verwendet für SVU-AS, S12 und XPR-50 jeweils
die Quelle SVT, SRM1216 und AS50. Der Name einer Quelldatei allein wäre
hier irreführend. Die 404 zusätzlich gelieferten Aufnahmen und ihre
Zuordnungstabellen bleiben zusammen mit den Bewegungsdaten im privaten
Labor.

Der erste Spieltest zeigte bei der S12, dass ein korrekt ausgelöstes
Geräusch bereits nach etwa 45 Millisekunden vom nächsten abgeschnitten
werden konnte. Im Vergleichslauf ohne Schuss war der Abbruch ebenfalls
zu hören. Die Korrektur verteilt 47 Geräuschkennungen auf passende
getrennte IW4-Tonkanäle. Das betrifft 205 Einsätze in 48 Profilen.
Der Test mit identischem Zeitablauf zeigte anschließend auch den
hinteren Teil der unterbrochenen Bewegung. Beim ersten Ziehen der PP90M1
verwendet das Spiel das ausdrücklich benannte PP2000-Geräusch aus IW4.
Ein Referenzvergleich im Testclient bestätigte es. Beim Nachladen der
leeren Waffe bleibt das eigene Anhebegeräusch erhalten.

Die MP412 erzeugt pro Abzug einen Schuss. Der Beginn des Nachladens
der leeren KSG 12 gibt noch keine Patrone. Die Aufnahmen zeigen zwölf
Einlegegeräusche und zwölf Gutschriften, auch mit Schalldämpfer. In der
Gegenansicht folgte auf das Anheben ebenfalls eine Folge von zwölf
Einlegegeräuschen mit anschließendem Durchladen. Bei den Vergleichen
wurde ausschließlich der Ton des isolierten Clients aufgezeichnet. Die
kurz geöffnete Stummschaltung dieser Sitzung wurde zurückgesetzt.


### Abbruch, Waffenwechsel und Wiederaufnahme

Bei der S12, der Chicom, der MP412 und der MK 48 wechselte der
Testspieler mit einem teilgefüllten Magazin zur FAMAS und zurück.
Bei der KSG 12 löste der letzte Schuss den automatischen Ladevorgang
aus. In allen zehn Versuchen entsprach der Stand nach dem Zurückwechseln
dem Stand beim Abbruch.

| Waffe | Vor dem Einsetzen | Nach dem Einsetzen |
|---|---|---|
| S12 | 2 geladen, 10 Reserve | 10 geladen, 2 Reserve |
| Chicom | 2 geladen, 36 Reserve | 36 geladen, 2 Reserve |
| MP412 | 2 geladen, 6 Reserve | 6 geladen, 2 Reserve |
| MK 48 | 2 geladen, 100 Reserve | 100 geladen, 2 Reserve |
| KSG 12 | 0 geladen, 12 Reserve | 1 geladen, 11 Reserve |

Die leere KSG 12 begann nach dem erneuten Ziehen wieder zu laden.
Bei der S12 blieben beim frühen Abbruch die späteren Magazingeräusche
aus. Bei der MP412 verwendet auch das schnelle Ziehen einen der
Klicktöne. Das erneute Ziehen erklärt den zweiten Einsatz in der
Aufnahme. Die Signalprüfung wertete die Zeitfenster getrennt aus.

Sechs weitere Prüfungen zeigten den Vorgang aus der Perspektive eines
Mitspielers. Die MK 48 wechselte früh nach 0,45 Sekunden und spät nach
4,75 Sekunden. Beim frühen Abbruch entfielen die späteren Gurtgeräusche.
Die S12 wurde mit und ohne Dämpfer geprüft. Die Sprachmeldung der
Spielfigur überlagerte bei der MP412 einen Teil der Mechanik. Die
Munitionswerte stimmten in allen sechs Prüfungen.

### Abweichungen und gemeinsame Quellen

Die [Tabelle](validation/weapon_transfer.csv) unterscheidet die Quellen
je Profil. Einige Bewegungen sind schon im Ausgangsmaterial geteilt.
Das betrifft unter anderem den letzten Schuss oder die Schussbewegung
beim Zielen bei den dort gekennzeichneten Waffen. Bei einzelnen
MW3-Dämpfern stammt der Ton von einer verwandten Plattform. Bei 51
Marken der BO2-Aktionen fehlen eindeutige eigene Geräusche. Dort blieb
die bisherige Zuordnung erhalten. Die Zahlen zu den getrennten Kanälen
zählen 205 Verwendungen. Sie bedeuten keine 205 neuen Dateien.

Für die früher eingebauten Waffen aus MW1 und BO1 trennte die Prüfung
zusätzlich 48 Geräuschzuordnungen. Überschneidungen gab es bei 33 der
39 geprüften Profile. Bei der Python sind so auch der späte mechanische
Klick und das Schließen der Trommel zu hören. Beim Einstecken dient
bei fehlender eigener Variante weiterhin das MW2-Geräusch. Einzelne
leise Stoffgeräusche sind unter Schüssen und Ansagen nicht in jedem
Durchgang akustisch isolierbar.

## Kartenpool und Spiellobby

Das Startskript im Labor hat alle 85 spielbaren Karten angemeldet. IW4x
zählte 170 native Einträge. Sowohl Rust mit Team-Deathmatch als auch
Toujane mit Suchen und Zerstören liefen als Startkarte. Die Prüfungen
des Startskripts umfassen Windows PowerShell und PowerShell 7.

Im [Protokoll der Kartenfolge](validation/rotation_pool.csv) stehen 87
echte Kartenstarts derselben isolierten Serverinstanz. Zum Prüfen der
Übergänge meldete das Testskript nach dem Laden von vier Bots ein
Matchende und setzte kontrollierte Stimmen. Das Labor prüfte 86 Wechsel
und 1.235 Statusantworten. Die zugehörigen Ziele stimmten bei 29
Abstimmungen für A, 29 für B und 28 für Zufall überein. Alle 61 regulären
Karten und 24 Ports kamen vor der ersten Wiederholung zum Zug. Die elf
Spielmodi liefen jeweils sieben oder acht Mal. Das waren verkürzte
Prüfrunden.

* 26 auf 27 wechselte von Underpass zu Carnival (`mp_abandon`).
* 40 auf 41 wechselte von Estate Tropical zu Lookout (`mp_restrepo_ss`).
* Die Zufallsentscheidung auf Highrise führte auf die letzte noch offene
  Karte U-Turn. Danach füllte der Server den Pool selbstständig wieder
  auf. In derselben Sitzung liefen anschließend Favela Tropical und Bakaara.

Die Prüfungen mit 150, 300 und 1.001 Einträgen verwendeten synthetische
Kataloge und die Auswahllogik des nativen Moduls. Für diese zusätzlichen
Namen wurden keine Spielkarten geladen.

### Lobby, Musik und Eingabe

Der Testclient meldete anfangs den Anzeigetyp der Punktetafel. Die
Engine zentrierte die Maus erneut. Im überarbeiteten Ablauf nimmt das
native Skriptmenü die Eingabe entgegen. Interne Mausklicks und die
Tabulatortaste durchliefen den normalen Eingabeweg der Testkopie. Unter
1280 × 720 blieb die Lobby bei beiden Tab-Betätigungen und über 2.701
Messungen geöffnet. Der Cursor war sichtbar. Die Musik aus dem Hauptmenü
blieb in allen 25 Messfenstern derselben Aufnahme synchron, auch im
Serienmenü. Die Klasse ließ sich bis zur Tarnung bearbeiten. Der Testclient löste
alle 85 internen Kartennamen in eindeutige Anzeigetitel auf.

Der Wind und die metallischen Geräusche auf Rust liefen nach dem
Ausblenden der normalen Kartenatmosphäre weiter. Die Positionsgeräusche
verschwanden erst, als das Skript die inaktive Kamera nach dem Matchende
aus dem Hörbereich verlegte. Im Kontrolllauf ohne Musik lag die Spitze
in den geprüften Pausen bei einer Stufe von 32.768. Der neue Spawn
erhielt die normale Spielansicht. Die reguläre Lautstärke blieb unverändert.

### Tatsächliche Spielerwechsel

Die Vergleichsaufnahme enthält je drei einzelne Aufrufe der mitgelieferten
Töne `mp_player_join` und `mp_player_leave`. Für die Messung der kurzen
Hörfenster lief ausschließlich die Ausgabe des isolierten Clients mit.
Der Test verglich die Wellenformen mit der Referenz, die Verbindungsdaten
des Servers sowie die Namen und die Zeit auf den Spielbildern.

* Bei 3440 × 1440 wechselte die Lobby mit 16 Bots von Rust nach Castle.
  Bei 00:10 ging ein Bot und bei 00:08 war sein Ersatz sichtbar. Beide
  Töne kamen genau einmal mit der Musik. Ein weiterer geplanter Austritt
  und verspätete Ersatzanfragen blieben aus. Ab 00:05 bis zur letzten
  sichtbaren Sekunde blieben alle 17 Namen erhalten, auch bei der
  technischen Freigabe der Plätze für den Kartenport.
* Ein zweiter Spielclient erschien erst nach der bestätigten Verbindung
  in der Liste. Für den Beitritt bei 00:27 und das Verlassen bei 00:22
  gab es je einen Ton. Im späten Versuch trat der Spieler bei 00:04 bei
  und ging bei 00:03, wieder mit je einem Ton. Die acht Bots blieben.
* In drei verkürzten S&D-Runden und einer CTF-Partie mit Halbzeit öffnete
  sich die Lobby jeweils erst am Ende der Partie. Bei den aufgenommenen
  Seitenwechseln waren die Ansagen des Spiels zu hören. Die beiden
  Spielertöne blieben aus.
* Im 4:3-Lauf verließen zwei Bots bei 00:10 im selben Spieltick die
  Lobby. Zwei getrennte Austrittstöne mit 290 ms Abstand sind in der
  Aufnahme nachweisbar. Der Vergleich mit den Referenzen zeigt beide
  Signale auch im überlappenden Teil. Bei 00:09 und 00:08 folgte
  jeweils genau ein Beitrittston. Die Besetzung blieb ab 00:08 stabil.
  Nach dem Wechsel auf Terminal mit Herrschaft erhielt der Testspieler
  die zuvor ausgewählte MP5 sowie UAV, Hellstorm und Dragonfire.
* In den Kontrolldurchläufen ohne zusätzliche Tonausgabe kam es zu
  echten Wechseln mit Bots und einem zweiten Client. Es war kein
  gleichzeitiger automatischer Beitritts- oder Austrittston zu hören.
  Die Messung fand ebenfalls keinen Treffer. Bei weiteren Durchläufen
  gab es keine Spielertöne beim Laden von Castle, bei der Zuweisung
  auf Highrise und beim manuellen Teamwechsel. Nach dem Wechsel in
  die Gegenmannschaft bekam der Testspieler wieder seine Spectre.

Die Eingaben und Spielfiguren gehörten zu den Testkopien. Die
Klangprüfungen deckten gezielte Abschnitte ab. Die Prüfung aller 85
Karten betraf Erreichbarkeit und Rotation. Die detaillierte Hörprüfung
lief auf Rust sowie beim Wechsel nach Castle und Highrise.

Ein weiterer Lauf mit dem vollständigen Pool führte nach 60 Sekunden
von Rust nach Terminal (Frei für alle). Bei 00:10 ging Tester01, bei
00:08 kam Tester17 hinzu. Die Aufnahme enthielt genau einen Austritts-
und einen Beitrittston. In allen 23 geprüften Zeitfenstern des Endes der
Lobby lief die Musik ohne Sprung weiter. Von 00:05 bis 00:01 blieben
dieselben 17 Namen sichtbar. Der Testspieler erhielt nach dem Wechsel
die zuvor gewählte Spectre und seine drei aktiven Serien.

Eine Einzelbildprüfung ergab bei der ersten Darstellung des Gewinners
ein Bild mit einer leeren Fläche. Jetzt bleiben die Wahlkarten sichtbar,
bis das Menü den lokalisierten Kartennamen und Modus auflösen konnte.
Die Sperre für weitere Stimmen greift serverseitig unverändert bei
00:05. Im Wiederholungstest mit 16 Bots und 60 Sekunden Lobby auf Rust
enthielt bereits das erste Ergebnisbild Highrise, das Foto und Capture
the Flag. In der Tonaufnahme gab es einen echten Austritt und einen
Ersatz, beide mit jeweils einem MW2-Ton. Alle 23 Messfenster waren
mit der Musik synchron. Bei 00:09 betrug der Abstand zwischen zwei
aufgezeichneten Bildern 0,57 Sekunden. Der lokale Videobeleg behält
diesen Abstand bei.

Je neun isolierte Waffenprüfungen in Deutsch und Englisch bestanden.
Pro Sprache wurden unter anderem 1.111 Varianten der 92 Profile, 133
Waffenzugänge, 177 Aufsatzpaare und 612 Einträge für die Tarnungen
geprüft. Der Test für Magazine enthielt je 340 Messungen und der für
einzelne Patronen je 28 Abläufe. Die Testgruppen verwendeten je nach
Fall 4, 8, 12 oder 16 Bots. Die Waffentests liefen vor der gesonderten
Korrektur des ersten Kartenbildes und prüfen keine Kameraperspektiven.

### Namen in der Wiederholung

In der Klassenwahl und während der beiden Killcam-Arten verdeckten
zusätzliche Namen und Rangbilder die Figuren. Im Test mit FAL OSW,
DSR 50, Executioner und MK14 blieben die Figuren in drei normalen und
einer finalen Wiederholung frei von den zusätzlichen Beschriftungen.
Der rote Hinweis auf das eigene Opfer und die Spielerkarte blieben dort
sichtbar, wo das Spiel sie einblendet. Alle vier Anzeigewerte kehrten
nach dem Menü und jeder der vier Wiederholungen zurück. Beim absichtlichen
Verbindungsabbruch während einer finalen Killcam setzte der Client die
Anzeigewerte ebenfalls zurück.

## 28. Dezember 2026 – Waffenherausforderungen im laufenden Spiel

Auf Rust stiegen beim Abschuss mit KAP-40, AN-94 und MP5 die
Marksman-Zähler von G18, SCAR-H beziehungsweise MP5K von neun auf zehn.
Die Einblendung zeigte jeweils die zugrunde liegende MW2-Waffe. Auch die
gespeicherten Werte waren betroffen. Ein bestimmter Wechsel von der MP5
direkt zur G18 ließ sich nicht nachstellen.

Jetzt ordnet der Server den tödlichen Treffer über Spieler, Opfer, Waffe
und Zeitpunkt zu. Die 92 zusätzlichen Waffen nutzen die Zielwerte und EP
der geladenen Mehrspielertabelle. Jede führt eigene Zähler für Abschüsse,
Kopftreffer und die verfügbaren Aufsätze. Die Meisterschaft gilt für die
68 Waffen, deren MW2-Vorlage diese Aufgabe vorsieht. Maßgeblich sind alle
tatsächlich angebotenen Aufsätze. Die regulären Waffen behalten ihre
ursprüngliche Verarbeitung. Vorhandene Aufsätze und eigene Kopftreffer
werden beim ersten Beitritt übernommen. Frühere gemeinsame Abschüsse sind
nicht nachträglich aufteilbar. Dafür werden keine EP nachgezahlt.

* Ein isolierter Spieltest rief die Zielstufen und die Aufsatzbedingungen
  direkt auf. 2.270 Einträge und 378 verfügbare Aufsätze stimmten mit den
  Spieltabellen überein. Das ist eine Funktionsprüfung der Zuordnung.
* Bei echten Abschüssen auf Rust erreichten die drei Zusatzwaffen jeweils
  Marksman I. Die drei MW2-Zähler blieben auf neun. MP5K und G18 erreichten
  mit ihren eigenen Abschüssen weiter die nächste Stufe. Die Prüfung mit
  gesperrter KAP-40 und AN-94 vergab keinen Fortschritt auf der Vorlage.
* Die KAP-40 erhielt Expert I beim fünften Kopftreffer. Bei der AN-94
  löste ein einziger Treffer Expert I und Marksman II aus. Die Einträge
  erschienen nacheinander. In der ersten Fassung blieb nach First Blood
  oder Headshot eine zweite Zeile stehen. In der geprüften Fassung gehören
  beide Zeilen dem gleichen Anzeigefenster und verschwinden gemeinsam.
* Mit der MP5 löste der 60. gezielte Abschuss mit Rotpunktvisier das
  Hologrammvisier und die letzte noch offene Meisterschaft aus. Die nächste
  Aufgabe vergab nur ihre eigenen EP und die regulären Abschusspunkte.
  Die Schnellfeuer-Meldung versprach kein unbenutzbares Akimbo.
* Die ältere Menüvorschau ohne M14 und M21 ließ sich zunächst nicht mehr
  aktualisieren. Der Client erkennt dieses vollständige frühere Format.
  Der Test mit zwei Beitritten erhielt alle bisherigen Vorschauwerte,
  Dateien der Klassen und Pakete sowie die Statistikdatei. Die zweite
  eigene Klasse startete mit der richtigen Waffe. Die neuen Aufsatzwerte
  stimmten bei beiden Beitritten mit dem Server überein.
* Abgeschnittene oder widersprüchliche Datensätze, doppelte Waffen und
  ungültige Werte wurden im Test zurückgewiesen. Bei einem simulierten
  Schreibkonflikt änderte sich der gespeicherte MP5-Zähler nicht.

Die Aufnahmen und Testprofile bleiben lokal. Nicht jede mögliche
Freischaltung wurde durch eine vollständige Folge von Abschüssen erspielt.


### Musik nach dem Seitenwechsel und beim Rundenergebnis

Beim erneuten Test auf Toujane ließ sich der Ausfall in der zweiten
S&D-Runde mit derselben Fraktion wiederholen. Die früheren erfolgreichen
Einstiege nach einer Zuschauerphase deckten diesen Wechsel nur zum Teil ab.
Die folgenden Ergebnisse betreffen die geprüfte IW4x-Fassung mit der Mod.

* Der Server forderte beim zweiten Ranger-Spawn den Titel nach 500 ms an.
  Der lokale Musikkanal blieb leer. Im Spielton waren
  die Umgebung, der Schreibeffekt und die Verteidigungsansage zu hören.
* In einer Messreihe wechselte der Server sechsmal die Seiten. Bei 500 ms
  fehlte der Titel zum zweiten Mal. Bei 700, 850, 1.000, 1.200 und 1.450 ms kam er an.
  Der neue früheste Zeitpunkt liegt 1,2 Sekunden nach der Verbindung zur
  Runde. Bei einer späteren Klassenwahl startet die Musik direkt beim
  ersten spielbaren Leben. Der Client auf Underground spielte das
  SAS-Stück beim Einstieg und erneut nach dem Seitenwechsel hörbar ab.
* In einem kurzen S&D-Vergleich auf Toujane spielte die bisherige Fassung
  zum ersten und zweiten Rundenergebnis nur die jeweilige Ansage über
  der laufenden Musik. Erst das 2:1 löste das Siegesstück aus. Mit der
  Ergänzung lösten die drei Spawns und die drei Ergebnisse jeweils genau
  einen Musikstart aus. Das zweite Ergebnis war eine Niederlage. Die
  zugehörige Ansage und die Niederlagenmusik sind im Mitschnitt hörbar.
  Das letzte Ergebnis bleibt beim vorhandenen Matchsignal. Ein bloßer
  Seitenwechsel, ein Unentschieden oder eine Atombombe erzeugt keinen
  zusätzlichen Siegertitel.
* Beim Team-Deathmatch auf Toujane wurde der Spieler getötet und 1,5
  Sekunden danach wieder eingesetzt. Das Spawnstück lief ohne Neustart
  weiter. Für die Schlussminute wurden die Restzeit auf 59 Sekunden und
  der Spielstand auf 100:0 bzw. 0:100 gesetzt. Der normale Spieltimer
  löste auf Toujane bei Führung und auf Bog bei Rückstand die passende
  Musik und die entsprechende Durchsage aus.
* Auf Underground wählte der Testspieler seine Klasse nach 68,65
  Sekunden. Er stand in Runde eins beim Countdown auf der Karte. Nach
  zwei Seitenwechseln hatten alle drei Spawns und alle drei Ergebnisse
  genau einen Start auf dem Musikkanal. In Runde zwei waren das
  SAS-Siegesstück und die englische Durchsage im Spielton zu hören.
  In den beiden verlorenen Runden war der Spieler bei der Auswertung tot.
  Die letzte Niederlagenmusik begann nach der finalen Killcam. Alle
  drei Wiederholungen folgten bei je 20 Messpunkten dem Schützen.
  Die Treffer und Rundenenden wurden im Test gezielt ausgelöst.

Ein separater Test lud alle 85 Karten im dedizierten LAN-Server. Jede
Karte lieferte pro Seite fünf Fraktionssignale sowie zusammen neun
gemeinsame Signale einschließlich beider Texteffekte. Alle 1.615
Abfragen waren erfolgreich. Die absichtlich fehlende Tonkennung schlug
85-mal wie erwartet fehl. Die 24 Fraktionsvarianten verwendeten 17
Musikgruppen. Diese Prüfung deckt die Zuordnung und Verfügbarkeit auf
dem Server ab. Die Hörtests im Client beschränken sich auf die oben
beschriebenen Situationen.

## 29. Dezember 2026 – Materialgrenze auf allen 85 Karten

Auf Paris brach der Testserver vor dem Beitritt des ersten Spielers mit
`Exceeded limit of 4096 'material' assets` ab. IW4 verwendet für den
sortierten Materialindex zwölf Bit. Die Grenze bleibt bei 4.096.
Die neue Version verwaltet 296 reine 2D-Symbole der Mod separat.
Auf Rust sank der gemessene Verbrauch bei ansonsten gleichen Inhalten
von 3.216 auf 2.920 Plätze. Der Spielclient zeigte alle 296 Symbole
auf den Prüftafeln an.

Ein isolierter dedizierter Server wechselte zweimal durch die 85 Karten
der Rotation. Der erste Lauf mit dem erweiterten Waffenpaket erreichte
auf Paris in Herrschaft 3.744 Materialien. Im zweiten Lauf kamen die
überarbeiteten Magazine, die Einbindung der Funkansagen und die
zusätzlichen Bewegungsgeräusche dazu. Auf jeder Karte waren in beiden
Läufen bei der Messung 16 von 16 Bots im Spiel.

Der zweite Lauf benötigte auf jeder Karte fünf weitere Materialien,
15 Bilder, vier Tonnamen und zwölf geladene Klänge. Die anderen zehn
erfassten Bereiche blieben gleich. Am meisten belegte Paris mit 3.749
Materialien und 347 freien Plätzen. Es folgten Underground mit 3.715 und
`mp_plaza2` mit 3.703. In keinem der 14 Bereiche wurde das jeweilige
Limit erreicht. Die [Messwerte je Karte](validation/field_capacity.csv)
stammen aus diesem zweiten Lauf.

Der Lauf prüfte pro Karte einen zulässigen Modus. Jeder der elf Modi kam
sieben- oder achtmal vor. Der Prüfablauf gab die Wechsel vor und wartete
auf die Bots. Abstimmungen, vollständige Partien und alle 935 Kombinationen
waren hier nicht Teil der Prüfung. Die letzte Statusabfrage vor dem
Beenden bestätigte 16 Bots auf `mp_six_ss`. Der Prüfablauf beendete
anschließend den Testprozess nach dem Zeitlimit für den Beenden-Befehl.

Ein separater Test mit verbundenem Spielclient umfasste Rust,
Underground und Paris. Auf Paris belegte der Client 3.739 Plätze.
Dieser Clientlauf fand vor der gemeinsamen Einbindung der neuen
Funkansagen statt. Im zweiten Serverlauf war die Einbindung vorhanden.
Beide Kartenläufe gingen der letzten Änderung an den räumlichen
Waffengeräuschen voraus. Die reguläre Installation blieb unverändert.

## Zwischenversion vom 30. Dezember 2026

Der technische Abgleich bezieht sich auf ein gemeinsames Paket für
Client und Server mit Protokoll 17053. Beide benötigen dieselbe reguläre
IW4x-DLL. Sie lässt 61.440 Einträge in der gemeinsamen Assettabelle zu.
Die Materialgrenze von 4.096 ist davon unabhängig. Die Test-DLL mit
Eingabe- und Aufnahmefunktionen gehört nicht zu diesem Paket.

### Waffen und Ton

- Die SMAW und das ballistische Messer lassen sich direkt auswählen.
  Der Umweg über ein Menü mit Spieltiteln entfällt. Alte Varianten
  bleiben in gespeicherten Klassen gültig.
- Beim Ziehen von FAD, FMG9, G36C, M4 Classic, M60E4 und MP412 entfällt
  der zusätzliche allgemeine Klang in 57 Waffendefinitionen. Die kurzen
  Wechsel der G36C und M4 Classic erhalten den jeweiligen Waffenton.
  Die Bewegungen der beiden kurzen Abläufe bleiben unverändert.
- Neu sind 18 Bewegungen für M14 und M21 in der Außenansicht sowie
  zwei Übergänge zum und vom M21-Visier. Der Vergleich mit den
  Teilpaketen bestätigt die vier geänderten M21-Modelle und die beiden
  Type-25-Modelle. Alle 20 zusätzlichen Bewegungen stimmen mit den
  vorbereiteten Daten überein.
- Das Paket enthält 8.773 Einträge in der Zone. Der technische Vergleich
  umfasste 352 Modellkörper, 952 Modellvarianten und 10.958 Zuordnungen
  sichtbarer Teile ohne gemeldeten Konflikt. Die 857 überprüften Töne
  und alle 262 geprüften Nachladeabläufe blieben bei dieser Zusammenführung
  erhalten. Die vollständige Sicht- und Hörprüfung steht noch aus.
- 468 deutsche und 468 englische Originalaufnahmen beziehungsweise
  Schnitte aus Aufnahmen derselben Sprecher bleiben lokal beim Client.
  Bei allgemeinen Durchsagen nennt die Anzeige die Serie. Die Archive
  mit den Spielskripten enthalten je zwei geprüfte Zeittabellen.
  Die privaten Aufnahmen sind von der Veröffentlichung ausgeschlossen.

### Prüfgrenzen

Für diese Zwischenversion entfallen auf Wunsch die erneute Spielprüfung
des Gesamtpakets und der neue Durchlauf über 85 Karten. Die weiter oben
beschriebenen Spieltests gelten für die jeweils angegebenen Teilstände.
Der Umbau der Death Machine und der War Machine auf die neu vorbereiteten
BO2-Modelle und Bewegungen bleibt getrennt. Auch die vollständige Prüfung
aller Serien, der Ansagen, der Kamera, der Karten und der zuletzt
geänderten Waffen bleibt offen. Der technische Paketvergleich belegt
keine vollständige visuelle oder akustische Übereinstimmung.
