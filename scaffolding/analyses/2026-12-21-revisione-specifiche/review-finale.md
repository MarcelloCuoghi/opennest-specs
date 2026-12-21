# Revisione finale indipendente

**Data:** 2026-12-21
**Oggetto:** specifiche 0.2 (RFC-001…007, artefatti safety e validation, schede dispositivo, MR-001, README e istruzioni dei repo).

## Metodo

Tre revisori indipendenti, eseguiti in parallelo. Ciascuno ha letto i documenti; nessuno aveva accesso a questa analisi né alle conclusioni dell'autore della revisione.

| Revisore | Ambito | Metodo | Esito |
|---|---|---|---|
| R1 | Logica di sicurezza (RFC-001, 003, 004, con 002 e 007) | Simulazione a mano di 12 famiglie di scenari sulle tabelle | 6 B, 15 M, 11 m, 8 domande |
| R2 | Implementabilità dei contratti (core-api, core-safety, core-alarm, core-engine) | Scheletro dei tipi Kotlin, firme, calcolabilità degli esiti, test | 9 B, 23 M, 8 m |
| R3 | Runtime Android, validazione e conformità, documentazione, coerenza tra repo | Verifica su developer.android.com, Play, AOSP e Normattiva; confronto tra documenti | 2 B, 17 M, 11 m |

I rapporti integrali sono conservati fuori dal repository (`scaffolding/scratch/review-r{1,2,3}.md` del workspace, non versionata). Qui si registrano i rilievi consolidati e la loro risoluzione.

**Giudizio comune dei revisori sulla 0.2 prima delle correzioni:** la parte statica (dimensioni separate, validità calcolata, osservazioni solo dagli adattatori, sessione automatica, SAF-007 sulla perdita del collegamento, normativa) è solida. Non era però ancora implementabile né sicura nella parte **dinamica**: tempo, eventi di collegamento ripetuti, riarmo, ripristino, attestazione, deduplica, esecuzione degli effetti, stato del Bluetooth su Android. In ciascuno di questi punti esisteva una sequenza concreta che portava al silenzio con rischio persistente, a un incidente mai chiudibile o a due implementazioni conformi con esiti diversi.

## Rilievi consolidati e risoluzione

Ogni voce `C-NN` raccoglie i rilievi equivalenti dei tre revisori e fissa la correzione adottata. Gravità: la massima tra quelle assegnate.

### Logica di sicurezza (RFC-001, RFC-003, RFC-004)

