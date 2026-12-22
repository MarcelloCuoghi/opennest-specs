# Analisi: revisione completa delle specifiche (RFC 0.1 → 0.2)

- **Data:** 2026-12-21
- **Domanda:** le specifiche RFC-001…006, MR-001, le schede dispositivo e gli artefatti safety sono coerenti, corretti nei fatti e abbastanza precisi da iniziare l'implementazione?
- **Contesto / riferimenti:** `docs/rfcs/`, `docs/research/`, `docs/devices/`, `docs/safety/`, `docs/validation/`; README e CLAUDE.md di `opennest-core`, `nido-android`, `opennest-research`.

## Metodo

1. Lettura integrale di tutti i documenti e verifica incrociata di tipi, stati, ID e rimandi.
2. Ricerca di contraddizioni, alternative non deterministiche, casi non coperti e scenari d'uso reali (fine viaggio, ritorno del conducente, riavvio, Bluetooth spento) simulati a mano sulle tabelle.
3. Verifica delle affermazioni esterne sulle fonti ufficiali, in tre filoni paralleli: piattaforma Android, testi normativi italiani e UE, dati dei prodotti. Esiti in [`fonti-android.md`](fonti-android.md), [`fonti-normative.md`](fonti-normative.md), [`fonti-dispositivi.md`](fonti-dispositivi.md).
4. Riscrittura delle RFC in revisione 0.2 (RFC-007 nuova, 0.1) e aggiornamento degli artefatti.
5. Revisione finale indipendente, senza accesso a questa analisi, e correzione dei rilievi: [`review-finale.md`](review-finale.md).

## Risultati

