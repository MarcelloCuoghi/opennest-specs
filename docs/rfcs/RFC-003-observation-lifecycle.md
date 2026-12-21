# OpenNest RFC-003: Observation Lifecycle & Safety Evaluation

**Status:** Draft 0.1  
**Project:** Nido / OpenNest  
**Date:** 2026-12-19  
**Depends on:** RFC-001 Safety Model, RFC-002 Device Capability Model  
**Scope:** Validazione, ordinamento, freschezza, ripristino, inferenza e transizioni di sicurezza.

> **Safety notice:** Questa RFC descrive un modello ingegneristico da simulare e validare. Non definisce soglie certificate né rende Nido un sistema antiabbandono conforme o affidabile per uso reale. Non sostituire l'app del produttore prima di una validazione indipendente dell'insieme hardware-software e della conformità al D.M. 122/2019.

## 1. Obiettivo e confini

Trasformare eventi eterogenei degli adattatori in uno **snapshot di sicurezza deterministico, spiegabile e verificabile**. La pipeline è:

```text
AdapterEvent -> Ingress validation -> Ordered event journal
             -> Observation store -> Evidence evaluator
             -> Safety assessment -> Alarm policy (RFC successiva)
             -> Delivery subsystem (RFC successiva)
```

RFC-003 decide **quale rischio è giustificato dalle evidenze** e produce *richieste* di allarme; non decide suoni, canali Android, SMS o invio ai contatti. L'assenza di un evento non equivale all'assenza del bambino.

### Requisiti

- **OBS-001:** nessuna osservazione è valida per sempre; freschezza per segnale e dispositivo.
- **OBS-002:** i timestamp monotoni sono validi solo nella stessa sessione di boot.
- **OBS-003:** eventi duplicati, fuori ordine o invalidi non possono migliorare lo stato di sicurezza.
- **OBS-004:** perdita di connessione non genera un evento di assenza.
- **OBS-005:** le evidenze storiche rimangono disponibili per l'analisi del rischio, ma non sono considerate correnti.
- **OBS-006:** dopo crash/riavvio, nessun precedente `SAFE` è ripristinato automaticamente come corrente.
- **OBS-007:** le decisioni devono includere motivazioni e identificativi delle evidenze.
- **OBS-008:** assessment e allarme sono separati: un allarme consegnato non implica rischio risolto.
- **OBS-009:** isolamento per dispositivo e per sessione; nessuna deduzione implicita tra seggiolini.
- **OBS-010:** se la pipeline perde la capacità di valutare, deve produrre `MONITORING_LOST` quando riesce ancora a eseguire, non uno stato rassicurante.

## 2. Concetti di tempo

Definiamo quattro tempi distinti:

1. **Device time:** tempo eventualmente riportato dall'hardware; non affidabile finché non sincronizzato.
2. **Receive time:** `elapsedRealtime` acquisito dal runtime OpenNest all'ingresso dell'evento.
3. **Evaluation time:** `elapsedRealtime` usato per valutare l'età dell'osservazione.
4. **Wall-clock time:** ora civile per log leggibili; mai fonte primaria per timeout.

La coppia `(bootSessionId, elapsedRealtimeMs)` identifica un istante monotono nel boot corrente. Il runtime deve generare `bootSessionId` a ogni avvio del sistema, oppure utilizzare un identificatore di boot stabile nel processo ottenuto con un meccanismo affidabile. Un semplice UUID creato a ogni riavvio dell'app non deve essere scambiato per identificatore del boot del telefono.

**Regola:** se l'identità del boot non è verificabile, le osservazioni persistite diventano `HISTORICAL_UNVERIFIED` e non possono tornare fresche senza una nuova lettura.

## 3. Lifecycle dell'osservazione

```text
RECEIVED -> VALIDATED -> CURRENT -> STALE -> HISTORICAL
                 |            |
                 +-> REJECTED +-> SUPERSEDED
```