| ID | Grav. | Rilievi | Problema | Risoluzione |
|---|---|---|---|---|
| C-01 | B | R1-01, R2-23, R3-13 | Bluetooth spento in sessione: solo `WARNING`, per sempre; la causa locale restava valida anche dopo la riaccensione, quindi un allontanamento successivo non dava mai `CRITICAL`. | (a) La causa locale vale solo finché la `PlatformCondition` corrispondente è presente; alla sua rimozione con collegamento non connesso: `lastLossCause = UNKNOWN`, nuovo `notConnectedSince`, grazia di ripristino → R5, R6. (b) Precedenza fissa in R4: permesso, poi radio. (c) La causa locale rinvia l'allarme critico solo per `localLossEscalationMs` (simulazione 60 s), perché la lettura innocua (adulto presso il seggiolino) è plausibile solo per un tempo limitato. R4 vale finché `now − notConnectedSince < localLossEscalationMs`; oltre si applica R6 (`LINK_LOST_WITH_POSITIVE_HISTORY`, con la causa locale come motivo secondario), che apre `POSSIBLE_SEPARATION` `CRITICAL` e rende `SUPERSEDED` il `MONITORING_DEGRADED`. *Scelta fatta in fase di applicazione, al posto dell'innalzamento a `CRITICAL` del `MONITORING_DEGRADED` proposto all'inizio:* `MONITORING_DEGRADED` si risolve quando il suo motivo scompare (C-10). Un incidente critico di quella famiglia si sarebbe quindi chiuso alla riaccensione del Bluetooth, contro la regola per cui la riconnessione non risolve un allarme critico. La famiglia di separazione ha già le regole giuste di risoluzione e di attestazione. (d) SAF-007 motivato per entrambi i casi; regola del workspace corretta. Test OBS-T35, ALM-T37; ALM-T27 e ALM-T33 riformulati. |
| C-02 | B | R1-02, R1-14, R2-23 | `notConnectedSince`/`connectedSince` riscritti a ogni `LinkChanged`: tentativi falliti, collegamento intermittente o eventi duplicati azzeravano grazia e sincronizzazione senza limite. Nessun ordine tra eventi di collegamento. | `connectionId` monotono in `LinkChanged`, eventi obsoleti rifiutati; stesso stato e stessa connessione = idempotente; `notConnectedSince` solo nel passaggio da `CONNECTED` a non connesso, `connectedSince` solo nel passaggio a `CONNECTED`; `primaryNotCurrentSince` in sessione: oltre `G + syncTimeoutMs` i motivi transitori cessano (R6 o `SENSOR_STATE_UNKNOWN`). `cause` facoltativa salvo `DISCONNECTED`/`UNAVAILABLE`. Test OBS-T36…T38. |
| C-03 | B | R1-03, R1-09, R2-06, R1-21, R2-12 | Ritorno da `RESOLUTION_PENDING` ad `ACTIVE` senza riarmo: silenzio al secondo allontanamento. Esempio B incoerente con la regola di `EMERGENCY`. ALM-T27 impossibile. | `armedAt` nell'incidente; step ed `EMERGENCY` misurati da `max(levelReachedAt[l], armedAt)`. Riarmo (`actionRevision + 1`, step azzerati, presa visione annullata, `armedAt = now`) a: scadenza della presa visione con incidente `ACTIVE` ≥ `CRITICAL`, ritorno in `ACTIVE`, ripristino. Ordine canonico in una chiamata: ciclo di vita, presa visione e riarmo, livello, step. Esempio B confermato (EMERGENCY a 02:05) con la formula esplicita. ALM-T27 riformulato su C-01(c), ALM-T35 e ALM-T36 precisati. |
| C-04 | B | R1-04, R2-09 | L'attestazione risolveva solo gli incidenti «della sessione corrente»: incidenti di sessioni chiuse o senza sessione (clip dopo `POSSIBLE_SEPARATION`, allarme hardware) mai chiudibili; esito dipendente dall'ordine interno. | `ConfirmPhysicalCheck(deviceId)` risolve tutti gli incidenti non risolti del dispositivo delle famiglie di separazione, `HARDWARE_ALARM` e `MONITORING_DEGRADED`, con qualunque `sessionId`. Ordine nell'engine: sicurezza (`Attestation`), poi allarme (`UserAction`), poi `AssessmentChanged`. `HARDWARE_ALARM`: risoluzione per evidenza con `LocalAlarm(false)` corrente anche senza sessione; dopo un'attestazione si riapre solo con un nuovo record `LocalAlarm(true)`. Test ALM-T38…T40, ENG-T16. |
| C-05 | B | R1-05, R2-06, R2-17 | Ripristino: incidente `EMERGENCY` non riarmato; contraddizione tra «riarmo immediato» e «nessuno step prima di una valutazione non transitoria»; istanti di un boot precedente senza regola. | Ogni incidente `ACTIVE` ≥ `CRITICAL` si riarma e riesegue subito gli step a ritardo 0 del livello `CRITICAL` e del livello corrente (eccezione esplicita); gli altri step ed `EMERGENCY` attendono una valutazione non transitoria **dello stesso dispositivo**. Nello stesso boot una presa visione valida resta valida. Con boot cambiato: presa visione annullata e istanti dell'incidente riportati a `now`. Helper `elapsedSince` nullo tra boot diversi. Test ALM-T41, ALM-T42. |
| C-06 | B | R1-06, R2-04, R1-13 | Deduplica senza ambito: la rilettura invariata dopo la riconnessione (DEV-008) era scartata come duplicato, con `EMERGENCY` accanto al bambino o nessuna nuova sessione. Memoria insufficiente per ordinare; epoche non ordinabili; RFC-002 e RFC-003 divergenti. | Deduplica limitata alla stessa connessione; su una connessione nuova la stessa coppia (epoca, sequenza) è un **rinnovo** accettato; sequenza inferiore → `OBSOLETE_SEQUENCE`. Coppia valutata solo con `DEVICE_SEQUENCE`; `DEVICE_SEQUENCE` senza sequenza → `SCHEMA`. `OrderingMemory` con epoca corrente ed epoche ritirate. `dedupKey` unica per emissione, non per contenuto. Gli input rifiutati non consumano sequenze. Idoneità di classe: primario `DIRECT` con ordinamento verificato. Test OBS-T39…T41. |
| C-07 | M | R1-16 | Uno stato letto alla connessione poteva essere un valore in cache e risolvere un `CRITICAL`. | `connectSampleFresh` in `ObservationSemantics`, da provare al G0; se falso, la prima lettura dopo una connessione non riduce il rischio. Test OBS-T42. |
| C-08 | M | R1 (D-07) | Un solo campione `NO_LOAD` chiudeva la sessione: una lettura spuria con il bambino seduto toglieva ogni allarme successivo. | `sessionEndConfirmMs` (simulazione 2 s): la fine per evidenza richiede che l'evidenza resti corrente per l'intervallo; motivo secondario `SESSION_END_PENDING`. Hazard H-29. Test OBS-T43. |
| C-09 | B | R2-03, R1-17 | La valutazione non portava il motivo principale né lo stato dell'allarme hardware: classificazione e transitorietà non univoche; `SessionEvent` mai definito. | `primaryReason`, `localAlarm` e `localAlarmRecordId` in `SafetyAssessment`; `SessionEvent` in `core-api`. Transitoria = motivo principale `LINK_INTERRUPTED` o `SYNC_PENDING`. |
| C-10 | M | R2-15, R1-18, R1-19, R2-19, R1-12, R2-29 | Incidenti fuori sessione contraddittori; avviso a ogni riavvio notturno; batteria duplicata per sessione e mai chiusa; percorso d'avviso duplicato per dispositivo; R0/R1 con sessione aperta violavano INV-008; INV-010 falso per costruzione. | Fuori sessione si aprono solo `HARDWARE_ALARM` e `DEVICE_BATTERY_LOW`. Identità: batteria per dispositivo; `ALERT_PATH_COMPROMISED` unico per telefono. `MONITORING_DEGRADED` si risolve quando il suo motivo scompare. Disattivazione o rimozione con sessione o incidenti aperti richiedono `riskReviewConfirmed`, altrimenti `RISK_REVIEW_REQUIRED`. R0/R1 solo senza sessione; in sessione un profilo non idoneo dà `FIRMWARE_UNSUPPORTED` e R5/R6 restano applicabili. INV-010 riformulato. Test OBS-T44, OBS-T45, ALM-T46. |
| C-11 | M | R1-07, R1-11, R2-11, R2-13, R1-27, R3-07 | Allarme non ripetuto; audio condiviso tra incidenti fermato dalla presa visione di un altro; sospensione per canale non esprimibile; disponibilità dei canali non calcolabile; `ALERT_PATH_COMPROMISED` ricorsivo e mai risolto; intensità tramite volume di sistema. | `ALERT` su audio e vibrazione per `CRITICAL`/`EMERGENCY` continuo fino ad `ALERT_STOP` o riarmo; `ALERT_STOP` ferma solo il contributo dell'incidente. `critical-0` diviso in parte visiva e sonora. Step applicabile solo se il livello minimo è stato raggiunto. Condizione di canale solo per il remoto. Regole di apertura e chiusura del percorso d'avviso senza ricorsione. Intensità = guadagno del player entro il volume dello stream. Test ALM-T43, ALM-T47. |
| C-12 | M | R2-14, R1-22 | Emissione degli intenti non specificata (ingresso in `RESOLUTION_PENDING`, aggiornamenti, conferma di sessione con alternativa); snooze senza effetto; presa visione su `WARNING` che aumentava le notifiche. | Tabella normativa transizione → intenti. `SESSION_CONFIRMATION` su notifica e vibrazione. L'ingresso in `RESOLUTION_PENDING` ferma audio e vibrazione. `WARNING` = notifica persistente senza ripetizioni; la presa visione su `WARNING` non riarma. `SnoozeWarning` riservato, fuori dalla 0.x. Test ALM-T45. |
| C-13 | M | R2-10, R1-28 | Chiave di idempotenza: due `ALERT_UPDATE` della stessa revisione collidevano; formato non definito. | Chiave `v1/<I:incidentId \| S:sessionId>/<intentSeq>/<channel>/<recipient \| ->` con `intentSeq` monotono per incidente; caratteri degli ID vincolati. Test ALM-T48. |
| C-14 | M | R1-08, R2-27 | Un `Tick` perso seguito da un altro input saltava la transizione (cinque minuti di separazione senza incidente né traccia). | Prima di un input diverso da `Tick`, se una scadenza è già passata l'engine elabora e salva un `Tick`; ogni chiamata ai reducer rivaluta tutti i dispositivi. Test ENG-T12. |
| C-15 | M | R1-25 | Crash dell'app durante la guida con riconnessione più lunga di *G*: `CRITICAL` al volante. | `recoveryGraceMs` (simulazione 10 s) per l'intervallo che inizia con un ripristino o con la rimozione di una causa locale. Test OBS-T48. |
| C-16 | M | R1-20, R2-08 | Stato illeggibile: sessioni e incidenti critici persi, al più un `WARNING` (contro INV-009). | Con `LoadResult.Unreadable` i `Configure` del processo creano una **sessione presunta** (`origin = STATE_LOSS`) per ogni dispositivo abilitato: vale la logica normale (R5/R6, oppure lettura fresca). Falsi allarmi possibili e dichiarati (H-30). Test OBS-T49, ENG-T14. |

