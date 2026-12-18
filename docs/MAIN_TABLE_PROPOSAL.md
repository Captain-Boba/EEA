# K4 – Vorschlag zur Erweiterung der Haupttabelle

## Umsetzungsentscheidung vom 4. Oktober 2026

Aus dem unten historisch dokumentierten Vier-Spalten-Vorschlag wurde das
**Drei-Spalten-Paket Windanteil, Solaranteil und Haushaltsstrompreis** umgesetzt.
Der CO₂-Intensitätsrückgang bleibt zurückgestellt. Die Jahrestabelle hat damit
zwölf Kennzahlen; die Monatsansicht zehn, ohne Haushaltsstrompreis und
Pro-Kopf-Verbrauch. Sortierung, Top 10/alle Länder, Vergleichsauswahl und
Kartenaufrufe bleiben erhalten.

Abdeckung und Quelle sind an den Spaltenüberschriften verfügbar; fehlende
Werte bleiben `—` und erhalten beim Sortieren nach dieser Kennzahl keinen Rang.
Ein laufendes Jahr oder ein vorläufiger Monat erhält grundsätzlich keine
Rangnummern. Die YTD-Anzeige nennt tatsächlich beobachtete Erzeugungsmonate
pro Land. Das zusätzliche API-Feld `generation_months` enthält dafür eine
Liste `YYYY-MM`, keine Behauptung vollständiger Strommix-, Verbrauchs- oder
Preisabdeckung. Historische Jahreswerte liefern eine leere Liste, nicht zwölf
aus einem Jahreswert abgeleitete Monate.

Der Abgleich am 18. Dezember 2026 mit der veröffentlichten Railway-Datenbank
bestätigt für 2025 Wind/Solar 31/31 und Haushaltsstrompreis 29/31 (CH/UK fehlen).
Die frühere Solarlücke für Serbien im Juli 2025 ist inzwischen geschlossen.
Der Browsertest vergleicht die Monatswerte deshalb mit den tatsächlich
gelieferten Daten. Haushaltsstrompreise werden ohne zweite Einheitenumrechnung
angezeigt (Deutschland 2025: 38,52 ct/kWh).

Browserprüfung: `PYTHONPATH=src python scripts/check_summary_browser.py --artifacts <temporärer-Ordner>`.
Sie nutzt die Atlas-Datenbank lesend und eine temporäre Community-Datei.

## Ursprüngliche Entscheidungsvorlage (historisch)

**Entscheidungsvorschlag:** Vier zusätzliche Kennzahlen aufnehmen: Windanteil, Solaranteil, Haushaltsstrompreis und Rückgang der CO₂-Intensität gegenüber dem Vorjahr. Damit wächst die Jahresansicht von neun auf **13 Kennzahlenspalten**. In der Monatsansicht kommen nur Wind und Solar hinzu. **2025 ist die empfohlene Vergleichsbasis** für die Entscheidung; ältere Jahre bleiben mit ihren tatsächlichen Lücken nutzbar. Keine automatische Übernahme älterer Werte in ein gewähltes Jahr.

## 1. Grundlage und belastbare Abdeckung

Prüfdatum: **2. Oktober 2026**. Ausgangs-HEAD: `906cdcf2b0e14df0d439a36e8bad757fd491391b`. Grundlage ist der vorhandene lokale Bestand, keine Aussage über inzwischen extern veröffentlichte Daten.