Ogni rilievo ha un ID `F-NN`, la posizione nella 0.1, il problema e la correzione nella 0.2. Gravità: **B** bloccante (impedisce un'implementazione corretta o produce un comportamento pericoloso), **M** maggiore, **m** minore.

### A. Logica di sicurezza

| ID | Grav. | Dove (0.1) | Problema | Correzione (0.2) |
|---|---|---|---|---|
| F-01 | B | RFC-003 §8–9, RFC-004 §4 | Il caso principale (telefono che si allontana da un seggiolino occupato) produceva solo un «`WARNING` urgente», livello inesistente. `DANGER` e `CRITICAL` erano irraggiungibili: nessun segnale produce `CAREGIVER_SEPARATION`. Con un cuscino e un telefono Nido non avrebbe mai emesso un allarme urgente. | Principio SAF-007 (ambiguità pericolosa); `POSSIBLE_SEPARATION` `CRITICAL` dopo la grazia (RFC-004 §4). `DANGER` resta riservato a una separazione confermata da segnali futuri. |
| F-02 | B | RFC-001 §2, RFC-003 §7 | Nessuna definizione di sessione o viaggio: `JourneyState` senza input, `activeSessionId` senza regole. Impossibile soddisfare l'attivazione automatica e la conferma richieste dall'Allegato A, e definire l'identità degli incidenti. | Sessione di monitoraggio automatica (RFC-003 §7.2), conferma `SESSION_CONFIRMATION` (RFC-004 §9). |
| F-03 | B | RFC-004 §4, RFC-001 §4 | «`MONITORING_LOST` senza evidenza positiva → `WARNING`»: a ogni fine viaggio (bambino tolto, telefono che si allontana) sarebbe partito un avviso. È fatica da allarme garantita (H-15). | Fuori sessione la non osservabilità è normale e non apre incidenti; `MONITORING_LOST` solo per punti ciechi anomali (RFC-003 R11, R12). |
| F-04 | B | RFC-003 §4 | Per i sensori event-driven «l'assessment resta degradato»: con qualunque cuscino reale lo stato sarebbe stato di attenzione per tutto il viaggio. Un cuscino che notifica solo i cambiamenti e si collega dopo che il bambino è seduto non avrebbe mai rilevato la presenza. | `UpdateMode` e `StateOnConnect` nel profilo; validità `ON_CHANGE` legata alla continuità del collegamento; requisito DEV-008 (stato ottenibile dopo ogni connessione). |
| F-05 | B | RFC-004 §6 | Macchina a stati mal formata: `ACKNOWLEDGED` ed `ESCALATING` non sono esclusivi, perché la presa visione «non annulla escalation». `CLOSED` non aveva comportamento. | Ciclo di vita `ACTIVE` / `RESOLUTION_PENDING` / `RESOLVED`; presa visione ed escalation come attributi (RFC-004 §5–6). |
| F-06 | B | RFC-004 §7 | Nessun percorso di risoluzione per la clip (`OPEN` non basta, la risoluzione manuale è vietata) né per un collegamento perso senza ritorno: incidenti aperti per sempre. | Attestazione `ConfirmPhysicalCheck`, distinta dalla presa visione, con INV-010 (RFC-004 §7). |
| F-07 | M | RFC-004 §7 | «La presa visione non annulla escalation obbligatorie» senza dire quali. I prodotti in commercio fermano l'escalation all'intervento dell'utente (MR-001 §3); senza una regola gli avvisi ai contatti sarebbero partiti anche con il conducente tornato. | Presa visione con sospensione limitata (`ackHoldMs`) e riarmo se il rischio persiste (RFC-004 §7–8). |
| F-08 | M | RFC-004 §8 | `afterIncidentOpenMs` misurato dall'apertura: un incidente `WARNING` che diventa `CRITICAL` dopo ore avrebbe eseguito subito tutti gli step critici. | Step relativi a `levelReachedAt[livello]`. |
| F-09 | B | RFC-001 §4, RFC-003 §9, §15 | Tabelle con alternative («`ATTENTION_REQUIRED` o `MONITORING`», «`MONITORING_LOST` / `ATTENTION_REQUIRED`», «Degrado e avviso») in contrasto con SAF-004. | Procedura R0…R14 a prima regola corrispondente (RFC-003 §8.2). |
| F-10 | M | RFC-004 §9 | Nessun intento di arresto: un allarme sonoro avviato non aveva modo di fermarsi a presa visione o risoluzione. | `IntentKind.ALERT_STOP`. |
| F-11 | M | RFC-002 §6, RFC-003 §9 | Bluetooth spento e perdita per distanza non erano distinti in modo deterministico. | Classi di `LinkCause` (locali / compatibili con un allontanamento) e regole R4…R6. |
| F-12 | M | — | Un'eventuale «risoluzione manuale» con il bambino ancora seduto avrebbe chiuso la sessione: un allontanamento successivo non avrebbe più dato allarmi. | INV-010: l'attestazione non chiude la sessione se l'evidenza positiva è corrente. |
| F-13 | M | RFC-004 §10 | Al ripristino non era definito se rieseguire subito gli step scaduti; rischio di escalation o `EMERGENCY` immediate a ogni riavvio. | Nessuno step prima di una valutazione non transitoria; riarmo immediato dell'allarme locale. |

### B. Contratti e tipi

| ID | Grav. | Dove (0.1) | Problema | Correzione (0.2) |
|---|---|---|---|---|
| F-14 | B | RFC-002 §5–6, RFC-003 §5 | `DeviceObservation`, creata dall'adattatore, conteneva `receivedElapsedRealtimeMs` e `bootSessionId`, che per la stessa RFC deve assegnare il Core. | `IngressRecord` con istante assegnato dall'engine (RFC-003 §5, ENG-002). |
| F-15 | B | RFC-002 §7, RFC-005 AND-008 | Mancava la porta di trasporto: adattatori JVM senza Android non possono parlare GATT. Un `connect()` nell'adattatore contraddiceva la proprietà della radio da parte del runtime. | `GattLink`, `identify`, `attach` (RFC-002 §7). |
| F-16 | M | RFC-002 §6, RFC-003 §11 | Stessi fatti da due fonti: `LinkChanged` dell'adattatore con `RADIO_OFF`/`PERMISSION_DENIED` e `RuntimeChanged` del runtime. | `AdapterEvent` e `PlatformEvent` separati (INV-011). |
| F-17 | M | RFC-003 §11 | `RuntimeChanged(monitoringAvailable: Boolean)` contraddiceva RFC-005 («evitare un singolo booleano»). | `PlatformCondition` come insieme. |
| F-18 | M | RFC-003 §2–3 | `HISTORICAL_UNVERIFIED` non esisteva in nessun enum; ciclo di vita memorizzato senza cause delle transizioni. | Validità calcolata a ogni valutazione (RFC-003 §4.1). |
| F-19 | M | RFC-003 §4, OBS-T11 | «Timestamp del futuro» impossibile se il Core assegna l'istante; `max(0, …)` nascondeva le violazioni. | `CLOCK_VIOLATION`, OBS-T11 ridefinito. |
| F-20 | m | RFC-003 §12 | `assessmentRevision` incrementata a ogni input, anche duplicato: OBS-T09 ambiguo. | Revisione solo se l'esito cambia. |
| F-21 | M | RFC-003 §12 | Reducer su `DeviceSafetyMemory` ma input globali (`RuntimeChanged`, `ProcessRecovered`). | `SafetyState` con mappa per dispositivo. |
| F-22 | M | RFC-004 §5 | `triggerReason` singolo; «famiglia del rischio» non tipizzata; `ReasonCode` senza `HARDWARE_ALARM`, `BATTERY_LOW`, `RADIO_OFF`. | `RiskFamily`, `ReasonCode` completo. |
| F-23 | m | RFC-004 §10, §13 | `DeadlineReached(stepId)` senza incidente; `actionRevision` mai definito. | `Tick` + `nextDeadlineAt`; `actionRevision` aumenta al riarmo. |
| F-24 | m | RFC-004 §8–9, RFC-005 §9 | `DeliveryStatus` e `PlatformDeliveryResult` senza corrispondenza; `ANDROID_NOTIFICATION` nel Core neutro; `AlarmActionKind` duplicava `DeliveryChannel`. | Tabella di corrispondenza; `SYSTEM_NOTIFICATION`; un solo enum. |
| F-25 | m | RFC-002 §3.3 | `CapabilityAccess.UNAVAILABLE` mescolava livello di evidenza e disponibilità. | Rimosso: un segnale non accessibile non compare nel profilo. |
| F-26 | M | RFC-002 §9, §11; RFC-006 §6 | Tre classificazioni sovrapposte: profili, stati di supporto, L0–L4. | Solo L0–L4 per la maturità; classe di monitoraggio derivata (RFC-002 §9). |
| F-27 | m | RFC-002 §5 | `signal` e `value` ridondanti (stati incoerenti rappresentabili); `BatteryPercent` inadatto a celle a bottone con il solo flag di batteria scarica; `BATTERY_LOW` sia fault sia segnale. | Segnale derivato dal valore; `Battery(low, percent?)`; batteria solo come segnale. |
| F-28 | M | RFC-002 §5 | `observationId` senza regola di generazione: con un UUID per emissione la deduplica è inefficace. | `dedupKey` deterministica dall'adattatore; ID del record dal Core. |
| F-29 | M | RFC-002, RFC-003 §4 | Parametri di freschezza «per profilo» senza un tipo che li porti. | `ObservationSemantics` e `ProfilePolicy`. |
| F-30 | m | RFC-003 §5 | `ORDERING_UNVERIFIED` citato ma non tipizzato. | `OrderingGuarantee`. |
| F-31 | B | — | Nessun contratto di orchestrazione: ordine dei reducer, commit atomico, scadenze, effetti, ripristino. | RFC-007 e modulo `core-engine`. |
| F-32 | M | RFC-005 §11 | `startMonitoring(deviceIds)` da interfaccia contraddiceva l'attivazione automatica; `RequiresRiskReview(Set<String>)` con il tipo sbagliato. | Abilitazione persistente del monitoraggio; `Set<IncidentId>` (RFC-005 §11). |
| F-33 | M | RFC-001 §2–9 | Tipi in conflitto con RFC-002…004 (`OccupancyState`, `AlarmState`, `DeviceCapability`, `AlarmAction.Resolve`, `OccupancyChanged(Boolean)`). | Deprecati con tabella di corrispondenza (RFC-001 §9). |
| F-34 | m | RFC-001 §11 | Test T01…T12 senza prefisso stabile. | Deprecati e mappati (RFC-001 §8). |
| F-35 | m | RFC-002 §2 | Requisiti MUST senza ID: tracciabilità impossibile. | `DEV-001…011`. |

### C. Coerenza documentale e regole del workspace

| ID | Grav. | Dove (0.1) | Problema | Correzione (0.2) |
|---|---|---|---|---|
| F-36 | M | RFC-005 | Scritta in inglese, contro la regola del workspace (documentazione in italiano). | Tradotta. |
| F-37 | m | Tutte | Intestazioni eterogenee («Versione», «Status», «Stato»); nessuna cronologia delle revisioni. | Intestazione unica in italiano e sezione *Cronologia*, anche nel template. |
| F-38 | m | RFC-002 §13, RFC-005 §14, RFC-006 §16 | Strutture da monorepo (`opennest/`, `transport-ble` nel core) diverse dal workspace multi-repo. | Aggiornate alla struttura reale. |
| F-39 | M | RFC-001, RFC-003 | Il nome `SAFE` invita testi del tipo «al sicuro», vietati dalle regole di comunicazione. | `EMPTY_OBSERVED`. |
| F-40 | m | `docs/devices/qshino.md` | Non segue la convenzione `produttore-modello.md`. | Rinominata `unipoltech-qshino.md`. |
| F-41 | M | RFC-002 §2 | Il SHOULD sul payload grezzo in diagnostica confliggeva con il confine di riservatezza: le esportazioni allegate a issue pubbliche avrebbero pubblicato payload proprietari. | DEV-010: solo locale, opt-in, mai nelle esportazioni predefinite né in segnalazioni pubbliche. |
| F-42 | m | `docs/safety/incident-response.md` | Canale riservato «TBD» mentre `SECURITY.md` lo definisce già. | Rimando a `SECURITY.md`. |

### D. Piattaforma Android

Vedi [`fonti-android.md`](fonti-android.md) per gli esiti puntuali. Rilievi di progetto:

| ID | Grav. | Dove (0.1) | Problema | Correzione (0.2) |
|---|---|---|---|---|
| F-43 | B | RFC-005 §8, RFC-003 §11 | Le scadenze (grazia, escalation) a schermo spento non erano garantite: un servizio in foreground non impedisce la sospensione della CPU, e i timer basati su `uptimeMillis` si fermano durante il deep sleep. | Wake lock parziale limitato alle finestre critiche (RFC-005 §8), H-20, AND-T25. |
| F-44 | M | RFC-005, RFC-006 §8.4 | Il supervision timeout BLE, che precede l'evento di disconnessione, non era considerato nella latenza di rilevamento. | Nota in RFC-003 §4.3 e RFC-005 §7, H-21, AND-T29. |
| F-45 | M | RFC-005 §9 | Nessuna indicazione su come rendere l'allarme acustico percepibile (Allegato A) entro le regole di piattaforma. | Audio con uso «allarme», misurato con Non disturbare e modalità silenziosa (RFC-005 §9), AND-T26. |
| F-46 | M | RFC-005 §3, §13 | `minSdk` 26 proposto, ma la matrice di test parte da Android 12: le versioni 8–11 sarebbero state «supportate» senza alcun test, con il ramo dei permessi di localizzazione da mantenere. | Proposta `minSdk` 31 allineata alla matrice (RFC-005 §3). |
| F-47 | B | RFC-006 H-13 | La convivenza con l'app originale era vista solo come «monitoraggio intermittente» di Nido. Molte periferiche BLE accettano una sola connessione: Nido può impedire al sistema conforme del produttore di dare l'allarme. | H-13 riscritto; RFC-005 §4.4; nessun uso su dispositivi in uso reale. |
| F-48 | m | RFC-005 §8 | L'intervallo non osservato dopo un arresto forzato si poteva solo stimare. | Uso della cronologia delle terminazioni di processo (RFC-005 §10). |
| F-49 | M | RFC-005 §4–5 | Non era definito come Nido parta da sola a ogni viaggio (attivazione automatica). | RFC-005 §4.5: presenza CDM o servizio continuo, da decidere con le misure di M2. |

### E. Normativa

Esiti puntuali in [`fonti-normative.md`](fonti-normative.md). Rilievi di progetto:

| ID | Grav. | Dove (0.1) | Problema | Correzione (0.2) |
|---|---|---|---|---|
| F-50 | M | RFC-006 §2 | Mancava la lettera e) dell'Allegato A punto 1 (attivazione del sistema di comunicazione della lettera g). | REG-10, con l'ambiguità dichiarata. |
| F-51 | M | RFC-006 §2 | Non era scritto che l'obbligo dell'art. 172 c. 1-bis richiede un dispositivo con la dichiarazione del suo fabbricante: Nido non può soddisfarlo. | RFC-006 §2.2; collegamento con H-13. |
| F-52 | M | RFC-006 §2.3 | Responsabilità da prodotto descritta come proposta UE; in realtà la direttiva 2024/2853 è recepita con il D.Lgs. 211/2026 (in vigore dal 2026-12-06). | Testo e date aggiornati; vincolo di distribuzione non commerciale (REG-13). |
| F-53 | m | RFC-006 §2.3 | GPSR presentato come applicabile all'app in sé, cosa che il testo non dice. | Citato l'art. 6 par. 1 lett. c) per la combinazione con un prodotto. |
| F-54 | m | RFC-006 §17 | Link a Normattiva rotto (`dataVigenza` non valida). | URN stabile. |