### Contratti e implementabilità (RFC-002, RFC-003, RFC-004, RFC-007)

| ID | Grav. | Rilievi | Risoluzione |
|---|---|---|---|
| C-17 | B | R2-01, R2-35 | Tipi mancanti definiti in `core-api`: `PhysicalSignal`, `Transport`, `CapabilityAccess`, `MonitoringClass`, `SessionEvent`, `TerminationCause`, `RecoveryGap` (una sola definizione), tipi di supporto di `GattLink` (provvisori, marcati sperimentali). `DeviceProfile` riordinato: `transportRequirements`, capacità uniche per segnale, regole di validazione, unità di `deviceTimestamp`, intervallo di temperatura. |
| C-18 | B | R2-02 | `AlarmState`, `OutboxEntry`, `AlarmDeviceContext` definiti. |
| C-19 | B | R2-05 | `wallClockMs` passato a entrambi i reducer; l'engine legge `WallClock` una volta per input. |
| C-20 | B | R2-07, R1-10 | Effetti: insieme `inFlight`; esecuzione seriale per (incidente o sessione, canale) in ordine di outbox; intenti di revisione superata non eseguiti; eccezione → ricevuta `UNKNOWN`; cancellazione → nessuna ricevuta. Test ENG-T13, ENG-T17. |
| C-21 | B | R2-08, R3-12 | `LoadResult` (`Empty`, `Loaded`, `Unreadable`); `PersistedState`; `StateCommit` come snapshot completo; `start(previous: RecoveryGap?)`. |
| C-22 | M | R2-16 | Candidati di `nextEvaluationAt`/`nextDeadlineAt` in elenco chiuso; minimo strettamente successivo a `now` e dello stesso boot; confini `≥` uniformi. |
| C-23 | M | R2-18, R2-24 | Ogni chiamata rivaluta tutti i dispositivi; formule degli ID; ordinamenti; `revision` da 1; `evaluatedAt`; motivi vuoti solo in R14. |
| C-24 | M | R2-19, R2-20, R2-21, R3-10 | `Configure` con `receivedAt`, `firmwareSupported`, `riskReviewConfirmed`, `stateLost`; policy validata alla configurazione (`POLICY_MISSING`); età massima per segnale; `Identification` sealed; firmware letto a ogni connessione. |
| C-25 | M | R2-22, R1-23 | Ciclo di vita di fault e disponibilità: cancellati da un record più recente, da `AVAILABLE` o da una nuova connessione; `affectedSignals` vuoto = tutti; `UNAVAILABLE` in R7 = `DEVICE_FAULT`. |
| C-26 | M | R2-25, R1-15 | Porte: `scheduleAt(at, urgency)` e callback; scope delle coroutine; `submit` atomico e FIFO, ammesso prima di `start`; `close()`; fase dello snapshot. Il runtime attende `submit(CONNECTED)` prima di raccogliere `attach`. |
| C-27 | M | R2-26, R1-26 | Commit fallito: eccezione; stato in memoria conservato; ritentativo a ogni input; snapshot con `persistenceDegraded`. Test ENG-T15. |
| C-28 | M | R2-28 | Contratto delle coroutine di `DeviceAdapter` e `GattLink`: scope del runtime, comportamento dopo la caduta, nessuna eccezione dall'adattatore, buffer senza perdite. |
| C-29 | M | R2-30, R2-31 | Audit dei reducer limitato ai campi calcolabili, `AuditEnvelope` dell'engine; `profileId` nel record d'ingresso; `PersistedState` unica fonte dello stato di sicurezza e allarme, configurazione del runtime separata. |
| C-30 | M | R2-32, R2-33 | Test riscritti o spostati: OBS-T16/ALM-T01 con evidenza iniettata; ALM-T02 testo → app; ALM-T12 fuori 0.x; ALM-T20 criterio osservabile; CAP-08 solo Core; CAP-12 aspettativa concreta; precondizioni di OBS-T06/T08 ecc. |
| C-31 | m | R2-34…R2-40, R1-29…R1-31 | Precisazioni: `ConditionsChanged` porta l'insieme completo; `ProcessRecovered` e piattaforma; `fromRecovery`; `CLOCK_VIOLATION` controllato solo nel reducer; `ACTIVE → RESOLVED` diretto ammesso; confine della presa visione; retention dell'outbox; ricevute sconosciute; predicato di maturità operativa (`SIMULATED` non è ≥ L3); INV-004 allineato; rimandi imprecisi. |