- [Laufzeitkatalog](../src/electricity_atlas/metrics.py): **87 Kennzahlen**, davon neun Snapshots. Die historische Angabe „72 Kennzahlen“ im archivierten K2-Auftrag ist keine aktuelle Auswahlgrundlage.
- [Haupttabelle](../web/app.js), `TABLE_METRIC_IDS`: Erzeugung, Verbrauch, Verbrauch pro Kopf, EE-Anteil, fossiler Anteil, Kernenergieanteil, Nettoimportanteil, CO₂-Intensität und Großhandelspreis.
- `data/atlas.sqlite3`: **121.982 Beobachtungen**, 31 Katalogländer. Logischer Snapshot-SHA-256 inklusive WAL: `a6836eb87e543564768bd49a02aa1b2422260bb3bb962bc16fae710888465173`; entspricht dem [Reportmanifest vom 23. September 2026](../data/reports/REPORT_MANIFEST.generated.json).
- Abdeckung unten wurde über `aggregate_all` mit Stichtag `2026-10-02` aus einer SQLite-Speicherkopie des mit `mode=ro` geöffneten Bestands ermittelt. Snapshots wurden über `storage_online.latest_storage` geprüft. Gezählt werden **verfügbare Laufzeitwerte einschließlich berichteter Nullwerte**, keine bloßen Katalogeinträge. Es wurden keine Importe oder Migrationen ausgeführt.

„31/31“ bezieht sich auf alle Atlasländer aus [COUNTRIES](../src/electricity_atlas/config.py), nicht auf alle europäischen Staaten. Relevante Länderkürzel: CH Schweiz, UK Vereinigtes Königreich, LU Luxemburg, ME Montenegro, MK Nordmazedonien, RS Serbien.

## 2. Empfohlene zusätzliche Spalten

| Priorität / Katalog-ID | Nutzen gegenüber der bestehenden Tabelle | Einheit und Zeitbasis | Tatsächliche Länderabdeckung |
|---|---|---|---|
| 1 – **Windanteil** · `wind_share_pct` | Zeigt die Zusammensetzung des EE-Anteils und die Bedeutung der Windstromerzeugung. Unterscheidet beispielsweise windgeprägte von wassergeprägten Systemen. | % der gesamten Stromerzeugung: Wind-TWh / Gesamt-TWh × 100. Ember; gleicher Monat oder gleiches Kalenderjahr. | 2024 und 2025: **31/31**. Jahreswerte 2017–2025 durchgehend 31/31; 2015/2016 fehlt ME. Monat 2025-07: 31/31. |
| 2 – **Solaranteil** · `solar_share_pct` | Ergänzt Wind um eine andere Erzeugungsstruktur; der EE-Gesamtanteil allein zeigt beide Beiträge nicht. Kein zusätzlicher absoluter TWh-Wert nötig. | % der gesamten Stromerzeugung: Solar-TWh / Gesamt-TWh × 100. Ember; gleicher Monat oder gleiches Kalenderjahr. | Jahreswerte 2015–2025: **31/31**. Monat 2025-07: **30/31**, RS fehlt trotz vorhandenem Jahreswert. Monats- und Jahresabdeckung sind getrennt zu behandeln. |
| 3 – **Haushaltsstrompreis** · `household_electricity_price_eur_mwh` | Ergänzt die bereits sichtbare Großhandelsebene um den Endkundenpreis einschließlich der vorhandenen Preisbestandteile. | **ct/kWh**, jährlich; Eurostat `nrg_pc_204_c`, Verbrauchsband 2.500–4.999 kWh/Jahr. Summe aus Energie/Vertrieb, Netz und Steuern/Abgaben desselben Jahres; alle drei Komponenten müssen vorliegen. | 2025: **29/31**, CH und UK fehlen. 2024: **28/31**, zusätzlich LU fehlt. 2015/2016: 0/31; ab 2017 vorhanden, jahresabhängige Lücken. 2026: 0/31. |
| 4 – **CO₂-Intensitätsrückgang ggü. Vorjahr** · `decarbonization_rate_pct` | Fügt der bestehenden CO₂-Intensität eine Entwicklungsrichtung hinzu. Ein niedriger aktueller Wert und eine starke Verbesserung sind unterschiedliche Informationen. | %: `(Intensität Vorjahr − Intensität Jahr) / Intensität Vorjahr × 100`; Ember, zwei vollständige Kalenderjahre. Positiv = Rückgang, negativ = Anstieg; keine Prozentpunkte und keine Änderung der absoluten Emissionsmenge. | Jahreswerte **2016–2025: 31/31**. 2015: kein Vorjahreswert im Bestand. Monatsansicht und 2026-YTD: keine Werte. |