| Stato | Significato | Utilizzabile per dichiarare SAFE? |
|---|---|---|
| `RECEIVED` | Evento acquisito, non validato | No |
| `VALIDATED` | Schema, provenienza e ordinamento verificati | Non ancora |
| `CURRENT` | Valido e dentro TTL, monitoraggio coerente | Solo con policy esplicita |
| `STALE` | TTL superato | No |
| `SUPERSEDED` | Sostituito da osservazione più recente | No |
| `HISTORICAL` | Storico conservato | No |
| `REJECTED` | Invalido, duplicato, non autorizzato o fuori ordine | No |

Una nuova osservazione `UNKNOWN` non equivale a un dato `NO_LOAD`: può peggiorare la certezza ma non deve cancellare la storia di un `LOAD_DETECTED` precedente. L'archivio mantiene **ultimo dato valido** e **ultima evidenza positiva di rischio** separatamente.

## 4. Policy di freschezza

La freschezza non deve essere dedotta da una costante globale. Ogni profilo dispositivo/firmware definisce:

- `maxObservationAge`: età massima di un'osservazione utilizzabile come corrente.
- `expectedUpdateInterval`: frequenza attesa, se nota.
- `linkLossGrace`: tolleranza a interruzioni radio *solo per la classificazione del link*.
- `requiresContinuousLink`: se è indispensabile la connessione attiva.
- `requiresFreshReadAfterReconnect`: default **true**.

**Valori iniziali per test sintetici, NON per deployment:**

| Parametro | Valore di laboratorio | Nota |
|---|---:|---|
| `maxObservationAge` (sensore simulato) | 15 s | Per testare STALE; non generalizzare a BLE reali |
| `expectedUpdateInterval` | 5 s | Solo simulator che emette heartbeat |
| `linkLossGrace` | 3 s | Non ritarda allarme con rischio già confermato |
| `requiresFreshReadAfterReconnect` | true | Default conservativo |
| `maxClockSkew` | n.a. | Il device time non viene usato per ordinare |

Per sensori **event-driven** che trasmettono solo quando cambia la presenza, un TTL di 15 s sarebbe sbagliato. Senza heartbeat o lettura di stato, la connessione attiva da sola non rinnova la presenza: l'adattatore deve dichiarare la semantica di persistenza del dato e la capacità di verificare la salute del sensore. Fino a validazione, l'assessment resta degradato.

Formula, per la stessa sessione di boot:

`ageMs = max(0, evaluationElapsedMs - receivedElapsedMs)`

`CURRENT` richiede `ageMs <= maxObservationAgeMs` **e** qualità accettabile **e** sessione coerente **e** nessun fault che invalidi il segnale. Un timestamp futuro oltre la tolleranza di scheduling viene scartato, non corretto silenziosamente.

## 5. Ingress e ordinamento

Il Core assegna un `ingressSequence` monotonicamente crescente per dispositivo e registra un evento alla volta attraverso un reducer serializzato. L'adattatore può aggiungere una `deviceSequence` ma non controlla il timestamp di ricezione.

Procedura:

1. Verificare device ID e adapter ID registrati, compatibilità firmware e capability accessibile.
2. Verificare schema, tipo di segnale, range e qualità.
3. Acquisire receive time dal clock del Core.
4. Rilevare duplicati con `observationId` e sequenza device se affidabile.
5. Se sequenza affidabile retrocede, scartare come obsoleta; se non esiste, preservare ordine d'ingresso e non fingere ordine causale del device.
6. Scrivere nel journal (o nella coda persistente definita dall'implementazione).
7. Applicare il reducer e ricalcolare assessment.

Se la sequenza del dispositivo può riavviarsi, serve un `deviceEpoch` derivato da una riconnessione/handshake verificabile; non assumere che una nuova connessione implichi sempre un reset di sequenza.

**Limite:** un evento ritardato con ID nuovo e senza sequenza non è distinguibile sempre da uno nuovo. Per tali protocolli l'adattatore deve dichiarare `ORDERING_UNVERIFIED`, e il Core non può usare quell'evento da solo per ridurre un rischio critico.

## 6. Modello di evidenza

Le osservazioni sono dati grezzi. Le evidenze sono interpretazioni tipizzate, con provenienza e limiti.

```kotlin
enum class EvidenceKind {
    SEAT_LOAD_PRESENT, SEAT_LOAD_ABSENT,
    RESTRAINT_CLOSED, RESTRAINT_OPEN,
    CAREGIVER_SEPARATION, VEHICLE_STOPPED,
    TEMPERATURE_HAZARD, LINK_LOST,
    MONITORING_UNAVAILABLE, DEVICE_FAULT
}

enum class EvidenceValidity { CURRENT, STALE, HISTORICAL, UNVERIFIED }

data class Evidence(
    val id: String,
    val deviceId: DeviceId,
    val kind: EvidenceKind,
    val validity: EvidenceValidity,
    val sourceObservationIds: Set<String>,
    val limitations: Set<String> = emptySet()
)
```

**Nota:** `CAREGIVER_SEPARATION` richiede un segnale specifico validato. Una disconnessione BLE non prova automaticamente la separazione fisica dal veicolo. `VEHICLE_STOPPED` non è deducibile dal solo GPS del telefono senza policy di affidabilità.

## 7. Stato per dispositivo e per sessione

Il reducer mantiene:

```kotlin
data class DeviceSafetyMemory(
    val deviceId: DeviceId,
    val latestBySignal: Map<PhysicalSignal, DeviceObservation>,
    val lastPositiveSeatLoad: DeviceObservation?,
    val lastClosedRestraint: DeviceObservation?,
    val linkState: LinkState,
    val monitoringAvailability: RuntimeAvailability,
    val activeSessionId: String?,
    val assessmentRevision: Long
)
```

`lastPositiveSeatLoad` e `lastClosedRestraint` non vengono azzerati per disconnessione o timeout: passano a evidenza storica. Si azzerano o archiviano soltanto con un evento esplicito e valido secondo la policy della sessione. Il termine della sessione non prova la rimozione del bambino.

Una sessione di viaggio è un contenitore di monitoraggio, non una prova di movimento: `INACTIVE`, `ACTIVE`, `ENDING`, `UNKNOWN` restano indipendenti dalla presenza. Se manca una fonte affidabile di inizio/fine viaggio, la sessione può essere `UNKNOWN` e la sicurezza non deve dipendere esclusivamente da essa.

## 8. Safety Assessment

Proponiamo un assessment strutturato invece di un solo enum:

```kotlin
enum class SafetyStatus {
    NOT_MONITORING, SAFE, MONITORING,
    ATTENTION_REQUIRED, DANGER, MONITORING_LOST
}

enum class ReasonCode {
    OCCUPANCY_OBSERVED, EMPTY_SEAT_OBSERVED,
    RESTRAINT_CLOSED_ONLY, SEPARATION_CONFIRMED,
    LINK_LOST_WITH_POSITIVE_HISTORY, LINK_LOST_UNKNOWN,
    OBSERVATION_STALE, PERMISSION_MISSING,
    DEVICE_FAULT, RESTART_RECOVERY, SENSOR_UNVERIFIED
}

data class SafetyAssessment(
    val deviceId: DeviceId,
    val revision: Long,
    val status: SafetyStatus,
    val reasons: Set<ReasonCode>,
    val evidenceIds: Set<String>,
    val evaluatedElapsedRealtimeMs: Long,
    val bootSessionId: String,
    val requiresHumanAttention: Boolean
)
```

Il modello di RFC-001 resta valido, ma `SAFE` viene interpretato strettamente come **assenza rilevata e verificata per quel sensore**, non garanzia che il bambino sia fuori dal veicolo. Per la UI è preferibile mostrare “Seggiolino rilevato vuoto” anziché “Bambino al sicuro”.

### Precedenza di valutazione proposta

1. **DANGER** se esiste una combinazione *validata* di presenza/clip attiva e separazione conducente o altro rischio critico confermato; nessun debounce radio può ritardarla.
2. **ATTENTION_REQUIRED** se esiste ultima evidenza positiva e perdita/degrado del monitoraggio, oppure rischio plausibile non confermato.
3. **MONITORING_LOST** se non è possibile osservare il dispositivo e non c'è evidenza sufficiente per una classificazione di rischio più specifica.
4. **MONITORING** se una sessione è monitorata, l'evidenza positiva è corrente e i requisiti di osservabilità sono soddisfatti.
5. **SAFE** solo se evidenza negativa corrente, attendibile e adeguata al profilo supporta un seggiolino rilevato vuoto; non basta clip aperta.
6. **NOT_MONITORING** solo per una configurazione esplicitamente non attiva, senza rischio irrisolto; mai come fallback da crash o permessi revocati.

L'ordine sopra è una **policy iniziale**, da sottoporre a hazard analysis. La presenza di un rischio attivo prevale su una condizione di monitoraggio degradato.

## 9. Tabella delle transizioni principali

| Evento / condizione | Evidenza precedente | Assessment proposto | Regola |
|---|---|---|---|
| Carico rilevato, dato valido, link operativo | Nessuna | `MONITORING` | Presenza osservata |
| Nessun carico, dato valido e fresco | Nessuna evidenza contraria più forte | `SAFE` limitato | Solo profilo a pressione validato |
| Clip chiusa | Nessuna | `ATTENTION_REQUIRED` o `MONITORING` limitato | Non prova occupazione; UI esplicita |
| Clip aperta | Clip chiusa | Non automaticamente `SAFE` | Mancanza di prova di assenza |
| Separazione confermata + presenza corrente | Presenza positiva | `DANGER` | Immediato |
| BLE perso + presenza positiva storica | Presenza positiva | `ATTENTION_REQUIRED` | Escalation da definire, mai `SAFE` |
| BLE perso + stato sconosciuto | Nessuna | `MONITORING_LOST` | Avviso perdita protezione |
| Bluetooth spento / permesso revocato | Sessione attiva | `ATTENTION_REQUIRED` o `MONITORING_LOST` | Dipende da storia positiva |
| BLE riconnesso | Presenza storica | Stato degradato finché non c'è nuova lettura | Non risolve allarmi |
| Evento vecchio `NO_LOAD` | Presenza recente | Invariato | Scarto |
| Reboot | Stato persistito | `MONITORING_LOST` / `ATTENTION_REQUIRED` | Recupero prudenziale |
| Batteria esaurita / fault sensore | Sessione attiva | Degrado e avviso | Dati non più affidabili |

## 10. Riconnessione, crash e riavvio

### Riconnessione

- Link `CONNECTED` non equivale a `CURRENT` per i sensori.
- Eseguire handshake, identificazione firmware e nuova lettura/validazione dello stato, se disponibile.
- Se il device invia soltanto eventi di cambiamento, richiedere una procedura di sincronizzazione documentata; in assenza di essa mantenere `UNKNOWN`/degradato.
- Non chiudere automaticamente un allarme critico sulla sola riconnessione.

### Riavvio dell'app

- Ripristinare configurazione, device ID, sessioni e journal, ma non lo stato `SAFE` come corrente.
- Creare nuovo `processSessionId`; identificare il boot del sistema separatamente.
- Riconciliare timer e richieste di allarme persistite senza generare duplicati (idempotency key).
- Se il processo non era in esecuzione, registrare un intervallo di monitoraggio non verificato.

### Riavvio del telefono

- Invalidare la freschezza dei timestamp monotoni del boot precedente.
- Tentare il ripristino quando il sistema Android lo consente, senza promettere riattivazione immediata.
- Finché non arrivano nuove osservazioni valide, non dichiarare monitoraggio operativo.

### Chiusura forzata / limitazioni Android

Un processo terminato, un'app forzatamente arrestata, restrizioni OEM o notifiche revocate possono impedire qualunque avviso. Il modello descrive il comportamento **quando il Core viene eseguito**, non garantisce esecuzione continua. La UI deve mostrare la diagnosi di protezione compromessa appena possibile.

## 11. Timer e scheduling

I timer non sono eventi hardware: il runtime genera `EvaluationTick` o scadenze esplicite, serializzate nello stesso reducer. Un tick ricalcola TTL e timeout, ma **non crea nuove osservazioni**.

```kotlin
sealed interface CoreInput {
    data class Device(val event: AdapterEvent) : CoreInput
    data class EvaluationTick(val nowElapsedMs: Long) : CoreInput
    data class RuntimeChanged(val monitoringAvailable: Boolean) : CoreInput
    data object ProcessRecovered : CoreInput
}
```

Per test deterministici, iniettare `Clock` e `Scheduler` fittizi. In produzione i tick sono best-effort: non fare affidamento su WorkManager o JobScheduler per allarmi con scadenze strette. Il monitoraggio BLE in background deve seguire i meccanismi Android applicabili, con test per versioni e produttori.

## 12. Reducer di riferimento (pseudocodice)

```kotlin
fun reduce(
    previous: DeviceSafetyMemory,
    input: CoreInput,
    now: MonotonicInstant,
    policy: ObservationPolicy
): Reduction {
    val validated = validateAndOrder(previous, input, now)
    val updated = applyAcceptedInput(previous, validated)
    val evidence = evaluateEvidence(updated, now, policy)
    val assessment = assessSafety(updated, evidence, now)
    return Reduction(
        memory = updated.copy(assessmentRevision = previous.assessmentRevision + 1),
        assessment = assessment,
        audit = validated.auditRecord
    )
}
```

La funzione deve essere pura rispetto agli input già normalizzati: nessuna lettura diretta di Bluetooth, ora civile, rete o UI. Gli effetti collaterali sono eseguiti dopo il commit dello stato e dell'audit, con chiavi idempotenti.

## 13. Audit e privacy

Per ogni transizione registrare almeno:

- `deviceId` pseudonimo, `assessmentRevision`, `statusBefore`, `statusAfter`.
- `reasonCodes`, riferimenti agli `observationId`, qualità e stato di freschezza.
- Versione policy, adattatore, modello/firmware, boot/process session ID.
- Risultato dell'azione di allarme separato dal rischio rilevato.

Evitare nomi di bambini, posizione GPS e payload BLE grezzi nei log di default. Conservazione locale limitata e configurabile, esportazione diagnostica volontaria con redazione dei dati. La cronologia degli allarmi non deve essere cancellata dalla semplice conferma dell'utente.

## 14. Test di accettazione

| ID | Scenario | Aspettativa |
|---|---|---|
| OBS-T01 | `LOAD_DETECTED` fresco | `MONITORING` se runtime operativo |
| OBS-T02 | `NO_LOAD` fresco e sensore validato | `SAFE` limitato alla seduta |
| OBS-T03 | Clip chiusa senza sensore peso | Nessuna presenza fisica inventata |
| OBS-T04 | BLE perso dopo `LOAD_DETECTED` | `ATTENTION_REQUIRED`, mai `SAFE` |
| OBS-T05 | BLE perso senza osservazioni | `MONITORING_LOST` |
| OBS-T06 | TTL scaduto | Dato `STALE`, non corrente |
| OBS-T07 | Nuova lettura dopo riconnessione | Rivalutazione con dati nuovi |
| OBS-T08 | Riconnessione senza nuova lettura | Nessun recupero automatico di `SAFE` |
| OBS-T09 | Evento duplicato | Nessuna seconda transizione |
| OBS-T10 | `NO_LOAD` vecchio dopo `LOAD_DETECTED` | Stato non migliorato |
| OBS-T11 | Timestamp del futuro | Evento rifiutato |
| OBS-T12 | Reboot telefono | Dati precedenti storici |
| OBS-T13 | Crash app con allarme attivo | Allarme non risolto implicitamente |
| OBS-T14 | Permesso Bluetooth revocato | Monitoraggio degradato e motivo esplicito |
| OBS-T15 | Due seggiolini | Nessuna contaminazione incrociata |
| OBS-T16 | Separazione confermata + presenza valida | `DANGER` immediato |
| OBS-T17 | `EvaluationTick` senza eventi | Nessuna presenza/assenza inventata |
| OBS-T18 | `NaN` temperatura / batteria 150% | Scarto input |
| OBS-T19 | Firmware sconosciuto | Capability non validata, stato degradato |
| OBS-T20 | Osservazione senza deviceSequence | Non assumere ordine causale hardware |

Aggiungere property-based tests per gli invarianti di RFC-001 e model-based testing su sequenze casuali di connessione, presenza, fault e reboot.

## 15. Esempi di sequenze

### Caso A: pad di pressione

```text
00:00  Link CONNECTED
00:01  SeatLoad LOAD_DETECTED         -> MONITORING
00:10  Link DISCONNECTED             -> ATTENTION_REQUIRED
00:12  EvaluationTick                -> ATTENTION_REQUIRED (nessun NO_LOAD)
00:20  Link CONNECTED                -> stato ancora degradato
00:21  SeatLoad NO_LOAD (validato)   -> rivalutazione, eventuale SAFE limitato
```

### Caso B: clip

```text
00:00  Link CONNECTED
00:01  Restraint CLOSED              -> monitoraggio clip, presenza fisica UNKNOWN
00:20  Link DISCONNECTED             -> attenzione per perdita monitoraggio
00:40  Link CONNECTED                -> nessuna risoluzione automatica
00:41  Restraint OPEN                -> clip aperta, non prova di assenza
```

### Caso C: riavvio

```text
Boot A: LOAD_DETECTED, poi perdita processo
Boot B: ripristino database -> evidenza HISTORICAL_UNVERIFIED
Boot B: nessun evento nuovo -> MONITORING_LOST / ATTENTION_REQUIRED
Boot B: nuova osservazione valida -> rivalutazione
```

## 16. Decisioni e punti aperti

### Proposta da adottare

1. **Evidence-first:** assessment derivato da evidenze tipizzate, non da booleani generici.
2. **TTL per profilo:** nessun timeout universale di sicurezza; i numeri del simulator servono solo ai test.
3. **Fail-degraded:** incertezza e perdita di osservabilità sono visibili, mai tradotte in sicurezza.
4. **Pure reducer:** Core testabile con clock virtuale, eventi riproducibili e audit.
5. **No auto-resolve:** riconnessione e acknowledgement non cancellano rischi critici.

### Da definire nelle RFC successive

- **RFC-004 Alarm Policy & Escalation:** livelli, trigger, acknowledgement, risoluzione, contatti e idempotenza.
- **RFC-005 Android Monitoring Runtime:** BLE background, Companion Device Manager, foreground services, permessi, OEM restrictions e verifiche di consegna.
- **RFC-006 Validation & Compliance:** hazard analysis, test hardware, conformità D.M. 122/2019 e matrice modello/firmware/Android.

## Riferimenti

- RFC-001: OpenNest Safety Model (documento di progetto).
- RFC-002: OpenNest Device Capability Model (documento di progetto).
- [Android BLE in background](https://developer.android.com/develop/connectivity/bluetooth/ble/background?hl=it)
- [Android Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
- [Android notification permission](https://developer.android.com/develop/ui/compose/notifications/notification-permission?hl=it)
- [D.M. 2 ottobre 2019 n. 122](https://www.normattiva.it/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=2019-10-23&atto.codiceRedazionale=19G00130&tipoDettaglio=singolavigenza&classica=true&dataVigenza=01/07/2025&generaTabId=true&bloccoAggiornamentoBreadCrumb=true&title=lbl.dettaglioAtto)