### F. Mercato e dispositivi

Esiti puntuali in [`fonti-dispositivi.md`](fonti-dispositivi.md). Rilievi di progetto:

| ID | Grav. | Dove (0.1) | Problema | Correzione (0.2) |
|---|---|---|---|---|
| F-55 | M | MR-001 §3 | Fatti errati o non sostenuti dalle fonti: Chicco «4 dispositivi» (il manuale dice 3), Babyguard «batterie sostituibili» (non lo sono), Qshino attribuito a «Unipol» (fabbricante UnipolTech), Bébé Confort accomunato a Maxi-Cosi. | MR-001 0.2 corretta; fonti secondarie marcate [SEC]. |
| F-56 | M | MR-001 §3, §6 | 6 link rotti o non verificabili; prezzi non verificabili presentati come ufficiali; «economica», «diffuso» senza fonte. | Link sostituiti o marcati; prezzi «da verificare»; roadmap motivata con fonti. |
| F-57 | M | MR-001 §5 | Non era rilevato che quasi tutti i produttori dichiarano **un solo smartphone connesso alla volta**: conferma concreta di H-13. | Colonna nella matrice §4 e implicazione in §5; RFC-002 §10. |
| F-58 | m | MR-001 §2 | Ipotesi di una piattaforma comune a più marchi non documentata. | Riportata solo come ipotesi di ricerca. |

