# Piano di avvio dell'implementazione

Ordine proposto per passare dalle specifiche 0.2 al codice. Ogni fase ha un perimetro, i riferimenti normativi interni e i test che la chiudono. Non sono date: la sequenza conta più del calendario.

## Fase 0: decisioni (curatore)

- Confermare o modificare D-01…D-18 (D-01…D-09 nel README di questa analisi, D-10…D-18 e D-08 modificata in [`review-finale.md`](review-finale.md)).
- Unire i branch di revisione (`feat/rfc-revision-0.2` in `opennest-specs`, `docs/rfc-0.2-alignment` negli altri repo).
- Portare RFC-001…004 e RFC-007 ad `Accepted`; RFC-005 e RFC-006 restano in bozza fino a M2 e G0.

## Fase 1: build di `opennest-core`

- `settings.gradle.kts`, `gradle/libs.versions.toml`, convention plugin Kotlin/JVM; JUnit 5, Kotest con property testing.
- CI: `./gradlew check` sui moduli `core-*`, `adapters/simulator`, `test-fixtures`, `integration-tests`.
- Regola di modulo verificata in build: nessuna dipendenza Android nei moduli `core-*`.

## Fase 2: `core-api`

- Tipi di RFC-002 §3–7: `PhysicalSignal`, `DeviceProfile`, `CapabilityDescriptor`, `ObservationSemantics`, `TransportRequirements`, `SignalValue`, `DeviceObservation`, `AdapterEvent`, `PlatformEvent`, `DeviceAdapter`, `GattLink`.
- Tipi condivisi: `MonotonicInstant`, `Deadline`, `DeadlineUrgency` (RFC-003 §2); `SafetyAssessment`, `LocalAlarmView`, `ReasonCode`, `SessionEvent` (RFC-003 §8.1); `AlarmIntent`, `DeliveryOutcome`, `DeliveryReceipt` (RFC-004 §9); `RecoveryGap`, `TerminationCause` (RFC-007 §3).
- Solo tipi, validazioni di costruzione e le funzioni pure ammesse da RFC-002 §13: `monitoringClass`, `MaturityLevel.isOperational`, `MonotonicInstant.elapsedSince`.

## Fase 3: `core-safety`

- `reduceSafety` (RFC-003 §12): ingresso e ordinamento (§5), validità per `UpdateMode` (§4.1), evidenze (§6), sessione (§7), procedura R0…R14 (§8.2), `nextEvaluationAt` (§11).
- Chiusura: OBS-T01…T68 (OBS-T16 con evidenza iniettata); property test per INV-001, INV-002, INV-004, INV-008, INV-010.
- Prima i test negativi: disconnessione che non diventa `NO_LOAD`, `EMPTY_OBSERVED` mai ripristinato.

## Fase 4: `core-alarm`

- `reduceAlarm` (RFC-004 §13): classificazione (§4), incidenti e ciclo di vita (§5–6), azioni utente (§7), escalation con `armedAt` e `levelReachedAt` (§8), tabella normativa di emissione degli intenti (§9), outbox (§10), validazione della policy (§14).
- Chiusura: ALM-T01…T63 (ALM-T01 con evidenza iniettata; ALM-T12 fuori dalla 0.x, non eseguito); property test per INV-003, INV-006, INV-009, INV-012.

## Fase 5: `core-engine`, `test-fixtures`, simulatore, integrazione

- Porte e `OpenNestEngine` (RFC-007 §3–4), ripristino (§5), comportamento al fallimento del commit (ENG-006).
- `test-fixtures`: clock, scheduler, `StateStore` e `AlertDelivery` finti; `GattLink` finto.
- `adapters/simulator`: profili `SIMULATED` di cuscino e clip con `UpdateMode` e `StateOnConnect` programmabili.
- Chiusura: ENG-T01…T23, CAP-01…22 (CAP-08 spostato su AND-T05), scenari end-to-end degli esempi A–D di RFC-003 §15 e A–C di RFC-004 §17; test model-based su sequenze casuali con riavvii. È il **gate G1** del Core (RFC-006 §7).

## Fase 6: `nido-android`

Milestone di RFC-005 §15, nell'ordine:

1. **M1:** guscio del runtime con trasporto finto: prontezza, servizio, `RoomStateStore`, engine ospitato.
2. **M2:** prova di concetto delle due strategie di attivazione automatica (§4.5), con misure di latenza e consumi; decisione documentata con un ADR.
3. **M3–M6:** sessione BLE, consegna degli allarmi (incluso l'hardening audio di Android 17), prove di ripristino, validazione per dispositivo.

## In parallelo: ricerca sul primo dispositivo

In `opennest-research`, per UnipolTech Qshino (scelto dal curatore il 2026-12-22; poi Chicco Easy-Tech), da fare **prima** di investire in un adattatore reale:

1. **Coesistenza con l'app originale** (H-13, RFC-005 §4.4): se il dispositivo accetta una sola centrale, l'uso accanto al sistema conforme è escluso e va dichiarato.
2. `UpdateMode`, `StateOnConnect` e `OrderingGuarantee` (DEV-008) e `connectSampleFresh` (DEV-012): senza uno stato leggibile dopo la connessione il profilo non è idoneo alla sessione; senza un campione fresco alla connessione la prima lettura non riduce il rischio.
3. Latenza di rilevamento della disconnessione sui telefoni della matrice (H-21).

L'esito porta al gate G0 e, se positivo, alla scheda L1.

## Primi elementi di lavoro

| # | Repo | Elemento | Riferimenti |
|---|---|---|---|
| 1 | `opennest-core` | Build Gradle e CI | Fase 1 |
| 2 | `opennest-core` | `core-api`: tipi di dispositivo ed eventi | RFC-002 §3–7 |
| 3 | `opennest-core` | `core-api`: `MonotonicInstant`, `SafetyAssessment`, tipi di consegna | RFC-003 §2, §8.1; RFC-004 §9 |
| 4 | `opennest-core` | `core-safety`: ingresso, ordinamento, validità | RFC-003 §2–5; OBS-T06, OBS-T09…T12, OBS-T18, OBS-T20, OBS-T36, OBS-T37, OBS-T39…T41, OBS-T46, OBS-T54 |
| 5 | `opennest-core` | `core-safety`: sessione e procedura R0…R14 | RFC-003 §7–8; gli altri OBS-T |
| 6 | `opennest-research` | Prova di coesistenza sul primo dispositivo | H-13; RFC-005 §4.4 |