**Konkreter Informationsgewinn, gleiche Basis 2025:** Dänemark und Norwegen haben hohe EE-Anteile (94,2 % / 99,0 %), aber stark unterschiedliche Windanteile (58,7 % / 8,4 %). Frankreich hat eine niedrige CO₂-Intensität von 41,45 gCO₂eq/kWh, zugleich einen Intensitätsanstieg: Die neue Veränderungsspalte zeigt −2,4 %. Deutschland ergänzt den Großhandelspreis um einen Haushaltswert von 38,52 ct/kWh. Das sind unterschiedliche fachliche Aussagen, kein zusammengefasster Länder-Score.

Empfohlene Reihenfolge: Wind und Solar direkt nach dem EE-Anteil, Intensitätsrückgang nach CO₂-Intensität, Haushaltsstrompreis nach Großhandelspreis. Anteile und Veränderung mit einer Nachkommastelle, Haushaltsstrompreis mit zwei; Vorzeichen der Veränderung erhalten. **Die Haushalts-ID trägt historisch `eur_mwh`, der Laufzeitwert ist bereits ct/kWh: nicht erneut umrechnen.** Der nominale Haushaltswert vergleicht das festgelegte Verbrauchsband, nicht Kaufkraft, individuelle Tarife oder die gesamte Belastung eines Haushalts.

## 3. Verbindliche Regeln für Zeitraum und Lücken

1. **Ein gewähltes Kalenderjahr pro Jahresvergleich.** Bei 2025 bleiben fehlende 2025-Werte `—`; weder 2024-Kapazitäten noch 2024-Emissionen oder 2026-Speicherstände dürfen darin als gleichzeitige Werte erscheinen. Der Vorjahresbezug der Veränderungsspalte wird ausdrücklich als „2025 gegenüber 2024“ bezeichnet. Der Karten-Fallback auf ältere Jahre gilt nicht für die Haupttabelle.
2. **Jahreskennzahlen nicht monatlich verteilen.** Haushaltsstrompreis und Intensitätsrückgang in der Monatsansicht ausblenden, mit Hinweis auf die Jahresansicht; keine Wiederholung eines Jahrespreises in zwölf Monatszeilen. Wind und Solar verwenden ausschließlich den gewählten Monat.
3. **2026 ist kein abgeschlossenes Jahr.** Vorhandene Erzeugungsdaten umfassen Januar–Juli für 29 Länder, für CH und MK nur Januar–Mai; Solar fehlt bei RS. Laufzeit-YTD liefert deshalb Wind 31/31 und Solar 30/31, aber keine einheitlichen Länderzeiträume. Ein gemeinsames Vergleichsranking setzt einen identischen, lückenfreien Monatsumfang für Zähler und Nenner sowie alle verglichenen Länder voraus. Bis das nachgewiesen ist, 2026 nur mit tatsächlichem Länderzeitraum als Teilstand darstellen und kein gemeinsames YTD-Ranking daraus ableiten. Keine Hochrechnung auf zwölf Monate oder Vergleich mit vollständigem 2025.
4. **Verfügbarkeit ist keine Vollständigkeitsgarantie.** Im Bestand sind 2026-08-Großhandelspreise noch als vorläufig markiert; die Jahresaggregation schließt sie aus. Auch die abgeschlossenen Preisfenster unterscheiden sich: CH Juni–Juli, ME/MK nur Juli, übrige Länder Januar–Juli. Der Importstand wird nicht allein durch das heutige Datum vollständig. Für Wind/Solar haben August und September 2026 derzeit jeweils 0/31 Länderwerte.
5. **Fehlend und null unterscheiden.** `—` mit Grund wie „kein Wert für 2025“ oder „nur jährlich“; keine Nullsetzung, Interpolation oder Fortschreibung. Länder bleiben sichtbar. Sortierungen schließen fehlende Werte von einem fachlichen Rang aus und stellen sie hinten an. Je Kennzahl verfügbare Länderzahl und Zeitraum nennen; ein allgemeines `data_status=complete` prüft die neuen Eurostat-Spalten nicht.
6. **Keine Gesamtnote.** Sortierung nach einer Kennzahl bewertet nur diese Kennzahl. Hoher Wind-/Solaranteil ist keine Messung von Versorgungssicherheit; der jährliche Intensitätsrückgang hängt auch von Wetter und Erzeugungsmix ab. Quellen- und Qualitätsangaben müssen bei einer späteren Umsetzung zugänglich bleiben, auch bei ausgeblendeten allgemeinen Ranking-Hinweisen.