## Decisioni da confermare

Scelte di progetto che la revisione 0.2 propone e che spettano al curatore. Ognuna è già scritta nelle RFC; se il curatore ne cambia una, le RFC indicate vanno riviste.

| ID | Decisione | Dove | Alternativa scartata e motivo |
|---|---|---|---|
| D-01 | *Modificata dal curatore il 2026-12-22.* La perdita del collegamento durante una sessione con presenza, dopo la grazia, è `POSSIBLE_SEPARATION` `CRITICAL` (SAF-007), **salvo in viaggio**: se quando il collegamento cade telefono e seggiolino viaggiano insieme (veicolo in movimento secondo un dato recente, collegamento connesso per tutto il viaggio, durato almeno `coTravelMinMs`), si apre solo `MONITORING_DEGRADED` `WARNING`; l'allarme critico parte alla prima interruzione (a piedi, contesto sconosciuto o non confermato entro `motionMaxAgeMs`, sosta oltre `vehicleStopToleranceMs`, ripristino del processo). Una perdita durante una sosta non è in viaggio. Regola rivista dopo una revisione indipendente, che aveva trovato tre casi di avviso senza limite nella prima stesura. Senza contesto di viaggio vale il `CRITICAL`. Contesto da riconoscimento dell'attività o velocità GPS, solo come categoria (RFC-003 §5.5, RFC-005 §6.3, H-34) | RFC-001 §1, RFC-004 §4 | `WARNING`: con un cuscino e un telefono Nido non avrebbe mai dato un allarme urgente (F-01). |
| D-02 | Sessione automatica: inizia con la prima evidenza positiva; finisce con `NO_LOAD`/`OPEN` correnti e diretti, con un'attestazione o con la disattivazione. Per la clip, `OPEN` chiude la sessione pur non provando che il bambino sia stato tolto, e l'interfaccia lo dichiara. | RFC-003 §7.2, INV-010 | Sessione avviata dall'utente: contraria all'Allegato A 1(b). Clip che non chiude mai la sessione: allarme a ogni fine viaggio (H-15). |
| D-03 | `ConfirmPhysicalCheck` è l'unica via manuale di risoluzione, distinta dalla presa visione e confermata in due passi; non chiude la sessione se un'evidenza positiva è corrente. | RFC-004 §7, ALM-T24, ALM-T30, OBS-T27, OBS-T28 | Risoluzione manuale libera: chiuderebbe incidenti con il bambino a bordo (F-12). |
| D-04 | La presa visione sospende il suono per `ackHoldMs` e poi riarma se il rischio persiste; `EMERGENCY` è solo locale nella serie 0.x. | RFC-004 §7–8 | Presa visione definitiva: rischio di silenzio con il bambino in auto. Contatti remoti: fuori ambito (D-07). |
| D-05 | `SAFE` diventa `EMPTY_OBSERVED` e non si ripristina mai dalla persistenza. | RFC-003 §8.1, RFC-001 §9 | `SAFE`: invita testi rassicuranti vietati (F-39). |
| D-06 | `minSdk` 31, `targetSdk` 36. | RFC-005 §3.2 | `minSdk` 26: versioni 8–11 senza test e senza API di presenza CDM; costo: circa il 22% dei dispositivi esclusi. |
| D-07 | Ambito 0.x: un telefono per dispositivo, nessun canale remoto, solo BLE GATT e simulatore. | RFC-002 §1, RFC-004 §12, RFC-005 §16 | Ambito più ampio: moltiplica i casi non verificabili prima del primo adattatore reale. |
| D-08 | *Modificata dalla revisione finale (C-01).* Bluetooth spento o permesso revocato durante una sessione: `MONITORING_DEGRADED` `WARNING` finché la condizione è presente, per al massimo `localLossEscalationMs`; poi `POSSIBLE_SEPARATION` `CRITICAL` (R4, poi R6). Prima della modifica: `WARNING` senza limite di tempo. | RFC-001 SAF-007, RFC-003 R4 e R6, RFC-004 §4, ALM-T33, ALM-T37, OBS-T35 | `CRITICAL` subito: tratterebbe un'azione deliberata dell'utente come un allontanamento. `WARNING` senza limite: il conducente spegne il Bluetooth e poi si allontana senza alcun allarme (H-03). |
| D-09 | Nuovo modulo `core-engine` (RFC-007), condiviso da app, simulatore e test. | RFC-007 | Orchestrazione nel runtime Android: ordini di esecuzione diversi tra app e test (F-31). |