### Runtime Android (RFC-005)

| ID | Grav. | Rilievi | Risoluzione |
|---|---|---|---|
| C-32 | B | R3-02 | Bluetooth spento o stack riavviato senza callback GATT: `ACTION_STATE_CHANGED` e morte del binder → `LinkChanged(DISCONNECTED, RADIO_OFF)` per ogni dispositivo (AND-018). Nel Core, `RADIO_OFF` o `TRANSPORT_PERMISSION_MISSING` forzano il collegamento a non connesso. Test AND-T31, OBS-T46. |
| C-33 | M | R1-14 | Vitalità del collegamento in sessione per profili `ON_CHANGE` (AND-017), H-25. |
| C-34 | M | R3-03 | La revoca di un permesso termina il processo: nessuna mappatura in-process; ripristino con `REASON_PERMISSION_CHANGE`; AND-T05 e AND-T30 riscritti; limite in RFC-001 §6 e H-31. |
| C-35 | M | R3-04, R3-24 | Riavvio senza sblocco (Direct Boot) e ibernazione: limiti dichiarati, valutazione in M5, test AND-T32, AND-T33; H-32. |
| C-36 | M | R3-05 | AND-016 deterministico: una terminazione voluta dall'utente non cambia lo stato desiderato; alla ripartenza il monitoraggio riprende con un avviso e la causa; si disattiva solo con `disableMonitoring`. AND-T03 diviso in AND-T03 (Task Manager), AND-T34 (arresto forzato), AND-T35 (rimozione dai recenti). |
| C-37 | M | R3-06 | Ciclo di vita del servizio per strategia; nessun elemento del percorso d'allarme dipende dal binding CDM o dall'allowlist (AND-020); test AND-T36 (dispositivo già presente all'inizio del viaggio), AND-T37 (scomparsa CDM durante un incidente); opzione `systemExempted` documentata. |
| C-38 | M | R3-07 | Audio su Android 17: regole allineate (target ≤ 36: FGS non `shortService`; target ≥ 37: permesso di allarme esatto concesso); verifica della concessione; AND-T26 in tre configurazioni; intensità entro il volume dello stream; canale con `FLAG_INSISTENT` come secondo percorso da valutare. |
| C-39 | M | R3-08 | Test d'avviso eseguito dal servizio a schermo spento, con esito dell'audio focus; AND-T21 aggiornato; H-33. |
| C-40 | M | R3-09, R3-27 | Tabella normativa blocco → prontezza → condizione; senza notifiche percorso critico `UNAVAILABLE`; localizzazione solo per l'associazione; sotto L3 stato `EXPERIMENTAL_ACTIVE`, mai verde (AND-022). «Protezione compromessa» → «monitoraggio compromesso». |
| C-41 | M | R3-11 | Connessione in background persistente (`autoConnect`, `TRANSPORT_LE`), retry limitati solo per le connessioni dirette, niente reset GATT volontari in sessione (AND-019); test AND-T38. |
| C-42 | M | R3-14 | AND-013: eccezione alla coesistenza solo da L3 nell'ambito validato; RFC-006 §2.2 e H-13 allineati. |
| C-43 | m | R3-20…R3-23, R3-25, R3-26, R3-29 | Matrice di piattaforma corretta; limiti di Doze come intervallo da misurare, variante con listener vietata per le scadenze critiche; manifest completato e `allowBackup="false"`; stato GATT 0x08 grezzo; test aggiunti (AND-T39…T42); redazione di MAC, nomi e identificativi; batteria del telefono (REG-05). |

### Documentazione, validazione e conformità

| ID | Grav. | Rilievi | Risoluzione |
|---|---|---|---|
| C-44 | B | R3-01 | «Non usare come *unica* protezione» lasciava intendere un uso in aggiunta: in `SECURITY.md` (tre repo), RFC-001 e `nido-android/CONTRIBUTING.md` diventa «non usarlo come protezione antiabbandono, né da solo né in aggiunta al dispositivo del produttore, e mai con un bambino a bordo»; prove solo con carichi rappresentativi e mai su un dispositivo in uso reale. |
| C-45 | M | R3-15, R1-32 | Registro degli hazard come unica fonte: campi `causal_chain`, `severity`, `requirements`, `verification_tests`, `uncertainty`, `residual_risk`; testo allineato a RFC-006 §5; nuovi H-25…H-33. |
| C-46 | M | R3-16 | Matrice VAL con `preconditions`, `steps`, `expected`, `acceptance`, `related_tests`; VAL-03/04/05 divisi. |
| C-47 | M | R3-17 | Formato dei risultati completato (build fingerprint, target SDK, OEM e politica energetica, versione dell'adattatore, strategia, campioni, latenze, `privacy_checked`). |
| C-48 | M | R3-18 | Modello di scheda, checklist G0 e metodo di ricerca con i campi di semantica e trasporto (RFC-002 §4). |
| C-49 | M | R3-19 | Fonti puntuali in MR-001 e nelle schede, oppure «da verificare»; prefisso del nome BLE tolto dalla scheda pubblica finché non è verificato al G0; [SEC] in RFC-002 §10. |
| C-50 | m | R3-27, R3-28, R3-30 | Liste di termini vietati complete («sicura», «funziona sempre in background»); indici e rimandi allineati; segnaposto marcati; testo rimasto in inglese tradotto. |

## Domande dei revisori e decisione

| Domanda | Decisione |
|---|---|
| Per quanto resta plausibile la lettura innocua con causa locale? (R1 D-01) | `localLossEscalationMs`, valore da analisi dei rischi; simulazione 60 s (C-01). |
| Il suono continua in `RESOLUTION_PENDING`? (R1 D-02) | No: l'ingresso ferma audio e vibrazione, la notifica resta (C-12). |
| Cuscino più lento della disconnessione a fine viaggio? (R1 D-03) | Misura obbligatoria al G0: latenza di `NO_LOAD` alla rimozione rispetto a supervision timeout + *G*; profilo non idoneo se la supera nei casi tipici. |
| Batteria del sensore esaurita in guida → `CRITICAL`? (R1 D-04) | Sì, per SAF-007; il testo cita `BATTERY_LOW` se era presente. |
| Valutazione non transitoria riferita al dispositivo? (R1 D-05) | Sì (C-05). |
| Ripristino nello stesso boot con presa visione valida? (R1 D-06) | La presa visione resta valida; il riarmo avviene alla sua scadenza (C-05). |
| Isteresi di fine sessione? (R1 D-07) | `sessionEndConfirmMs` (C-08). |
| Attestazione per seggiolino o per dispositivo? (R1 D-08) | Per dispositivo nella 0.x; l'interfaccia può inviarne una per ogni dispositivo dello stesso veicolo. |

## Nuove decisioni da confermare

Si aggiungono a D-01…D-09 del README di questa analisi (D-08 è modificata).

| ID | Decisione |
|---|---|
| D-08 (modificata) | Bluetooth spento o permesso revocato in sessione: `MONITORING_DEGRADED` `WARNING`; dopo `localLossEscalationMs`, `POSSIBLE_SEPARATION` `CRITICAL` (R4 limitata nel tempo, poi R6). La causa locale vale solo finché la condizione è presente. |
| D-10 | L'ingresso in `RESOLUTION_PENDING` ferma audio e vibrazione. |
| D-11 | `SnoozeWarning` fuori dalla 0.x; `WARNING` come notifica persistente senza ripetizioni. |
| D-12 | Stato illeggibile → sessione presunta per ogni dispositivo abilitato, con possibili falsi allarmi. |
| D-13 | Isteresi di fine sessione `sessionEndConfirmMs`. |
| D-14 | Una terminazione dell'app voluta dall'utente non disattiva il monitoraggio: alla ripartenza riprende con un avviso. |
| D-15 | Uso accanto a un dispositivo reale solo da L3 nell'ambito validato. |

## Nuovi ID

- Invarianti: INV-012.
- Requisiti: DEV-012, DEV-013; OBS-014…OBS-018; ALM-016…ALM-019; ENG-011…ENG-014; AND-017…AND-022 (AND-016 riscritto).
- Test: CAP-18…CAP-22; OBS-T35…T49; ALM-T37…T50; ENG-T12…T19; AND-T31…T42; VAL-25…VAL-33 (divisione di VAL-03, VAL-04, VAL-05) e VAL-34…VAL-41.
- Hazard: H-25…H-33.
- Valori nuovi di enum: `RejectReason.SEQUENCE_CONFLICT`, `ReasonCode.SESSION_END_PENDING`, `ResolutionKind.MONITORING_DISABLED`, `SessionOrigin.STATE_LOSS`.
- ID deprecati senza rinumerazione: nessuno. Cambiano aspettativa, con annotazione nelle RFC: ALM-T06, ALM-T27, ALM-T35, ALM-T36, ENG-T10, oltre a OBS-T05, T08, T11 della 0.2. CAP-08 è spostato su AND-T05 e resta come rimando.

## Seconda verifica indipendente

Dopo l'applicazione delle correzioni, due nuovi revisori hanno riletto i documenti in sola lettura. Nessuno dei due aveva accesso a questa analisi né alle conclusioni dell'autore.

| Revisore | Ambito | Esito |
|---|---|---|
| V1 | Coerenza interna e implementabilità di RFC-001, 002, 003, 004, 007; ricalcolo degli esempi | 2 B, 9 M, 15 m |
| V2 | Significato dei rimandi: hazard → test, VAL → test, tracciabilità, rimandi tra RFC, `opennest-core`, piano di avvio | 5 errati, 9 superati, 25 mancanti, 18 minori |

Ogni rilievo è stato verificato sul testo prima di essere applicato.

| ID | Gr. | Rilievo | Risoluzione |
|---|---|---|---|
| C-51 | B | Dopo un cambio di boot il ripristino poteva non riarmare un `CRITICAL` `ACTIVE` (catena «1… 2… 3. Altrimenti»): incidente senza suono, contro INV-012. «Unico caso esentato» contraddiceva la condizione 7. | RFC-004 §10 riscritto: normalizzazione sempre, poi riarmo con gli step a ritardo 0; condizione 7 valida per ogni riarmo durante l'attesa. ALM-T42 precisato. |
| C-52 | B | Allarme continuo: `execute` restituiva un solo esito, quindi l'interruzione spontanea non tornava all'engine; se `execute` restava sospeso, l'`ALERT_STOP` della stessa corsia non partiva. Un audio fallito non si richiedeva più. | `AlertDelivery.updates` e ENG-015; `execute` ritorna all'avvio; riemissione dopo `localAlertRetryMs` per `FAILED`, `BLOCKED`, `UNKNOWN` (ALM-020). ALM-T51, ENG-T21. |
| C-53 | M | La grazia dopo la fine della causa locale si concedeva a ogni dispositivo non connesso e a ogni alternanza: rinvio senza limite. Il ripristino riapriva la finestra di R4 e il limite dei motivi transitori anche nello stesso boot. | Grazia solo per le perdite locali e limitata a `notConnectedSince + localLossEscalationMs`; nello stesso boot il ripristino conserva istanti e `primaryGap`. OBS-T51…T53. |
| C-54 | M | Dopo un riarmo in `EMERGENCY`, `critical-1` (`HIGH`) sostituiva `emergency-0` (`MAX`). | Intensità non decrescente per revisione (ALM-021); `activeChannels` con intensità. ALM-T52. |
| C-55 | M | Con monitoraggio disabilitato, batteria e allarme hardware aprivano incidenti che la disattivazione chiudeva subito; un dispositivo `RESEARCH_ONLY` poteva aprire un `HARDWARE_ALARM` non risolvibile per evidenza. | Nessun incidente di dispositivo con `MONITORING_DISABLED` o classe `RESEARCH_ONLY`; ordine delle transizioni nell'input. ALM-T53. |
| C-56 | M | Un positivo di qualunque qualità, anche un campione in cache, portava l'incidente in `RESOLUTION_PENDING` e fermava il suono, contro RFC-003 §4.2 (rilevato da V1 e V2). | `primaryCanReduceRisk` nella valutazione; `RESOLUTION_PENDING` solo con il positivo che può ridurre il rischio. OBS-T50, ALM-T55. |
| C-57 | M | Un critico in `RESOLUTION_PENDING` di una sessione chiusa (clip) sopprimeva `MONITORING_DEGRADED` in tutte le sessioni successive. | Soppressione solo con un critico `ACTIVE`. ALM-T54. |
| C-58 | M | «Nuovo record `LocalAlarm(true)`» riapriva l'allarme attestato a ogni heartbeat o rilettura. | Marcatura `localAlarmAttested`, tolta solo da una lettura non attiva. ALM-T40 precisato. |
| C-59 | M | Una scadenza `NORMAL` più vicina toglieva il wake lock a una finestra critica successiva. | Urgenza `CRITICAL_WINDOW` se un candidato critico è pendente. ENG-T04 precisato. |
| C-60 | M | Un `DeviceId` riusato dopo la rimozione faceva ripartire i contatori e collidere le chiavi d'idempotenza, scartando un nuovo allarme. | `DeviceId` mai riusato; `retiredDevices` e `DEVICE_RETIRED`. OBS-T56. |
| C-61 | M | Il testo di R6 parlava di seggiolino «occupato» anche per una clip. | Testi per classe in RFC-003, RFC-004 e RFC-005. |
| C-62 | m | Rilievi minori di V1: sostituzione contro risoluzione per evidenza; `LinkChanged` con lo stesso id e connessione nuova senza disconnessione; `primaryGap` sempre definito; `UNVERIFIED` in §9; tipi di audit; `receivedAt` in `ProcessRecovered`; evidenze per regola; ricevute del percorso d'avviso; `SESSION_CONFIRMATION` bloccato; validazione della policy; `inFlight`; `Tick` di recupero confrontato con `receivedAt`; ordine dell'host alla disattivazione; notifiche dopo il ripristino; retention; INV-008; test con aspettative imprecise. | Applicati. OBS-T25, T37, T41, T44, T48 precisati; OBS-T54, T55; ALM-T56…T59; ENG-T20, T22, T23. |
| C-63 | — | Rilievi di V2 sui rimandi: test di hazard e VAL che riguardavano altro (per esempio un test di ripristino citato per il Bluetooth spento), requisiti mancanti (OBS-014…018, ALM-016…019, DEV-012, DEV-013), AND-T22 senza milestone, piano di avvio e documenti di `opennest-core` con intervalli vecchi, invarianti senza test. | Applicati in registro degli hazard, matrice VAL, tracciabilità, RFC-001 (colonna dei test per invariante), RFC-005, RFC-006, `opennest-core` e piano di avvio. Non applicato: REG-03 continua a citare AND-T21, perché il test d'avviso in background prova la percepibilità richiesta. |

Nuove decisioni da confermare, nate dalla seconda verifica:

| ID | Decisione |
|---|---|
| D-16 | Con un profilo `connectSampleFresh = false` il ritorno presso il seggiolino non ferma il suono finché non arriva un dato fresco: l'adulto presso l'auto prende visione o attesta. Più rumore, nessun silenzio basato su un valore in cache. |
| D-17 | Un allarme sonoro o aptico interrotto si richiede di nuovo ogni `localAlertRetryMs` finché l'incidente è attivo senza presa visione. |
| D-18 | Nessun incidente per dispositivi con monitoraggio disabilitato o di classe `RESEARCH_ONLY`, compreso l'allarme hardware. |

Nuovi ID della seconda verifica: ALM-020, ALM-021, ENG-015; OBS-T50…T56, ALM-T51…T59, ENG-T20…T23; `RejectReason.DEVICE_RETIRED`.

## Esito

**Stato delle correzioni.** Tutti i rilievi bloccanti e maggiori delle due revisioni sono applicati nelle RFC 0.2 (RFC-007 0.1) e negli artefatti collegati. Le eccezioni motivate sono quelle indicate nelle tabelle.

**Controlli eseguiti alla fine**, con script in `scaffolding/scratch/` del workspace, non versionata:

- ID: 397 definiti nelle tabelle delle RFC e nei registri YAML, nessun duplicato, nessun ID citato senza definizione in tutti i repository;
- rimandi a sezioni `RFC-00N §x.y`: 485 controllati, tutti esistenti (3 falsi positivi del controllo automatico verificati a mano);
- link relativi nei Markdown: nessun link rotto;
- YAML di hazard e test: sintassi valida;
- `zensical build --strict` di `opennest-specs`, `opennest-core` e `nido-android`: nessun problema;
- termini vietati («omologata», «certificata», «sicura», «garantita»): presenti solo in negazioni o in elenchi di divieti.

**Giudizio.** Le specifiche sono una base coerente per iniziare l'implementazione del Core, nell'ordine del [piano di avvio](piano-di-avvio.md), dopo la conferma delle decisioni D-01…D-18 da parte del curatore. I valori temporali restano di simulazione. Nessuna affermazione sui dispositivi reali è provata prima del gate G0.

**Restano aperti**, e sono dichiarati nei documenti:

- requisiti e test «da definire» di H-16, H-17 e H-22 nel registro degli hazard;
- gravità degli hazard da confermare al G3;
- test di architettura per INV-011;
- verifica dello stato effettivo del permesso di allarme esatto, in M4 (RFC-005 §9.3);
- un controllo automatico degli ID in CI, non ancora aggiunto.