## 4. Sinnvolle Kandidaten, die vorerst ausscheiden

| Kandidat / Einheit | Potenzieller Nutzen | Datenlücke oder unpassende Zeitbasis / Entscheidung |
|---|---|---|
| Installierte Gesamt-, Wind- und Solarleistung · `capacity_total_gw`, `capacity_wind_gw`, `capacity_solar_gw` · GW | Ergänzt erzeugte Energie um den Anlagenbestand. | **2025: jeweils 0/31**; letzter Jahrgang 2024 jeweils 29/31, CH/UK fehlen. Vorerst ausschließen; neu bewerten, sobald ein gemeinsamer aktueller Jahresbestand vorliegt. GW ist keine gesicherte Leistung. |
| Wind-/Solar-Kapazitätsfaktor · `capacity_factor_wind_pct`, `capacity_factor_solar_pct` · % | Zeigt Erzeugung im Verhältnis zur installierten Leistung. | **2025: 0/31**, 2024 jeweils 29/31, CH/UK fehlen. Keine 2025-Erzeugung durch 2024-Leistung teilen. Zusätzlich ist die Jahresleistung kein nachgewiesener Jahresmittelbestand; deshalb auch bei späterer Abdeckung methodisch einordnen. |
| EEA-Emissionen öffentlicher Strom- und Wärmeerzeugung · `eea_public_electricity_heat_emissions_mtco2eq` · Mt CO₂eq; entsprechende BIP-Intensität · `electricity_heat_emissions_gdp_t_million_eur` · t CO₂eq/Mio. EUR | Offizielles Inventar als Ergänzung zur Ember-Stromintensität. | **2025: jeweils 0/31**, 2024 jeweils 27/31; UK/ME/MK/RS fehlen. Außerdem Strom **und Wärme**, kein gleich abgegrenzter Ersatz für Stromerzeugungsemissionen. Vorerst außerhalb der Haupttabelle. |
| Batterieenergie/-leistung · `battery_energy_gwh`, `battery_power_gw` · GWh/GW | Zusätzliche Dimension der Speicherinfrastruktur. | Snapshot **25.08.2026**, jeweils 28/31; LU/ME/RS fehlen. DE Battery-Charts, andere Länder JRC-Inventar einschließlich Schätzungen. Keine einheitliche Jahresreihe oder Vollerhebung; separat datierte Speichertabelle beibehalten. |
| Pumpspeicherenergie/-leistung · `pumped_storage_energy_gwh`, `pumped_storage_power_gw` · GWh/GW | Zeigt längerfristige Speicherinfrastruktur. | Snapshot **25.08.2026**, jeweils 23/31; DK/EE/FI/HU/LV/ME/MK/NL fehlen. Fehlender Inventareintrag beweist keinen nationalen Nullbestand. Separat belassen. |
| JRC-Wasserkraftinventar · `hydro_plant_capacity_gw`, `hydro_pumping_power_gw`, `hydro_reservoir_energy_gwh` · GW/GW/GWh | Differenziert Wasserkraftbestand und Reservoirenergie. | Snapshot **25.10.2023**, nur 27/31, 19/31 bzw. 21/31. Unvollständiges Anlageninventar; kein zeitgleicher nationaler 2025-Bestand. Karte/Länderprofil mit eigenem Datenstand nutzen. |

## 5. Reserve und bewusst vermiedene Redundanz