Le decisioni D-10…D-18, nate dalla revisione finale e dalla seconda verifica, sono in [`review-finale.md`](review-finale.md#nuove-decisioni-da-confermare).

**Esito (2026-12-22).** Il curatore ha confermato D-02…D-18 e le altre proposte, e ha modificato D-01 come sopra. RFC-001…004 e RFC-007 sono `Accepted`; RFC-005 e RFC-006 restano in bozza fino a M2 e G0. Primo dispositivo per il G0: UnipolTech Qshino; revisore di sicurezza per la 0.x: il curatore.

## Conclusioni e raccomandazione

La 0.1 non era implementabile: il caso principale non dava un allarme urgente, mancava il concetto di sessione e mancava un contratto di orchestrazione. La 0.2 corregge i 6 rilievi bloccanti di logica, i 4 di contratto e i 3 di piattaforma. Tutte le affermazioni esterne sono ora verificate su fonti ufficiali o marcate come da verificare.

La revisione finale indipendente ha trovato altri 17 rilievi bloccanti (14 dopo il consolidamento) nella parte dinamica (tempo, collegamenti ripetuti, riarmo, ripristino, attestazione, effetti, Bluetooth su Android), tutti corretti: [`review-finale.md`](review-finale.md).

Raccomandazione: dopo la conferma delle decisioni D-01…D-18, portare RFC-001…004 e RFC-007 ad `Accepted` e iniziare dal Core secondo il [piano di avvio](piano-di-avvio.md). RFC-005 e RFC-006 possono restare in bozza fino alle misure della milestone M2 e al gate G0 del primo dispositivo.

## Follow-up

- [x] Il curatore conferma o modifica le decisioni D-01…D-18 (2026-12-22, D-01 modificata).
- [x] Portare le RFC a `Accepted` dopo la conferma.
- [x] Primo dispositivo per il G0: UnipolTech Qshino. Revisore di sicurezza per la 0.x: il curatore (RFC-006 §13); per il G4 serve un revisore indipendente.
- [ ] ADR per la forma definitiva di `GattLink` al primo adattatore reale.