- **Erster Reservekandidat:** `electricity_trade_throughput_pct` = (Eurostat-Bruttoimporte + Bruttoexporte) / Ember-Verbrauch × 100, jährlich in %. 2024/2025 jeweils **29/31**, CH/UK fehlen; 2026 0/31. Zeigt grenzüberschreitenden Durchsatz, der im Nettoimportsaldo verborgen bleibt; Werte über 100 % sind möglich und bedeuten keine Importabhängigkeit. Fachlich geeignet, aber zugunsten der Begrenzung auf vier neue Spalten zunächst in Karte/Profil belassen. Falls Handel Vorrang vor Klimatrend erhält, **anstelle** der Veränderungsspalte aufnehmen.
- **BIP-bezogener Verbrauch:** `consumption_gdp_intensity_kwh_eur`, jährlich kWh/EUR, 2024/2025 jeweils 30/31 (UK fehlt), 2026 0/31. Wirtschaftlicher Kontext, aber nominales BIP vermischt Wirtschaftsstruktur, Preisniveau und Wechselkurse; kein belastbarer Effizienz-Score. Vorerst Profil/Zeitvergleich.
- **Keine zusätzlichen Summen:** `low_carbon_share_pct` entspricht EE-Anteil plus Kernenergieanteil; `self_sufficiency_pct` ist aus den vorhandenen Erzeugungs-/Verbrauchswerten berechenbar. Beide 2025 31/31, aber zu wenig zusätzliche Information. Eigenversorgung ist zudem keine Messung stündlicher Autarkie.
- **Keine doppelten Darstellungen:** Geschätzte absolute Stromemissionen (`estimated_generation_emissions_mtco2eq`, 2025 31/31) ergeben sich aus vorhandener Erzeugung und CO₂-Intensität. Der Haushalts–Großhandelspreis-Abstand (`household_wholesale_price_gap_ct_kwh`, 2025 27/31; CH/UK/ME/MK fehlen) wäre nach Aufnahme des Haushaltswerts eine dritte Spalte für dieselben zwei Preise. Keine Einzelkomponenten der Endkundenpreise zusätzlich aufnehmen.
- **Keine Ausweitung auf Mobilität:** BEV-Kennzahlen bleiben in der eigenen EV-Tabelle; theoretische Fahrzeugbatteriekapazität ist keine verfügbare Netzspeicherkapazität. Weitere TWh-/Pro-Kopf-Versionen der Erzeugungsarten bleiben in Karte, Vergleich und Länderprofil.

## 6. Entscheidung und spätere Abnahme

**Empfohlenes Paket: genau die vier Spalten aus Abschnitt 2**, mit 2025 als durchgängigem Referenzjahr. Die zwei Haushaltslücken sind vertretbar, weil 29/31 Länder einen klaren zusätzlichen Preisblick ermöglichen und die fehlenden Länder sichtbar bleiben. Breitere Erweiterungen haben zunächst nachrangige Priorität.

Eine spätere Umsetzung ist fachlich abnahmefähig, wenn sie die oben ausgewiesenen 2024-/2025-Länderzahlen reproduziert, CH/UK beim Haushaltswert 2025 und LU zusätzlich 2024 fehlend lässt, RS bei Solar 2025-07 nicht auf null setzt, den Haushaltswert korrekt in ct/kWh zeigt und 2015/2026 keine Intensitätsveränderung erfindet. Monatsansicht und YTD müssen die Zeitregeln aus Abschnitt 3 erfüllen. Vor Umsetzung Abdeckung erneut aus dem dann aktuellen Snapshot bestimmen.

**Umfang dieser Lieferung:** ausschließlich diese Entscheidungsvorlage. Keine UI-Implementierung, neuen Quellenimporte, Datenbankänderungen, neuen Abhängigkeiten, Commits oder Pushes.

Fachliche Referenzen: [Berechnungen](../src/electricity_atlas/ember_aggregation.py), [Eurostat-Auswahl und Einheiten](../src/electricity_atlas/eurostat_supplement.py), [Beschriftungen](METRIC_LABELING.md), [Ember-Abdeckung](EMBER_COVERAGE.md), [Snapshot-Regeln](JRC_STORAGE_IMPORT.md). Die Auswertung prüft den lokalen Bestand und seine Laufzeitdarstellung; sie ersetzt keine erneute externe Quellenvalidierung.
