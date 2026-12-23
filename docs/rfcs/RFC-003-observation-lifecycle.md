# OpenNest RFC-003: Observation Lifecycle & Safety Evaluation

**Stato:** Accepted 0.2 (2026-12-22)
**Progetto:** Nido / OpenNest
**Data:** 2026-12-21
**Dipende da:** RFC-001, RFC-002
**Ambito:** tempo, ingresso e ordinamento, collegamento, freschezza, sessione di monitoraggio, valutazione deterministica, ripristino.

> Modello ingegneristico da simulare e validare. Non definisce soglie validate e non rende Nido un sistema antiabbandono conforme o affidabile per l'uso reale.

## 1. Obiettivo e confini

Trasformare eventi eterogenei in una **valutazione deterministica, spiegabile e verificabile** per ogni dispositivo:

```text
AdapterEvent / PlatformEvent / Configure / Attestation / ProcessRecovered / Tick
   -> Ingresso (validazione, deduplica, ordinamento, istante di ricezione)
   -> Memoria per dispositivo (record, collegamento, sessione)
   -> Evidenze (validità calcolata all'istante di valutazione)
   -> SafetyAssessment + SessionEvent
   -> Reducer di allarme (RFC-004)
```

Questa RFC decide **quale rischio è giustificato dalle evidenze**. Non decide suoni, canali o contatti (RFC-004, RFC-005) né l'esecuzione degli effetti (RFC-007).

### Requisiti

| ID | Requisito |
|---|---|
| OBS-001 | Nessuna osservazione è valida per sempre: la validità si calcola per segnale e dispositivo secondo la semantica del profilo (§4). |
| OBS-002 | Gli istanti monotoni sono confrontabili solo nella stessa sessione di boot. |
| OBS-003 | Eventi duplicati, fuori ordine, invalidi o di qualità non `DIRECT` non possono ridurre il rischio. |
| OBS-004 | La perdita del collegamento non genera osservazioni di assenza. |
| OBS-005 | Le evidenze storiche restano disponibili per la valutazione del rischio, ma non sono correnti. |
| OBS-006 | Dopo un crash o un riavvio nessuno stato rassicurante (`EMPTY_OBSERVED`) è ripristinato come corrente. |
| OBS-007 | Ogni valutazione include un motivo principale, i motivi secondari e gli identificativi delle evidenze. |
| OBS-008 | Valutazione e allarme sono separati: un allarme consegnato non implica rischio risolto. |
| OBS-009 | Isolamento per dispositivo e per sessione: nessuna deduzione implicita tra seggiolini. |
| OBS-010 | Se la valutazione è impossibile ma il codice è in esecuzione, il risultato è uno stato di attenzione o di monitoraggio perso, mai uno stato rassicurante. |
| OBS-011 | La sessione di monitoraggio inizia automaticamente con la prima evidenza positiva; nessuna azione dell'utente è richiesta a ogni viaggio. |
| OBS-012 | La sessione termina solo nei casi di §7.2; mai per perdita del collegamento, timeout, riavvio, riconnessione o presa visione. |
| OBS-013 | La funzione di valutazione è pura e totale: per ogni stato e input produce un risultato, senza alternative non deterministiche. |
| OBS-014 | Gli eventi di collegamento si ordinano per `connectionId`; gli istanti di perdita e di connessione cambiano solo nelle transizioni reali, mai per eventi ripetuti (§5.2). |
| OBS-015 | Durante una sessione il tempo complessivo senza un dato primario corrente è limitato: oltre il limite i motivi transitori cessano, anche con un collegamento intermittente (§7.1, `PrimaryGap`). |
| OBS-016 | Una causa locale (radio spenta, permesso mancante) spiega una perdita solo finché la condizione di piattaforma è presente e solo per `localLossEscalationMs`; poi vale SAF-007 (§8.2, R4). |
| OBS-017 | La fine di una sessione per evidenza richiede che l'evidenza resti corrente e diretta per `sessionEndConfirmMs` (§7.2). |
| OBS-018 | Se lo stato persistito è illeggibile, ogni dispositivo abilitato riparte con una sessione presunta: la perdita di stato non produce mai uno stato rassicurante (§10.4). |
| OBS-019 | Una perdita del collegamento è **in viaggio** solo se, quando avviene, il telefono è in un veicolo in movimento secondo un dato recente, e il collegamento era connesso per tutto il viaggio, durato almeno `coTravelMinMs`: telefono e seggiolino viaggiavano insieme. Allora dà `LINK_LOST_IN_TRANSIT`. Alla prima interruzione (a piedi, contesto sconosciuto o non aggiornato, sosta oltre `vehicleStopToleranceMs`, ripristino) vale SAF-007, senza altra grazia e per sempre per quella perdita (§5.5, R5b). |

## 2. Tempo

Quattro tempi distinti:

1. **Device time:** riportato dall'hardware; informativo, mai usato per ordinare o per la freschezza.
2. **Receive time:** istante monotono assegnato dal Core all'ingresso.
3. **Evaluation time:** istante monotono passato al reducer (`now`).
4. **Wall-clock:** ora civile, solo per visualizzazione e audit (`wallClockMs`).

```kotlin
@JvmInline value class BootSessionId(val value: String)
data class MonotonicInstant(val boot: BootSessionId, val elapsedMs: Long)

/** Millisecondi trascorsi, oppure null se i due istanti appartengono a boot diversi. */
fun MonotonicInstant.elapsedSince(earlier: MonotonicInstant): Long? =
    if (boot == earlier.boot) elapsedMs - earlier.elapsedMs else null

enum class DeadlineUrgency { CRITICAL_WINDOW, NORMAL }
data class Deadline(val at: MonotonicInstant, val urgency: DeadlineUrgency)
```

- La sessione di boot la fornisce la piattaforma attraverso la porta `MonotonicClock` (RFC-007 §3). Su Android si ricava da un identificativo di boot di sistema (RFC-005 §10). Un UUID creato a ogni avvio dell'app **non** identifica il boot del telefono.
- Se l'identità del boot non è verificabile, la porta restituisce un identificativo nuovo a ogni avvio del processo: le osservazioni persistite risultano allora sempre storiche. È l'esito conservativo.
- Due istanti con `boot` diverso non sono confrontabili: l'età di un record di un altro boot non è definita e il record è `HISTORICAL`. Gli istanti di collegamento e di sessione di un boot precedente sono normalizzati da `ProcessRecovered` (§10). Se un confronto tra boot diversi capita comunque, l'intervallo si considera scaduto.
- Tutti i confini temporali sono inclusivi a destra: una condizione «dopo *d*» vale da `t + d` compreso (`elapsed ≥ d`).
- **Violazione del clock.** Il reducer rifiuta con `CLOCK_VIOLATION` un input con `receivedAt` successivo a `now`, oppure con `now` precedente a `lastInputAt` nello stesso boot. È l'unico punto di controllo: l'engine non lo ripete (RFC-007 §4). L'età non si corregge con `max(0, …)`. `lastInputAt` è il `now` dell'ultimo input non rifiutato per `CLOCK_VIOLATION`.

## 3. Record e rifiuti

Un evento in ingresso diventa un **record accettato** oppure viene **rifiutato** con un motivo:

```kotlin
enum class RejectReason {
    SCHEMA, OUT_OF_RANGE, UNKNOWN_DEVICE, SIGNAL_NOT_IN_PROFILE,
    DUPLICATE, OBSOLETE_SEQUENCE, SEQUENCE_CONFLICT, CLOCK_VIOLATION,
    POLICY_MISSING, RISK_REVIEW_REQUIRED, DEVICE_RETIRED
}

@JvmInline value class RecordId(val value: String)    // "<deviceId>:r<ingressSequence>"

data class IngressRecord(
    val recordId: RecordId,
    val ingressSequence: Long,
    val receivedAt: MonotonicInstant,
    val connectionSerial: Long?,      // connessione del Core su cui è arrivato; null se non connesso
    val connectSample: Boolean,       // primo record del segnale su quella connessione
    val profileId: ProfileId,
    val observation: DeviceObservation
)
```

Un record accettato è `SUPERSEDED` quando arriva un record accettato più recente per lo stesso segnale e dispositivo. La **validità** (`CURRENT`, `STALE`, `HISTORICAL`) non si memorizza: si calcola a ogni valutazione (§4). Questo sostituisce il ciclo `RECEIVED → VALIDATED → CURRENT → STALE → HISTORICAL` della bozza 0.1, che non definiva le cause delle transizioni e duplicava informazioni derivabili.

Un input rifiutato non cambia lo stato, salvo `lastInputAt` e l'audit, e non consuma sequenze. Salvo `CLOCK_VIOLATION`, la chiamata rivaluta comunque tutti i dispositivi come un `Tick` (§12).

## 4. Freschezza

### 4.1 Calcolo della validità

Per il record `r` più recente del segnale `s`, all'istante `now`, si applica la prima regola che corrisponde:

1. `r.receivedAt.boot ≠ now.boot` → `HISTORICAL`.
2. Il collegamento non è `CONNECTED`, oppure `r.connectionSerial` è diverso dalla connessione corrente, oppure `r.profileId` è diverso dal profilo configurato → `HISTORICAL`.
3. Per `s` è presente un fault di tipo `FAULT` o `UNAVAILABLE` con sequenza d'ingresso maggiore di quella di `r` (§5.4) → `STALE`.
4. L'`updateMode` di `s` è `HEARTBEAT` o `READ_ON_DEMAND` e `now − r.receivedAt ≥ maxObservationAgeMs[s]` → `STALE`.
5. Altrimenti → `CURRENT`.

Per `ON_CHANGE` la regola 4 non si applica: il dato resta corrente finché la connessione su cui è arrivato è ininterrotta (regola 2), perché il profilo dichiara, con prove, che ogni cambiamento viene notificato. Il supervision timeout BLE fa sì che una periferica silenziosa ma spenta produca prima o poi una disconnessione. Il runtime verifica inoltre la vitalità del collegamento durante le sessioni (RFC-005, AND-017), perché la notifica di disconnessione può mancare (H-25). Insieme a DEV-008, questa è la risposta alla questione aperta della 0.1 sulla freschezza dei sensori event-driven.

### 4.2 Capacità di ridurre il rischio

Un record **può ridurre il rischio** (chiudere una sessione, produrre `EMPTY_OBSERVED`, risolvere un allarme hardware, portare un incidente in `RESOLUTION_PENDING`) solo se valgono tutte le condizioni:

1. è `CURRENT`;
2. ha qualità `DIRECT`;
3. l'ordinamento del segnale nel profilo è `DEVICE_SEQUENCE` o `CONNECTION_ORDER`;
4. il segnale non è `DEGRADED` (§5.4);
5. la classe del dispositivo non è `RESEARCH_ONLY`;
6. non è un campione di connessione (`connectSample`) di un profilo con `connectSampleFresh = false` (DEV-012).

Per avviare o mantenere una sessione le evidenze positive (`LOAD_DETECTED`, `CLOSED`) non richiedono queste condizioni: bastano corrente e collegamento, perché aumentano la sorveglianza. Per portare un incidente in `RESOLUTION_PENDING`, che ferma audio e vibrazione, il positivo deve invece soddisfarle tutte. La valutazione lo espone con `primaryCanReduceRisk` (§8.1, RFC-004 §6).

### 4.3 Parametri di policy

```kotlin
data class SafetyPolicy(
    val version: String,
    val recoveryGraceMs: Long,          // grazia dopo un ripristino o dopo la fine di una causa locale
    val localLossEscalationMs: Long,    // durata massima della lettura «causa locale» in sessione
    val vehicleStopToleranceMs: Long,   // sosta massima che non interrompe un viaggio (§5.5)
    val coTravelMinMs: Long,            // durata minima del viaggio con il collegamento connesso (§5.5)
    val motionMaxAgeMs: Long,           // età massima del contesto di viaggio confermato (§5.5)
    val byProfile: Map<ProfileId, ProfilePolicy>
)

data class ProfilePolicy(
    val maxObservationAgeMs: Map<PhysicalSignal, Long>,  // obbligatoria per ogni capacità HEARTBEAT o READ_ON_DEMAND
    val linkLossGraceMs: Long,          // G: tolleranza prima di classificare il collegamento come perso
    val syncTimeoutMs: Long,            // attesa dello stato primario dopo una connessione
    val sessionEndConfirmMs: Long       // permanenza richiesta all'evidenza di fine sessione
)
```

La policy si valida al `Configure` (§12). `vehicleStopToleranceMs`, `coTravelMinMs` e `motionMaxAgeMs` devono essere maggiori di zero. Il profilo deve avere una `ProfilePolicy`, con un'età massima per ogni capacità `HEARTBEAT` o `READ_ON_DEMAND`; per `HEARTBEAT` l'età massima deve superare `heartbeatIntervalMs`. Altrimenti il `Configure` è rifiutato con `POLICY_MISSING`. Il reducer resta così totale (OBS-013).

**Valori iniziali solo per test sintetici e simulatore, NON per l'uso reale:**

| Parametro | Valore di laboratorio | Nota |
|---|---:|---|
| `maxObservationAgeMs` (heartbeat simulato a 5 s) | 15 000 | Tre heartbeat persi |
| `linkLossGraceMs` (*G*) | 3 000 | Si somma al supervision timeout BLE, che precede l'evento di disconnessione (RFC-005 §7) |
| `syncTimeoutMs` | 5 000 | Per il simulatore |
| `sessionEndConfirmMs` | 2 000 | Isteresi di fine sessione |
| `recoveryGraceMs` | 10 000 | Riconnessione dopo un ripristino del processo o la riaccensione della radio |
| `localLossEscalationMs` | 60 000 | Oltre questo tempo la causa locale non giustifica più un solo avviso |
| `vehicleStopToleranceMs` | 30 000 | Sosta (semaforo, coda) oltre la quale un viaggio con il collegamento perso è finito |
| `coTravelMinMs` | 60 000 | Viaggio con il collegamento connesso, molto oltre la portata BLE alla velocità di un veicolo |
| `motionMaxAgeMs` | 30 000 | Oltre questa età senza conferma il contesto vale `UNKNOWN`; il runtime lo riconferma più spesso (RFC-005 §6.3) |

Le grazie servono solo a classificare il collegamento: non ritardano una valutazione `DANGER` né un allarme hardware.

## 5. Ingresso e ordinamento

Il Core elabora un input alla volta attraverso una coda serializzata (RFC-007). `receivedAt` è l'istante monotono in cui l'engine ha accettato l'input nella coda (RFC-007 §2, ENG-002).

### 5.1 Osservazioni

Per ogni `AdapterEvent.Observation` del segnale `s`:

1. Il dispositivo è configurato (`UNKNOWN_DEVICE`) e `s` compare nel profilo (`SIGNAL_NOT_IN_PROFILE`).
2. Schema e intervalli (RFC-002 §5): `SCHEMA`, `OUT_OF_RANGE`. Con ordinamento `DEVICE_SEQUENCE`, una `deviceSequence` assente è `SCHEMA`.
3. Connessione: se il collegamento è `CONNECTED`, il record prende la `connectionSerial` corrente; altrimenti `null` e il record nasce `HISTORICAL` (§4.1, regola 2).
4. Duplicati sulla stessa connessione: una `dedupKey` già vista sulla connessione corrente è `DUPLICATE`. Su una connessione nuova la stessa chiave è accettata.
5. Ordinamento secondo il profilo per `s`:
   - `DEVICE_SEQUENCE`, con epoca `e` (assente = epoca vuota) e sequenza `q`:
     - `e` tra le epoche ritirate → `OBSOLETE_SEQUENCE`;
     - `e` diversa dall'epoca corrente e non ritirata → accettata come nuova epoca: l'epoca precedente passa tra le ritirate e le ultime sequenze per segnale si azzerano. L'adattatore dichiara una nuova epoca solo dopo un handshake verificabile; una nuova connessione non implica un reset della sequenza;
     - `q` minore dell'ultima sequenza di `s` nell'epoca → `OBSOLETE_SEQUENCE`;
     - `q` uguale all'ultima sequenza di `s`: sulla stessa connessione è `DUPLICATE`. Su una connessione diversa è un **rinnovo**, accettato se il valore coincide con quello dell'ultimo record di `s`, altrimenti `SEQUENCE_CONFLICT`. Il rinnovo è la rilettura dopo una riconnessione richiesta da DEV-008: senza questa regola sarebbe scartata (H-28);
     - `q` maggiore → accettata.
   - `CONNECTION_ORDER`: vale l'ordine di arrivo sulla stessa connessione; solo la `dedupKey` identifica i duplicati.
   - `UNVERIFIED`: il record è accettato, diventa il più recente per ordine di arrivo, ma non può ridurre il rischio (§4.2). La classe vieta `UNVERIFIED` sul segnale primario (RFC-002 §9).
6. Il record accettato riceve `ingressSequence` (contatore per dispositivo, da 1) e `recordId = "<deviceId>:r<ingressSequence>"`. `connectSample` è vero se è il primo record di `s` sulla connessione. Il record sostituisce `latestBySignal[s]` e cancella i fault `FAULT` e `UNAVAILABLE` di `s`.

**Limite:** con ordinamento `UNVERIFIED` e senza `dedupKey`, un evento ritardato non si distingue da uno nuovo. Per questo un record `UNVERIFIED` non riduce mai il rischio.

### 5.2 Eventi di collegamento

Il Core tiene due identità di connessione:

- `runtimeConnectionId`, l'ultimo `connectionId` del runtime accettato. Serve solo a ordinare gli eventi. Il runtime lo numera in modo monotono per dispositivo nel proprio processo; `ProcessRecovered` lo azzera.
- `connectionSerial`, contatore del Core persistito e mai azzerato. Aumenta di 1 a ogni passaggio a `CONNECTED` accettato e identifica la connessione nei record.

Per ogni `LinkChanged(state, cause, connectionId)`:

1. Dispositivo non configurato → `UNKNOWN_DEVICE`. `cause` assente con `DISCONNECTED` o `UNAVAILABLE` → `SCHEMA`.
2. Ordine:
   - `connectionId` minore di `runtimeConnectionId` → `OBSOLETE_SEQUENCE`;
   - uguale, con lo stesso stato, oppure con uno stato terminale (`DISCONNECTED`, `UNAVAILABLE`) quando un terminale è già stato raggiunto → accettato senza effetti (idempotente);
   - uguale, con uno stato che avanza nell'ordine `CONNECTING` → `CONNECTED` → terminale → accettato;
   - uguale, con uno stato che retrocede in quell'ordine, per esempio `CONNECTED` dopo `DISCONNECTED` → `OBSOLETE_SEQUENCE`;
   - maggiore, oppure qualunque id con `runtimeConnectionId` nullo → nuovo tentativo, accettato.
3. Transizioni:
   - **verso `CONNECTED`** da uno stato non connesso: `connectionSerial + 1`, `connectedSince = receivedAt`. Vengono azzerati `notConnectedSince`, `graceFrom`, `graceOrigin`, i fault e lo stato `DEGRADED` di ogni segnale e le chiavi di deduplica della connessione precedente;
   - **da `CONNECTED`** a uno stato non connesso (compreso `CONNECTING` con un nuovo id): `notConnectedSince = graceFrom = receivedAt`, `graceOrigin = LOSS`, `lastLossCause = cause ?: UNKNOWN`, `lostInTransit` secondo §5.5 (calcolato prima di azzerare `connectedSince`), `connectedSince = null`. In sessione si apre `primaryGap`, se è assente (§7.1);
   - **`CONNECTED` con un nuovo id mentre il collegamento è `CONNECTED`** (disconnessione non segnalata, H-25): si applica la regola «da `CONNECTED`» con causa `UNKNOWN` e subito dopo la regola «verso `CONNECTED`», con lo stesso `receivedAt`. I record della connessione precedente diventano storici;
   - **tra stati non connessi:** cambiano solo stato, `runtimeConnectionId` e, se presente, `lastLossCause`. Gli istanti restano invariati: un tentativo fallito non è una nuova perdita (H-26).

### 5.3 Condizioni di piattaforma

`ConditionsChanged` sostituisce l'insieme delle condizioni. `SafetyState.platform` conserva per ogni condizione l'istante da cui è presente.

- Se compare `RADIO_OFF` o `TRANSPORT_PERMISSION_MISSING`, ogni collegamento `CONNECTED` passa a `DISCONNECTED` con la regola «da `CONNECTED`» di §5.2. La causa è `RADIO_OFF` o `PERMISSION_DENIED`; `runtimeConnectionId` resta invariato. Difende dal caso in cui lo stack Bluetooth si spegne senza callback di disconnessione (H-25, RFC-005 AND-018).
- Se scompare l'ultima condizione locale presente, per ogni dispositivo con collegamento non connesso **la cui perdita era locale** con l'insieme di condizioni precedente (§8.2): `graceOrigin = LOCAL_CAUSE_CLEARED`, `graceFrom = receivedAt`, `lastLossCause = UNKNOWN`. La grazia dura `recoveryGraceMs`, ma non oltre `notConnectedSince + localLossEscalationMs` (`graceEnd`, §8.2). In sessione `primaryGap.transientUntil` diventa `graceEnd + syncTimeoutMs`. Da quel momento la perdita è compatibile con un allontanamento (R5, poi R6).
- Gli altri dispositivi non cambiano. Una condizione comparsa dopo la perdita non l'ha spiegata, e la sua scomparsa non concede altra grazia. Così l'alternanza di radio spenta e accesa non rinvia la risposta critica oltre `localLossEscalationMs` (OBS-016).

### 5.4 Fault e disponibilità

| Evento | Effetto sui segnali interessati |
|---|---|
| `Fault(code, affectedSignals)` | Fault `FAULT` con `code`. `affectedSignals` vuoto = tutti i segnali del profilo; `recoverable` resta diagnostico |
| `CapabilityChanged(s, UNAVAILABLE)` | Fault `UNAVAILABLE` |
| `CapabilityChanged(s, DEGRADED)` | Marcatura `DEGRADED`: il segnale non riduce il rischio (§4.2) |
| `CapabilityChanged(s, AVAILABLE)` | Cancella ogni fault e marcatura di `s` |

`Fault` e `CapabilityChanged` accettati consumano una `ingressSequence`, che li ordina rispetto ai record. `FAULT` e `UNAVAILABLE` si cancellano con un record più recente di `s`, con `AVAILABLE` o con una nuova connessione; `DEGRADED` solo con `AVAILABLE` o con una nuova connessione. `Fault(UNSUPPORTED_FIRMWARE)` vale come gli altri fault: la classe cambia solo con un `Configure` del runtime (RFC-002 §7.1).

### 5.5 Contesto di viaggio del telefono

`MotionChanged` (RFC-002 §6) aggiorna `SafetyState.motion`, comune a tutti i dispositivi perché descrive il telefono:

```kotlin
data class MotionStatus(
    val motion: PhoneMotion,                // UNKNOWN se il runtime non ha mai inviato un valore
    val since: MonotonicInstant?,           // primo MotionChanged con questa categoria
    val confirmedAt: MonotonicInstant?,     // ultimo MotionChanged con questa categoria
    val travelSince: MonotonicInstant?      // inizio del viaggio in corso; null se nessun viaggio
)
```

Il contesto è **recente** a un istante *t* se *t* < `confirmedAt + motionMaxAgeMs`; altrimenti vale `UNKNOWN`. Il telefono è **in viaggio** a *t* se il contesto è recente, `travelSince` non è nullo e `motion` è `VEHICLE_MOVING`, oppure `STATIONARY` con *t* < `since + vehicleStopToleranceMs`.

Per ogni `MotionChanged` accettato, prima si chiudono le perdite in viaggio interrotte (sotto) con lo stato precedente a `receivedAt`, poi:

- stessa categoria di `motion`: solo `confirmedAt = receivedAt`;
- categoria diversa: `motion`, `since` e `confirmedAt` diventano la nuova categoria e `receivedAt`;
- `VEHICLE_MOVING`: se con lo stato precedente il telefono era in viaggio a `receivedAt`, il viaggio continua; altrimenti `travelSince = receivedAt`;
- `STATIONARY`: `travelSince` non cambia;
- `ON_FOOT` o `UNKNOWN`: `travelSince = null`.

**Classificazione della perdita.** Alla transizione «da `CONNECTED`» di §5.2, `lostInTransit` è vero solo se a `receivedAt` valgono tutte le condizioni:

1. contesto recente con `motion = VEHICLE_MOVING`: una perdita durante una sosta non è in viaggio;
2. `travelSince` non nullo e `connectedSince ≤ travelSince`: il collegamento era connesso per tutto il viaggio;
3. `receivedAt − travelSince ≥ coTravelMinMs`: il viaggio con il collegamento connesso è durato abbastanza da escludere un telefono che si allontana in un altro veicolo.

Le condizioni 2 e 3 sono l'evidenza che telefono e seggiolino viaggiavano insieme: alla velocità di un veicolo, due veicoli diversi escono dalla portata BLE in pochi secondi. Una perdita già in corso (tentativi falliti, ripristino) non è mai una nuova perdita e non diventa in viaggio.

**Interruzione.** `lostInTransit` torna falso, e non torna più vero per quella perdita, al primo input con il telefono non in viaggio: `ON_FOOT`, `UNKNOWN`, contesto non recente, sosta oltre `vehicleStopToleranceMs`, oppure `ProcessRecovered` (§10.2). Le ultime due scadenze sono candidati di §11, quindi il `Tick` arriva anche senza nuovi input; per RFC-007 §4 un `Tick` scaduto si elabora prima dell'input successivo. Un nuovo `VEHICLE_MOVING` dopo l'interruzione non riapre il rinvio: è il caso dell'adulto che scende, cammina e riparte con un'altra auto lasciando il bambino nella prima (H-34). Torna a `CONNECTED`: `lostInTransit = false`.

Una **perdita in viaggio** è una perdita con *L* non `CONNECTED`, `lostInTransit` vero **e** il telefono in viaggio a `now`. Così la valutazione non dipende dall'ordine in cui il reducer azzera `lostInTransit` nello stesso input.

Il contesto non prova nulla sul seggiolino: rinvia soltanto la risposta critica di SAF-007, perché con il telefono e il seggiolino nello stesso veicolo in movimento la lettura «l'adulto si è allontanato dal seggiolino» non è plausibile. Resta la lettura «il monitoraggio si è interrotto con il bambino a bordo», alla quale risponde un avviso (RFC-004 §4). Senza sorgente del contesto (`UNKNOWN`) il comportamento è quello di R5 e R6.

## 6. Evidenze

Le evidenze sono interpretazioni tipizzate dei record e dello stato del collegamento, con validità e limiti:

```kotlin
enum class EvidenceKind {
    SEAT_LOAD_PRESENT, SEAT_LOAD_ABSENT, SEAT_STATE_UNKNOWN,
    RESTRAINT_CLOSED, RESTRAINT_OPEN, RESTRAINT_STATE_UNKNOWN,
    LINK_INTERRUPTED, LINK_LOST, PLATFORM_BLOCKED,
    DEVICE_FAULT, HARDWARE_ALARM, BATTERY_LOW,
    USER_ATTESTATION,
    SEPARATION_CONFIRMED          // riservato: nessuna fonte validata nella serie 0.x
}

enum class EvidenceValidity { CURRENT, STALE, HISTORICAL }

@JvmInline value class EvidenceId(val value: String)   // "<kind>:<ref>"

data class Evidence(
    val id: EvidenceId,
    val deviceId: DeviceId,
    val kind: EvidenceKind,
    val validity: EvidenceValidity,
    val canReduceRisk: Boolean,          // §4.2
    val sourceRecordIds: Set<RecordId>,
    val limitations: Set<String> = emptySet()
)
```

Riferimento (`ref`) dell'identificativo, che è deterministico:

| Evidenze | `ref` |
|---|---|
| Da un record (seduta, ritenuta, allarme hardware, batteria) | `recordId` |
| `LINK_INTERRUPTED`, `LINK_LOST` | `<deviceId>@<boot>/<elapsedMs>` di `graceFrom` |
| `PLATFORM_BLOCKED` | `<deviceId>@<boot>/<elapsedMs>` dell'istante da cui è presente la condizione |
| `DEVICE_FAULT` | `<deviceId>:f<ingressSequence>` del fault |
| `USER_ATTESTATION` | `<deviceId>@<boot>/<elapsedMs>` dell'attestazione |

`evidenceIds` di una valutazione contiene le evidenze usate dalla regola applicata e quelle dei motivi secondari, in ordine lessicografico:

| Regola o motivo | Evidenze |
|---|---|
| R0, R1, R11, R14 | Nessuna |
| R2 | `SEPARATION_CONFIRMED` |
| R3 | `HARDWARE_ALARM` del record `LocalAlarm` |
| R4 | `PLATFORM_BLOCKED` della condizione locale scelta; evidenza positiva di `lastPositive`, se esiste |
| R5, R5b, R6 | `LINK_INTERRUPTED` (R5) o `LINK_LOST` (R5b, R6); evidenza positiva di `lastPositive`, se esiste |
| R7 | `DEVICE_FAULT` del fault, con quel motivo; altrimenti l'evidenza di *P*, se esiste |
| R8, R9, R10, R12, R13 | Evidenza di *P*, se esiste |
| Motivi secondari | `BATTERY_LOW` del record; `PLATFORM_BLOCKED` per `ALERT_PATH_BLOCKED`, `RADIO_OFF`, `PERMISSION_MISSING`; `DEVICE_FAULT` del fault; nessuna per gli altri |

L'evidenza di un record è del tipo che corrisponde al suo stato (per esempio `SEAT_LOAD_PRESENT` per `LOAD_DETECTED`, `RESTRAINT_OPEN` per `OPEN`). Poiché `revision` cambia quando cambiano le evidenze, questa tabella rende la revisione deterministica (INV-006).

`SEPARATION_CONFIRMED` richiede un segnale specifico e validato, ad esempio un futuro segnale del veicolo. Una disconnessione BLE non lo produce mai. `USER_ATTESTATION` è un'evidenza umana: chiude una sessione solo alle condizioni di §7.2.

## 7. Sessione di monitoraggio e memoria per dispositivo

### 7.1 Stato

```kotlin
@JvmInline value class SessionId(val value: String)     // "<deviceId>:s<n>"

enum class SessionOrigin { EVIDENCE, STATE_LOSS }

data class MonitoringSession(
    val sessionId: SessionId,
    val origin: SessionOrigin,
    val startedAt: MonotonicInstant,
    val lastPositive: RecordId?,         // null solo con origin = STATE_LOSS, finché non arriva un positivo
    val endCandidate: EndCandidate?      // evidenza di fine sessione in attesa di conferma
)

data class EndCandidate(val recordId: RecordId, val since: MonotonicInstant)

enum class GraceOrigin { LOSS, RECOVERY, LOCAL_CAUSE_CLEARED }

data class LinkStatus(
    val state: LinkState,
    val runtimeConnectionId: Long?,
    val connectionSerial: Long,                 // da 0; +1 a ogni CONNECTED
    val lastLossCause: LinkCause?,
    val connectedSince: MonotonicInstant?,      // solo in CONNECTED
    val notConnectedSince: MonotonicInstant?,   // istante della perdita; null in CONNECTED
    val graceFrom: MonotonicInstant?,           // inizio della grazia corrente; null in CONNECTED
    val graceOrigin: GraceOrigin?,
    val lostInTransit: Boolean                  // perdita classificata «in viaggio» e non ancora interrotta (§5.5)
)

/** In sessione: da quando il primario non è corrente e fino a quando i motivi restano transitori. */
data class PrimaryGap(val since: MonotonicInstant, val transientUntil: MonotonicInstant)

enum class SignalFaultKind { FAULT, UNAVAILABLE, DEGRADED }
data class SignalFault(val kind: SignalFaultKind, val code: FaultCode?, val ingressSequence: Long)

data class SequenceMark(val sequence: Long, val connectionSerial: Long?)

data class OrderingMemory(
    val currentEpoch: String?,
    val retiredEpochs: List<String>,                        // almeno le ultime 8
    val lastSequenceBySignal: Map<PhysicalSignal, SequenceMark>,
    val dedupKeysThisConnection: List<String>               // almeno le ultime 256
)

data class DeviceConfig(
    val profile: DeviceProfile,
    val monitoringEnabled: Boolean,
    val firmwareSupported: Boolean,
    val monitoringClass: MonitoringClass        // derivata (RFC-002 §9)
)

data class DeviceSafetyMemory(
    val deviceId: DeviceId,
    val config: DeviceConfig,
    val nextIngressSequence: Long,              // da 1
    val nextSessionNumber: Long,                // da 1
    val ordering: OrderingMemory,
    val latestBySignal: Map<PhysicalSignal, IngressRecord>,
    val link: LinkStatus,
    val primaryGap: PrimaryGap?,
    val faults: Map<PhysicalSignal, SignalFault>,
    val session: MonitoringSession?,
    val blindSinceRecovery: Boolean,            // ripristino senza sessione, dispositivo non ancora osservato
    val assessment: SafetyAssessment?
)

data class SafetyState(
    val devices: Map<DeviceId, DeviceSafetyMemory>,           // iterata in ordine di DeviceId
    val platform: Map<PlatformCondition, MonotonicInstant>,   // condizione → presente da
    val motion: MotionStatus,                                 // contesto di viaggio del telefono (§5.5)
    val retiredDevices: Set<DeviceId>,                        // rimossi, mai riusati
    val lastInputAt: MonotonicInstant?
)
```

**`PrimaryGap`.** In sessione il primario è **utilizzabile** se *P* è `CURRENT` e il suo stato non è `UNKNOWN`. Dopo ogni input, in sessione:

- se il primario non è utilizzabile e `primaryGap` è assente, si apre `primaryGap(since, transientUntil)`. `since` è l'istante in cui il primario ha smesso di essere utilizzabile: il `receivedAt` della perdita del collegamento, del fault, del record `UNKNOWN` o del `Configure` che cambia profilo; per la scadenza d'età, `receivedAt + maxObservationAgeMs` del record. `transientUntil = since + G + syncTimeoutMs`;
- se il primario è utilizzabile, `primaryGap` si chiude;
- alla fine della sessione `primaryGap` si annulla.

In sessione, quindi, `primaryGap` è presente se e solo se il primario non è utilizzabile. Riconnessioni e tentativi falliti non lo azzerano: un collegamento intermittente non resta transitorio per sempre (OBS-015, H-26). Solo due eventi ne spostano il limite: la fine di una causa locale (§5.3) e un ripristino che non trova un `primaryGap` aperto nello stesso boot (§10.2).

**Identificativi.** `DeviceId` usa solo i caratteri `[A-Za-z0-9_-]` (al massimo 64), e `phone` è riservato (RFC-004 §5). `SessionId = "<deviceId>:s<nextSessionNumber>"`. Gli identificativi non contengono mai dati personali né il MAC. Un `DeviceId` rimosso non si riusa: il runtime ne genera uno nuovo a ogni associazione (RFC-005 §4.1), e il Core lo conserva in `retiredDevices` e rifiuta con `DEVICE_RETIRED` un `Configure` che lo usa. Altrimenti i contatori ripartirebbero da 1 e le chiavi d'idempotenza di un nuovo incidente collidere con quelle conservate nell'outbox (RFC-004 §10).

### 7.2 Regole della sessione

Con *primario* si intende il segnale primario del profilo (RFC-002 §9). Sono **positive** `LOAD_DETECTED` e `CLOSED`; sono **di fine sessione** `NO_LOAD` (classe `OCCUPANCY`) e `OPEN` (classe `RESTRAINT`).

Le regole si valutano sullo stato risultante da **ogni** input, compresi `Configure` e `Tick`, in questo ordine:

| # | Transizione | Condizione | Motivo |
|---|---|---|---|
| S1 | Fine per disattivazione o rimozione | `Configure` con `monitoringEnabled = false` o `profile = null` e `riskReviewConfirmed = true`. Senza conferma, con sessione aperta, il `Configure` è rifiutato `RISK_REVIEW_REQUIRED` | `MONITORING_DISABLED` |
| S2 | Fine per attestazione | Input `Attestation` del dispositivo e **nessun** primario positivo `CURRENT` | `SESSION_ENDED_BY_ATTESTATION` |
| S3 | Conferma della fine | Primario corrente di fine sessione che può ridurre il rischio (§4.2). Se `endCandidate` è assente si imposta a (record, `receivedAt` del record). La sessione termina quando `now − endCandidate.since ≥ sessionEndConfirmMs` e la condizione vale ancora. Se la condizione cade prima, `endCandidate` si annulla | `SESSION_ENDED_EMPTY` (classe `OCCUPANCY`) / `SESSION_ENDED_RESTRAINT_OPEN` (classe `RESTRAINT`) |
| S4 | Avvio | Monitoraggio abilitato, classe diversa da `RESEARCH_ONLY`, nessuna sessione, primario positivo `CURRENT` (qualunque qualità) | `SESSION_STARTED` |

- Durante una sessione, un nuovo primario positivo aggiorna `lastPositive` e annulla `endCandidate`.
- Alla fine della sessione `primaryGap` e `endCandidate` si annullano; la storia positiva passa all'audit e non conta più per la valutazione.
- Un'attestazione mentre un positivo è corrente (l'adulto è presso il seggiolino) non chiude la sessione: vale solo per gli incidenti (RFC-004 §7).
- Ogni avvio e ogni fine producono un `SessionEvent` (§8.1).

**Limite del profilo clip:** `OPEN` chiude la sessione pur senza provare che il bambino sia stato tolto. Senza questa regola ogni fine viaggio con una clip produrrebbe un allarme. Il rischio residuo (clip aperta, bambino lasciato sul seggiolino) è dichiarato come H-19 (RFC-006 §5) e l'interfaccia lo deve esplicitare.

**Isteresi.** `sessionEndConfirmMs` evita che un solo campione `NO_LOAD` spurio, con il bambino seduto, chiuda la sessione e tolga ogni allarme successivo (H-29). Se il collegamento cade durante la conferma, il record diventa storico e la sessione resta aperta: vale R5, poi R6. È l'esito prudente; la latenza reale di `NO_LOAD` alla rimozione va misurata al G0 rispetto a supervision timeout + *G* (RFC-006 §6).

## 8. Valutazione

### 8.1 Tipi

```kotlin
enum class SafetyStatus {
    NOT_MONITORING, EMPTY_OBSERVED, MONITORING,
    ATTENTION_REQUIRED, DANGER, MONITORING_LOST
}

enum class ReasonCode {
    // stato normale e sessione
    OCCUPANCY_OBSERVED, RESTRAINT_CLOSED_ONLY, EMPTY_SEAT_OBSERVED, NO_ACTIVE_SESSION,
    SESSION_STARTED, SESSION_END_PENDING, SESSION_ENDED_EMPTY, SESSION_ENDED_RESTRAINT_OPEN,
    SESSION_ENDED_BY_ATTESTATION, MONITORING_DISABLED, PROFILE_RESEARCH_ONLY,
    // osservabilità
    LINK_INTERRUPTED, LINK_LOST_WITH_POSITIVE_HISTORY, LINK_LOST_IN_TRANSIT,
    RADIO_OFF, PERMISSION_MISSING, SYNC_PENDING, SENSOR_STATE_UNKNOWN,
    OBSERVATION_STALE, NEGATIVE_EVIDENCE_UNVERIFIED,
    RESTART_RECOVERY, RECOVERY_GAP, STATE_LOST,
    // dispositivo e piattaforma
    DEVICE_FAULT, FIRMWARE_UNSUPPORTED, HARDWARE_ALARM, BATTERY_LOW, ALERT_PATH_BLOCKED,
    // riservato
    SEPARATION_CONFIRMED
}

enum class LocalAlarmView { ACTIVE_CURRENT, INACTIVE_CURRENT, NOT_CURRENT }

data class SafetyAssessment(
    val deviceId: DeviceId,
    val revision: Long,                    // da 1; +1 a ogni cambiamento
    val status: SafetyStatus,
    val primaryReason: ReasonCode,
    val reasons: Set<ReasonCode>,          // contiene primaryReason e i motivi secondari
    val localAlarm: LocalAlarmView,
    val localAlarmRecordId: RecordId?,     // record da cui deriva localAlarm, se esiste
    val primaryCanReduceRisk: Boolean,     // P corrente che soddisfa §4.2; falso senza P corrente
    val evidenceIds: Set<EvidenceId>,
    val sessionId: SessionId?,
    val monitoringClass: MonitoringClass,
    val maturity: MaturityLevel,
    val evaluatedAt: MonotonicInstant      // istante dell'ultimo cambiamento
)

sealed interface SessionEvent {
    val deviceId: DeviceId
    val sessionId: SessionId
    val at: MonotonicInstant
    data class Started(
        override val deviceId: DeviceId, override val sessionId: SessionId,
        override val at: MonotonicInstant, val origin: SessionOrigin, val recordId: RecordId?
    ) : SessionEvent
    data class Ended(
        override val deviceId: DeviceId, override val sessionId: SessionId,
        override val at: MonotonicInstant, val reason: ReasonCode   // SESSION_ENDED_* o MONITORING_DISABLED
    ) : SessionEvent
}
```

`EMPTY_OBSERVED` sostituisce il `SAFE` della 0.1 e significa **seduta rilevata vuota con dato fresco e diretto**, non «bambino al sicuro». L'interfaccia mostra ad esempio «Seggiolino rilevato vuoto».

`localAlarm` riguarda l'ultimo record `LocalAlarm`:

- `ACTIVE_CURRENT`: corrente e attivo;
- `INACTIVE_CURRENT`: corrente, non attivo, e può ridurre il rischio (§4.2);
- `NOT_CURRENT`: in ogni altro caso, compresa l'assenza del segnale.

Una valutazione è **transitoria** se `primaryReason` è `LINK_INTERRUPTED` o `SYNC_PENDING`. `SessionEvent`, `SafetyAssessment` e i tipi che usano stanno in `core-api`, perché li consuma anche `core-alarm`.

### 8.2 Procedura di decisione

Prima si applicano le regole di sessione (§7.2). Poi stato e motivo principale sono dati dalla **prima** regola che corrisponde.

Notazione:

- *P* è l'ultimo record del segnale primario e *L* lo stato del collegamento.
- *G* è `linkLossGraceMs`.
- `graceEnd` è `graceFrom + G` con `graceOrigin = LOSS`; `graceFrom + recoveryGraceMs` con `RECOVERY`; il minimo tra `graceFrom + recoveryGraceMs` e `notConnectedSince + localLossEscalationMs` con `LOCAL_CAUSE_CLEARED`.
- **Perdita locale:** *L* non è `CONNECTED` ed è presente una condizione `TRANSPORT_PERMISSION_MISSING` o `RADIO_OFF` comparsa non oltre `notConnectedSince + G`. Una condizione comparsa dopo non spiega la perdita.
- **Perdita in viaggio:** definita in §5.5.

| # | Condizione | Stato | Motivo principale |
|---|---|---|---|
| R0 | Monitoraggio disabilitato (nessuna sessione, per S1) | `NOT_MONITORING` | `MONITORING_DISABLED` |
| R1 | Nessuna sessione, classe `RESEARCH_ONLY` | `NOT_MONITORING` | `PROFILE_RESEARCH_ONLY` |
| R2 | Sessione, evidenza `SEPARATION_CONFIRMED` corrente | `DANGER` | `SEPARATION_CONFIRMED` |
| R3 | `localAlarm = ACTIVE_CURRENT` | `ATTENTION_REQUIRED` | `HARDWARE_ALARM` |
| R4 | Sessione, perdita locale, `now − notConnectedSince < localLossEscalationMs` | `ATTENTION_REQUIRED` | `PERMISSION_MISSING` se manca il permesso, altrimenti `RADIO_OFF` |
| R5 | Sessione, *L* non `CONNECTED`, `now < graceEnd` e `now < primaryGap.transientUntil` | `ATTENTION_REQUIRED` | `LINK_INTERRUPTED` |
| R5b | Sessione, perdita in viaggio | `ATTENTION_REQUIRED` | `LINK_LOST_IN_TRANSIT` |
| R6 | Sessione, *L* non `CONNECTED` | `ATTENTION_REQUIRED` | `LINK_LOST_WITH_POSITIVE_HISTORY` |
| R7 | Sessione, *L* `CONNECTED`, e classe `RESEARCH_ONLY` oppure *P* non corrente | `ATTENTION_REQUIRED` | Il primo che vale: `FIRMWARE_UNSUPPORTED` (classe `RESEARCH_ONLY` con `firmwareSupported = false`); `PROFILE_RESEARCH_ONLY` (classe `RESEARCH_ONLY` per il profilo); `DEVICE_FAULT` (fault `FAULT` o `UNAVAILABLE` sul primario); `OBSERVATION_STALE` (*P* della connessione corrente scaduto per età); `SYNC_PENDING` (`now < connectedSince + syncTimeoutMs` e `now < primaryGap.transientUntil`); `SENSOR_STATE_UNKNOWN` |
| R8 | Sessione, *P* corrente con stato `UNKNOWN` | `ATTENTION_REQUIRED` | `SENSOR_STATE_UNKNOWN` |
| R9 | Sessione, *P* corrente di fine sessione che non può ridurre il rischio | `ATTENTION_REQUIRED` | `NEGATIVE_EVIDENCE_UNVERIFIED` |
| R10 | Sessione, *P* corrente positivo, oppure di fine sessione con conferma in corso (S3) | `MONITORING` | Positivo: `OCCUPANCY_OBSERVED` (classe `OCCUPANCY`) o `RESTRAINT_CLOSED_ONLY` (classe `RESTRAINT`). Fine in conferma: `SESSION_END_PENDING` |
| R11 | Nessuna sessione e `blindSinceRecovery` | `MONITORING_LOST` | `RECOVERY_GAP` |
| R12 | Nessuna sessione, *L* `CONNECTED` con `now − connectedSince ≥ syncTimeoutMs`, *P* non corrente o `UNKNOWN` | `MONITORING_LOST` | `SENSOR_STATE_UNKNOWN` |
| R13 | Nessuna sessione, classe `OCCUPANCY`, *P* `NO_LOAD` corrente che può ridurre il rischio | `EMPTY_OBSERVED` | `EMPTY_SEAT_OBSERVED` |
| R14 | Tutti gli altri casi | `NOT_MONITORING` | Motivo di fine sessione se la sessione è terminata con questo input; altrimenti `NO_ACTIVE_SESSION` |

Con una sessione aperta, R0 e R1 non si applicano: un dispositivo diventato non idoneo dà R7 (`FIRMWARE_UNSUPPORTED` o `PROFILE_RESEARCH_ONLY`) a collegamento connesso, e R4…R6 restano applicabili quando il collegamento cade. Una sessione non diventa mai `NOT_MONITORING` per un cambio di configurazione (INV-008).

R4 è limitato nel tempo. Oltre `localLossEscalationMs` la perdita locale passa a R6, cioè alla risposta critica di SAF-007, con il motivo locale tra i secondari. La lettura innocua («Bluetooth spento con l'adulto accanto al bambino») è plausibile solo per un tempo limitato (OBS-016).

R5b, inserita dopo R5 senza rinumerare le regole, vale dopo la grazia e solo finché la perdita resta in viaggio (OBS-019). Una perdita locale in viaggio dà R4 fino a `localLossEscalationMs`, poi R5b se il viaggio continua. All'interruzione la grazia è di solito già trascorsa, quindi si passa subito a R6; se l'interruzione arriva entro *G* dalla perdita vale ancora R5 fino a `graceEnd`.

### 8.3 Motivi secondari

Si aggiungono senza cambiare stato né motivo principale:

| Motivo | Condizione |
|---|---|
| `SESSION_STARTED` | Nella valutazione dell'input che avvia la sessione |
| `SESSION_ENDED_*`, `MONITORING_DISABLED` | Nella valutazione dell'input che chiude la sessione, se non è già il motivo principale |
| `RESTART_RECOVERY` | R5 o R6 con `graceOrigin = RECOVERY` |
| `RADIO_OFF` / `PERMISSION_MISSING` | R5b o R6 dopo una perdita locale (stessa precedenza di R4) |
| `STATE_LOST` | Sessione con `origin = STATE_LOSS` |
| `FIRMWARE_UNSUPPORTED` | R1 con `firmwareSupported = false` |
| `BATTERY_LOW` | Ultimo record `Battery` con `low = true`, qualunque sia la validità |
| `ALERT_PATH_BLOCKED` | Sessione aperta e piattaforma con `ALERT_PERMISSION_MISSING`, `ALERT_CHANNEL_BLOCKED` o `BACKGROUND_EXECUTION_RESTRICTED` |
| `DEVICE_FAULT` | Fault `FAULT` o `UNAVAILABLE` su un segnale non primario, oppure su quello primario in R12 |

`blindSinceRecovery` si azzera al primo primario corrente o all'avvio di una sessione.

### 8.4 Razionale

- L'ordine è: rischio, osservabilità persa, operativo, rassicurante. Il rischio attivo prevale su ogni condizione di monitoraggio degradato.
- Durante una sessione esiste per costruzione un'evidenza positiva (o una sessione presunta dopo una perdita di stato), quindi la perdita di osservabilità produce sempre `ATTENTION_REQUIRED`, mai `MONITORING_LOST` né uno stato rassicurante (INV-008).
- Fuori sessione la non osservabilità è normale: il seggiolino è lontano dal telefono. `MONITORING_LOST` indica solo un punto cieco anomalo, cioè un ripristino dopo un intervallo non osservato oppure un dispositivo connesso il cui stato non è leggibile. Fuori sessione non apre incidenti (RFC-004 §4): un avviso a ogni fine viaggio o a ogni riavvio notturno sarebbe un falso allarme sistematico (H-15).
- R5b non dichiara che il bambino sia a bordo e non è rassicurante: è `ATTENTION_REQUIRED`. Riduce solo l'urgenza finché telefono e seggiolino, per l'evidenza di §5.5, viaggiano nello stesso veicolo in movimento. Il rinvio non ha un limite di durata, ma richiede conferme continue del contesto: la prima sosta lunga, il primo passaggio a piedi o la prima conferma mancata lo chiudono per sempre. Il ritardo massimo dopo l'arrivo è il minimo tra il riconoscimento del passaggio a piedi, `vehicleStopToleranceMs` dall'inizio della sosta e `motionMaxAgeMs` dall'ultima conferma (H-34).
- R6 non dichiara l'abbandono: dichiara che il telefono non vede più un seggiolino che risultava occupato (classe `OCCUPANCY`) o con la clip chiusa (classe `RESTRAINT`, che non prova la presenza). La risposta è dimensionata da RFC-004 secondo SAF-007.

## 9. Transizioni principali

| Situazione | Prima | Dopo | Regola |
|---|---|---|---|
| Connessione, `LOAD_DETECTED` | `NOT_MONITORING` | `MONITORING`, sessione avviata | S4, R10 |
| `NO_LOAD` diretto | `MONITORING` | `MONITORING` (`SESSION_END_PENDING`), poi dopo `sessionEndConfirmMs` `EMPTY_OBSERVED` e sessione chiusa | S3, R10, R13 |
| Collegamento perso dopo `EMPTY_OBSERVED` | `EMPTY_OBSERVED` | `NOT_MONITORING` (`NO_ACTIVE_SESSION`), nessun allarme | R14 |
| Clip chiusa | `NOT_MONITORING` | `MONITORING` (`RESTRAINT_CLOSED_ONLY`) | S4, R10 |
| Clip aperta diretta | `MONITORING` | `SESSION_END_PENDING`, poi `NOT_MONITORING` con sessione chiusa e limite dichiarato | S3, R14 |
| Disconnessione per timeout con sessione | `MONITORING` | `ATTENTION_REQUIRED` (`LINK_INTERRUPTED`), dopo *G* (`LINK_LOST_WITH_POSITIVE_HISTORY`) | R5, R6 |
| Tentativi di riconnessione falliti | `LINK_INTERRUPTED` | Invariato fino a `notConnectedSince + G`, poi R6 | §5.2, R6 |
| Collegamento intermittente senza lettura | `MONITORING` | Transitorio fino a `primaryGap.transientUntil`, poi R6 o `SENSOR_STATE_UNKNOWN` | R5…R7 |
| Bluetooth spento con sessione | `MONITORING` | `ATTENTION_REQUIRED` (`RADIO_OFF`), dopo `localLossEscalationMs` R6 | §5.3, R4, R6 |
| Perdita del collegamento in viaggio | `MONITORING` | `LINK_INTERRUPTED` per *G*, poi `LINK_LOST_IN_TRANSIT` | §5.5, R5, R5b |
| Fine del viaggio con collegamento perso (a piedi, contesto sconosciuto, sosta lunga) | `LINK_LOST_IN_TRANSIT` | `LINK_LOST_WITH_POSITIVE_HISTORY` | §5.5, R6 |
| Bluetooth riacceso senza riconnessione | `RADIO_OFF` | `LINK_INTERRUPTED` per `recoveryGraceMs`, poi R6 | §5.3, R5, R6 |
| Riconnessione con sessione, prima della lettura | `ATTENTION_REQUIRED` | `SYNC_PENDING`; oltre il limite cumulativo `SENSOR_STATE_UNKNOWN` | R7 |
| Lettura fresca `LOAD_DETECTED` dopo la riconnessione | `ATTENTION_REQUIRED` | `MONITORING` (gli incidenti seguono RFC-004) | R10 |
| `NO_LOAD` `INFERRED` o campione di connessione non fresco con sessione | `MONITORING` | `ATTENTION_REQUIRED` (`NEGATIVE_EVIDENCE_UNVERIFIED`) | §4.2, R9 |
| Profilo o firmware non idoneo con sessione | `MONITORING` | `ATTENTION_REQUIRED` (`PROFILE_RESEARCH_ONLY` o `FIRMWARE_UNSUPPORTED`); sessione aperta | R7 |
| Riavvio del telefono con sessione | qualunque | `LINK_INTERRUPTED` + `RESTART_RECOVERY`, dopo `recoveryGraceMs` `LINK_LOST_WITH_POSITIVE_HISTORY` | §10, R5, R6 |
| Riavvio senza sessione, dispositivo non raggiungibile | qualunque | `MONITORING_LOST` (`RECOVERY_GAP`), senza incidente | §10, R11 |
| Stato persistito illeggibile | — | Sessione presunta per ogni dispositivo abilitato (`STATE_LOST`) | §10.4 |
| Fault del sensore con sessione | `MONITORING` | `ATTENTION_REQUIRED` (`DEVICE_FAULT`) | R7 |
| Batteria scarica con sessione | `MONITORING` | `MONITORING` + `BATTERY_LOW` | §8.3 |

## 10. Riconnessione, crash e riavvio

### 10.1 Riconnessione

- `CONNECTED` non rende correnti i record precedenti: sono `HISTORICAL` per la regola 2 di §4.1, perché appartengono a un'altra `connectionSerial`.
- L'adattatore esegue la sincronizzazione del profilo e pubblica lo stato primario (RFC-002 §7.1). Una rilettura invariata è un rinnovo (§5.1). Fino ad allora vale `SYNC_PENDING`; oltre `syncTimeoutMs` o oltre il limite cumulativo, `SENSOR_STATE_UNKNOWN`.
- La riconnessione non chiude incidenti critici (RFC-004, INV-009).

### 10.2 Riavvio dell'app nello stesso boot

- Si ripristinano configurazione, profili, sessioni, incidenti e outbox; la continuità del collegamento è persa.
- L'engine elabora `ProcessRecovered` (RFC-007 §5). Per ogni dispositivo:
  - il collegamento passa a `DISCONNECTED`, con `runtimeConnectionId = null`, `lastLossCause = UNKNOWN`, `graceFrom = now` e `graceOrigin = RECOVERY`;
  - `notConnectedSince` resta quello salvato se il collegamento salvato non era `CONNECTED` e il boot è lo stesso; altrimenti diventa `now`;
  - fault, marcature `DEGRADED`, chiavi di deduplica ed `endCandidate` si azzerano;
  - in sessione un `primaryGap` salvato nello stesso boot resta invariato; altrimenti `primaryGap` riparte da `now` con `recoveryGraceMs` al posto di *G*;
  - le condizioni di piattaforma restano quelle salvate finché il runtime non invia un nuovo `ConditionsChanged`. Nello stesso boot conservano il loro istante; con boot cambiato l'istante diventa `now`;
  - il contesto di viaggio (§5.5) riparte da `UNKNOWN`, con `since`, `confirmedAt` e `travelSince` nulli, e `lostInTransit` diventa falso per ogni dispositivo. L'intervallo non osservato poteva contenere il passaggio a piedi; dopo un ripristino con il collegamento già perso in viaggio non c'è più rinvio, anche al volante (H-34). Nello stesso boot il `primaryGap` salvato è già oltre `transientUntil`, quindi R5 non si applica e vale subito R6; con boot cambiato vale R5 per `recoveryGraceMs` e poi R6.

  Così un ripristino non riapre la finestra di R4 né il limite dei motivi transitori. Una revoca del permesso che termina il processo, o una serie di crash ravvicinati, non rinvia la risposta critica oltre OBS-015 e OBS-016.
- I record precedenti diventano `HISTORICAL`.
- Con sessione attiva: R5 per `recoveryGraceMs` e poi R6, finché una lettura fresca non riporta il dispositivo in R10. La grazia di ripristino è più lunga di *G* perché la riconnessione dopo un riavvio richiede più tempo: un crash durante la guida non deve produrre un allarme critico al volante (R1-25 della revisione). Se però il collegamento era già perso in viaggio, il ripristino chiude il rinvio di R5b (§5.5): l'intervallo non osservato non si può attribuire al viaggio, e nello stesso boot si passa subito a R6.
- Senza sessione, con monitoraggio abilitato e classe idonea: `blindSinceRecovery = true`, cioè R11 finché il dispositivo non viene osservato.

### 10.3 Riavvio del telefono

Come sopra. In più il `boot` cambia: nessun istante del boot precedente è confrontabile. `EMPTY_OBSERVED` non può essere ripristinato per costruzione, perché richiede un record corrente.

### 10.4 Stato persistito illeggibile

Se `StateStore.load()` restituisce `Unreadable` (RFC-007 §3), l'engine riparte senza stato. Il primo `Configure` di ogni dispositivo dopo la perdita arriva con `stateLost = true`, anche in un processo successivo (RFC-007 §5). Se il monitoraggio è abilitato, il reducer crea una **sessione presunta**, qualunque sia la classe:

- `origin = STATE_LOSS`, `lastPositive = null`;
- collegamento con `graceOrigin = RECOVERY` e `primaryGap` da `receivedAt`.

Vale anche per la classe `RESEARCH_ONLY`: un dispositivo può diventarlo a sessione aperta (§8.2, INV-008), e dopo la perdita non si può sapere se una sessione c'era. Con quella classe nessuna lettura riduce il rischio: la sessione si chiude solo con un'attestazione, con la disattivazione o con la rimozione, finché la classe non torna idonea.

Vale poi la logica normale: una lettura fresca porta in R10, oppure `NO_LOAD` diretto chiude la sessione (S3); senza lettura vale R5 e poi R6. Il motivo secondario `STATE_LOST` spiega l'origine. Possono nascere falsi allarmi (H-30): è il prezzo accettato per non trasformare una corruzione dei dati in uno stato rassicurante (OBS-018).

### 10.5 Processo terminato, arresto forzato, limiti di piattaforma

Se il processo non è in esecuzione nessuna regola si applica e nessun avviso è possibile. Il modello descrive il comportamento **quando il Core è in esecuzione**. Al ripristino il runtime fornisce la causa della terminazione, dove la piattaforma la rende disponibile (RFC-005 §10), e l'engine registra l'intervallo non osservato nell'audit.

## 11. Timer e scadenze

I timer non sono eventi hardware. Il reducer restituisce `nextEvaluationAt`, il minimo di un **elenco chiuso** di candidati, per ogni dispositivo:

1. sessione, perdita locale: `notConnectedSince + localLossEscalationMs`;
2. sessione, *L* non connesso senza perdita locale: `graceEnd` e `primaryGap.transientUntil`;
3. sessione, *L* connesso e *P* non corrente: `connectedSince + syncTimeoutMs` e `primaryGap.transientUntil`;
4. nessuna sessione, *L* connesso e *P* non corrente o `UNKNOWN`: `connectedSince + syncTimeoutMs`;
5. ultimo record del primario e di `DEVICE_LOCAL_ALARM`, se `CURRENT` e con `HEARTBEAT` o `READ_ON_DEMAND`: `receivedAt + maxObservationAgeMs`;
6. sessione con `endCandidate`: `endCandidate.since + sessionEndConfirmMs`;
7. sessione, perdita in viaggio con `STATIONARY`: `motion.since + vehicleStopToleranceMs`;
8. sessione, perdita in viaggio: `motion.confirmedAt + motionMaxAgeMs`.

Contano solo i candidati strettamente successivi a `now` e dello stesso boot. L'urgenza della scadenza restituita è `CRITICAL_WINDOW` se almeno un candidato pendente, anche successivo al minimo, è di un dispositivo in sessione; altrimenti `NORMAL`. Così una scadenza normale più vicina non toglie il wake lock a una finestra critica successiva (RFC-005 §8.1). L'engine pianifica un `Tick` al minimo tra questa scadenza e quella dell'allarme (RFC-007 §4). Un `Tick` ricalcola validità e regole ma **non crea osservazioni**.

Un `Tick` in ritardo non salta mai una transizione. La valutazione usa il `now` effettivo, quindi `LINK_LOST_WITH_POSITIVE_HISTORY` arriva tardi ma arriva. Se prima del `Tick` arriva un altro input, l'engine elabora prima un `Tick` per la scadenza superata (RFC-007, ENG-011): senza questa regola una riconnessione tardiva cancellerebbe la transizione e la sua traccia. La puntualità dei tick in produzione è un requisito del runtime (RFC-005 §8), non del reducer. Per i test si iniettano clock e scheduler finti.

## 12. Reducer

```kotlin
sealed interface SafetyInput {
    data class Adapter(val event: AdapterEvent, val receivedAt: MonotonicInstant) : SafetyInput
    data class Platform(val event: PlatformEvent, val receivedAt: MonotonicInstant) : SafetyInput
    data class Configure(
        val deviceId: DeviceId,
        val profile: DeviceProfile?,          // null = rimozione
        val monitoringEnabled: Boolean,
        val firmwareSupported: Boolean,       // da Identification (RFC-002 §7.1)
        val riskReviewConfirmed: Boolean,     // revisione del rischio fatta dall'utente (RFC-005 §11)
        val stateLost: Boolean,               // impostato dall'engine (§10.4)
        val receivedAt: MonotonicInstant
    ) : SafetyInput
    data class Attestation(val deviceId: DeviceId, val receivedAt: MonotonicInstant) : SafetyInput
    data class ProcessRecovered(
        val gap: RecoveryGap,                 // core-api, RFC-007 §5
        val lastCommitAt: MonotonicInstant?,
        val receivedAt: MonotonicInstant
    ) : SafetyInput
    data object Tick : SafetyInput
}

fun reduceSafety(
    state: SafetyState,
    input: SafetyInput,
    now: MonotonicInstant,
    wallClockMs: Long,                        // solo audit
    policy: SafetyPolicy
): SafetyReduction

data class SafetyReduction(
    val state: SafetyState,
    val rejected: RejectReason?,
    val changedAssessments: List<SafetyAssessment>,   // in ordine di DeviceId
    val sessionEvents: List<SessionEvent>,            // in ordine di DeviceId
    val removedDevices: List<DeviceId>,
    val nextEvaluationAt: Deadline?,
    val audit: List<SafetyAuditRecord>
)
```

- La funzione è pura rispetto agli input: nessuna lettura di Bluetooth, ora civile, rete o UI.
- **Ogni chiamata rivaluta tutti i dispositivi** all'istante `now`, non solo quello dell'input.
- `revision` di una valutazione parte da 1 e aumenta di 1 **solo** quando cambiano stato, motivo principale, motivi, evidenze, sessione, `localAlarm`, `localAlarmRecordId`, `primaryCanReduceRisk`, classe o maturità; `evaluatedAt` è il `now` di quel cambiamento.

**`Configure`:**

- Profilo non valido (RFC-002 §4.1) → `SCHEMA`; policy mancante o incoerente (§4.3) → `POLICY_MISSING`. Lo stato precedente resta invariato.
- **Nuovo dispositivo:** collegamento `DISCONNECTED` con `notConnectedSince = graceFrom = receivedAt` e `graceOrigin = LOSS`; nessuna sessione, salvo `stateLost` (§10.4). Un `DeviceId` in `retiredDevices` è rifiutato `DEVICE_RETIRED` (§7.1).
- **Riconfigurazione:** sessione e collegamento si conservano. I record di un altro profilo diventano storici (§4.1, regola 2) e la classe si ricalcola. Se la sessione è aperta vale R7, mai R0 o R1.
- **Disattivazione o rimozione:** con una sessione aperta richiede `riskReviewConfirmed`, altrimenti `RISK_REVIEW_REQUIRED` (S1). L'engine applica lo stesso controllo agli incidenti non risolti, che il reducer di sicurezza non vede (RFC-007 §4). La rimozione elimina la memoria del dispositivo, aggiunge il `DeviceId` a `retiredDevices` e lo elenca in `removedDevices`.
- **Abilitazione:** le regole di sessione si valutano subito. Se un positivo è già corrente, la sessione parte senza attendere un nuovo evento.

**Attestation:** dispositivo sconosciuto → `UNKNOWN_DEVICE`. Senza sessione non cambia lo stato di sicurezza, ma l'engine la inoltra comunque al reducer di allarme (RFC-007 §4).

## 13. Audit e privacy

Il reducer registra per ogni valutazione cambiata e per ogni input rifiutato i campi che può calcolare:

- `deviceId` pseudonimo, revisione, stato e motivo principale precedenti e nuovi, motivi, identificativi di evidenze e record;
- versione della policy, `profileId` e `adapterVersion` del profilo;
- tipo dell'input che ha causato la transizione, motivo di rifiuto, `now` e `wallClockMs`.

```kotlin
enum class SafetyAuditKind { ASSESSMENT_CHANGED, SESSION_EVENT, INPUT_REJECTED, DEVICE_CONFIGURED, PROCESS_RECOVERED }

data class SafetyAuditRecord(
    val at: MonotonicInstant,
    val wallClockMs: Long,
    val kind: SafetyAuditKind,
    val inputKind: String,                 // tipo dell'input, per esempio "Adapter.Observation"
    val deviceId: DeviceId?,
    val previousRevision: Long?,
    val revision: Long?,
    val previousStatus: SafetyStatus?,
    val status: SafetyStatus?,
    val previousPrimaryReason: ReasonCode?,
    val primaryReason: ReasonCode?,
    val reasons: Set<ReasonCode>,
    val evidenceIds: Set<EvidenceId>,
    val recordIds: Set<RecordId>,
    val sessionEvent: SessionEvent?,
    val rejected: RejectReason?,
    val policyVersion: String,
    val profileId: ProfileId?,
    val adapterVersion: String?
)
```

L'engine avvolge i record in un `AuditEnvelope` con identificativo del processo, sessione di boot e versione dell'app (RFC-007 §6). Il firmware letto arriva al Core solo attraverso il profilo e il `Configure`.

Niente nomi di bambini, posizione o payload BLE grezzi nei log predefiniti. Conservazione locale limitata e configurabile; esportazione diagnostica solo su azione volontaria, con redazione (RFC-005 §12).

## 14. Test di accettazione

Salvo indicazione, profilo cuscino simulato con ordinamento `DEVICE_SEQUENCE`, `connectSampleFresh = true`, valori di §4.3 e nessun `MotionChanged` (contesto `UNKNOWN`, quindi nessuna perdita in viaggio).

| ID | Scenario | Aspettativa |
|---|---|---|
| OBS-T01 | `LOAD_DETECTED` corrente, collegamento connesso | Sessione avviata, `MONITORING` |
| OBS-T02 | Con sessione, `NO_LOAD` diretto e corrente mantenuto per `sessionEndConfirmMs` | `SESSION_END_PENDING`, poi sessione chiusa ed `EMPTY_OBSERVED` |
| OBS-T03 | Profilo clip: clip chiusa senza sensore di seduta | Nessuna evidenza di seduta; `MONITORING` con `RESTRAINT_CLOSED_ONLY` |
| OBS-T04 | Collegamento perso per timeout dopo `LOAD_DETECTED` | `LINK_INTERRUPTED`, poi dopo *G* `LINK_LOST_WITH_POSITIVE_HISTORY`; mai stato rassicurante |
| OBS-T05 | Collegamento perso senza sessione | `NOT_MONITORING` (`NO_ACTIVE_SESSION`), nessun motivo di rischio |
| OBS-T06 | Profilo heartbeat, con sessione: heartbeat assente oltre l'età massima, collegamento connesso | Record `STALE`; `OBSERVATION_STALE` all'istante `receivedAt + maxObservationAgeMs` |
| OBS-T07 | Con sessione, riconnessione e lettura fresca `LOAD_DETECTED` | *P* corrente sulla nuova connessione; `MONITORING` (R10) |
| OBS-T08 | Con sessione, riconnessione senza lettura | `SYNC_PENDING`, poi `SENSOR_STATE_UNKNOWN` al primo tra `connectedSince + syncTimeoutMs` e `transientUntil`; nessun ritorno automatico a `MONITORING` o `EMPTY_OBSERVED` |
| OBS-T09 | Osservazione con `dedupKey` già vista sulla stessa connessione | Rifiutata `DUPLICATE`, revisione invariata |
| OBS-T10 | `NO_LOAD` con sequenza minore di un `LOAD_DETECTED` già accettato, stessa epoca | Rifiutata `OBSOLETE_SEQUENCE`, stato invariato |
| OBS-T11 | `now` precedente a `lastInputAt` nello stesso boot | Input rifiutato `CLOCK_VIOLATION`, stato invariato |
| OBS-T12 | Riavvio del telefono | Record del boot precedente `HISTORICAL` |
| OBS-T13 | Crash con sessione aperta | Sessione ripristinata, R5 e poi R6; nessuna chiusura implicita |
| OBS-T14 | `ConditionsChanged{TRANSPORT_PERMISSION_MISSING}` con sessione | `ATTENTION_REQUIRED` con `PERMISSION_MISSING` |
| OBS-T15 | Due seggiolini, uno disconnesso | Sessioni, evidenze e stati indipendenti |
| OBS-T16 | *Riservato:* evidenza `SEPARATION_CONFIRMED` iniettata da un generatore di test, con sessione | `DANGER` immediato, senza grazia. Nessun input della 0.x la produce |
| OBS-T17 | `Tick` senza eventi | Nessuna osservazione inventata; solo validità e classificazione del collegamento aggiornate |
| OBS-T18 | Temperatura NaN, batteria 150% | Input rifiutati `OUT_OF_RANGE` |
| OBS-T19 | `Configure(firmwareSupported = false)` senza sessione | `NOT_MONITORING` con `PROFILE_RESEARCH_ONLY` e `FIRMWARE_UNSUPPORTED`; nessuna sessione |
| OBS-T20 | Segnale non primario con ordinamento `UNVERIFIED` | Accettato, non riduce il rischio |
| OBS-T21 | Prima evidenza positiva senza azioni dell'utente | Sessione avviata automaticamente; evento `SESSION_STARTED` |
| OBS-T22 | Collegamento perso dopo `EMPTY_OBSERVED` | `NOT_MONITORING`, nessun motivo di rischio |
| OBS-T23 | Profilo clip: `OPEN` diretta con sessione, mantenuta per `sessionEndConfirmMs` | Sessione chiusa `SESSION_ENDED_RESTRAINT_OPEN`; mai `EMPTY_OBSERVED` |
| OBS-T24 | `NO_LOAD` `INFERRED` con sessione | Sessione aperta; `NEGATIVE_EVIDENCE_UNVERIFIED` |
| OBS-T25 | Disconnessione e riconnessione con lettura entro *G* | `LINK_INTERRUPTED`, poi `SYNC_PENDING` fino alla lettura; mai `LINK_LOST_WITH_POSITIVE_HISTORY` |
| OBS-T26 | Bluetooth spento con sessione | `RADIO_OFF` per `localLossEscalationMs`, non `LINK_LOST_WITH_POSITIVE_HISTORY` prima di quell'istante |
| OBS-T27 | Attestazione con collegamento perso | Sessione chiusa `SESSION_ENDED_BY_ATTESTATION` |
| OBS-T28 | Attestazione con `LOAD_DETECTED` corrente | Sessione aperta, stato `MONITORING` |
| OBS-T29 | Dispositivo connesso senza sessione, stato non leggibile oltre `syncTimeoutMs` | `MONITORING_LOST` con `SENSOR_STATE_UNKNOWN` |
| OBS-T30 | Profilo con `stateOnConnect = NOT_AVAILABLE` | `RESEARCH_ONLY` |
| OBS-T31 | Ripristino senza sessione, dispositivo non raggiungibile | `MONITORING_LOST` con `RECOVERY_GAP` fino al primo primario corrente |
| OBS-T32 | Ripristino del processo con sessione attiva | `LINK_INTERRUPTED` + `RESTART_RECOVERY`, poi dopo `recoveryGraceMs` `LINK_LOST_WITH_POSITIVE_HISTORY` + `RESTART_RECOVERY` |
| OBS-T33 | Collegamento interrotto con sessione | `nextEvaluationAt = notConnectedSince + G` (urgenza `CRITICAL_WINDOW`); il `Tick` a quell'istante produce R6 |
| OBS-T34 | Monitoraggio disabilitato con sessione e `riskReviewConfirmed` | Sessione chiusa `MONITORING_DISABLED`, `NOT_MONITORING` |
| OBS-T35 | Bluetooth spento con sessione, poi `ConditionsChanged{}` con collegamento non connesso | `LINK_INTERRUPTED` per `recoveryGraceMs` dalla riaccensione, poi `LINK_LOST_WITH_POSITIVE_HISTORY` |
| OBS-T36 | `DISCONNECTED`, poi coppie `CONNECTING`/`DISCONNECTED` con nuovi id ogni 2 s | `notConnectedSince` invariato; R6 a `notConnectedSince + G` |
| OBS-T37 | `LinkChanged` con `connectionId` minore; stesso stato e stesso id; `CONNECTED` dopo `DISCONNECTED` con lo stesso id; `CONNECTED` dopo `CONNECTING` con lo stesso id | Rifiutato `OBSOLETE_SEQUENCE`; idempotente senza nuova revisione; rifiutato `OBSOLETE_SEQUENCE`; accettato con `connectionSerial + 1` |
| OBS-T38 | Collegamento intermittente: fasi `CONNECTED` più brevi di `syncTimeoutMs` senza lettura, alternate a fasi `DISCONNECTED` più brevi di *G* | Da `primaryGap.transientUntil` in poi: R6 nelle fasi disconnesse, `SENSOR_STATE_UNKNOWN` in quelle connesse; mai transitorio oltre il limite |
| OBS-T39 | Dopo una riconnessione, rilettura con la stessa (epoca, sequenza) e lo stesso valore; poi con valore diverso | Accettata come rinnovo, R10; rifiutata `SEQUENCE_CONFLICT` |
| OBS-T40 | `DEVICE_SEQUENCE`: epoca ritirata; nuova epoca; sequenza assente | `OBSOLETE_SEQUENCE`; accettata con sequenze azzerate; `SCHEMA` |
| OBS-T41 | Input rifiutati intercalati a input accettati; stessa `dedupKey` su una nuova connessione | `ingressSequence` senza buchi tra gli input accettati (record, fault, cambi di capacità), nessuna consumata dai rifiutati; chiave accettata sulla nuova connessione |
| OBS-T42 | `connectSampleFresh = false`: `NO_LOAD` come campione di connessione, poi `NO_LOAD` notificato | Prima R9 (`NEGATIVE_EVIDENCE_UNVERIFIED`); con la notifica parte la conferma S3 |
| OBS-T43 | `NO_LOAD` seguito da `LOAD_DETECTED` prima di `sessionEndConfirmMs` | Sessione aperta; `endCandidate` annullato; nessun `SessionEvent.Ended` |
| OBS-T44 | Sessione aperta, poi `Configure` con `firmwareSupported = false`; in un'altra prova, `Configure` con un profilo non idoneo | *Aspettativa precisata:* sessione aperta; a collegamento connesso `FIRMWARE_UNSUPPORTED` nel primo caso e `PROFILE_RESEARCH_ONLY` nel secondo; R5/R6 alla perdita del collegamento |
| OBS-T45 | Disattivazione o rimozione con sessione e senza `riskReviewConfirmed` | Rifiutato `RISK_REVIEW_REQUIRED`, stato invariato |
| OBS-T46 | Collegamento `CONNECTED`, poi `ConditionsChanged{RADIO_OFF}` senza `LinkChanged` | Collegamento forzato a `DISCONNECTED`, *P* `HISTORICAL`, R4 |
| OBS-T47 | Sessione, perdita con `TRANSPORT_PERMISSION_MISSING` e `RADIO_OFF` presenti insieme | Motivo `PERMISSION_MISSING` |
| OBS-T48 | `ProcessRecovered` con sessione, riconnessione dopo un tempo compreso tra *G* e `recoveryGraceMs` | `LINK_INTERRUPTED`, poi `SYNC_PENDING` fino alla lettura; nessun R6 |
| OBS-T49 | `Configure(stateLost = true)` per un dispositivo abilitato, anche `RESEARCH_ONLY` | Sessione presunta `STATE_LOSS` con `STATE_LOST`; R5, poi R6 senza lettura fresca; `NO_LOAD` diretto confermato la chiude, salvo `RESEARCH_ONLY` |
| OBS-T50 | `connectSampleFresh = false`: `LOAD_DETECTED` come campione di connessione, poi `LOAD_DETECTED` notificato | Prima R10 con `primaryCanReduceRisk = false`; con la notifica `primaryCanReduceRisk = true` e nuova revisione |
| OBS-T51 | Sessione: radio spenta a 0 s, riaccesa a 50 s, spenta a 55 s, riaccesa a 58 s, senza riconnessione | R4 fino a 50 s; R5 fino a 60 s (`notConnectedSince + localLossEscalationMs`); R6 da 60 s; la riaccensione a 58 s non concede altra grazia |
| OBS-T52 | Sessione: radio spenta a 0 s e riaccesa a 59 s, senza riconnessione | R5 fino a 60 s, R6 a 60 s e non a 69 s |
| OBS-T53 | Ripristino nello stesso boot con collegamento salvato non connesso e `TRANSPORT_PERMISSION_MISSING` salvata; poi due ripristini a 5 s di distanza con `primaryGap` aperto | `notConnectedSince` e istante della condizione conservati, quindi R4 non riparte; `primaryGap.transientUntil` invariato dal secondo ripristino |
| OBS-T54 | `LinkChanged(CONNECTED)` con un nuovo id mentre il collegamento è `CONNECTED` | Perdita e nuova connessione con lo stesso `receivedAt`: `connectionSerial + 1`, *P* `HISTORICAL`, `SYNC_PENDING`, `primaryGap` aperto |
| OBS-T55 | Sessione con primario utilizzabile, poi `Configure` che cambia profilo; poi record `UNKNOWN` | `primaryGap` aperto all'istante del `Configure`, mai assente mentre il primario non è utilizzabile; R7 transitorio al massimo fino a `transientUntil` |
| OBS-T56 | Rimozione di un dispositivo, poi `Configure` con lo stesso `DeviceId` | Rifiutato `DEVICE_RETIRED`, stato invariato |
| OBS-T57 | Sessione, collegamento connesso, `VEHICLE_MOVING` riconfermato per `coTravelMinMs`, poi `LinkChanged(DISCONNECTED, TIMEOUT)` | `lostInTransit` vero; `LINK_INTERRUPTED` fino a *G*, poi `LINK_LOST_IN_TRANSIT`; mai R6 finché il viaggio continua con conferme recenti |
| OBS-T58 | Come OBS-T57, poi `MotionChanged(ON_FOOT)`; variante con `MotionChanged(UNKNOWN)` | R6 (`LINK_LOST_WITH_POSITIVE_HISTORY`) con lo stesso `receivedAt`, senza altra grazia |
| OBS-T59 | Come OBS-T57, poi `STATIONARY`: (a) `VEHICLE_MOVING` prima di `vehicleStopToleranceMs`; (b) nessun input; (c) `VEHICLE_MOVING` dopo il limite | (a) R5b continua; (b) `Tick` a `since + vehicleStopToleranceMs` e R6; (c) R6 prima del nuovo input (`Tick` scaduto) e R6 dopo: il nuovo viaggio non riapre il rinvio |
| OBS-T60 | Sessione, `VEHICLE_MOVING` → `STATIONARY`, poi perdita durante la sosta, poi `VEHICLE_MOVING` | `lostInTransit` falso: R5 e poi R6 (parcheggio e allontanamento) |
| OBS-T61 | Sessione, perdita con `ON_FOOT` o con contesto `UNKNOWN`, poi `VEHICLE_MOVING` per più di `coTravelMinMs` | R5 e poi R6; un viaggio iniziato dopo la perdita non la rinvia (H-34) |
| OBS-T62 | `VEHICLE_MOVING` da meno di `coTravelMinMs` alla perdita; variante: collegamento connesso dopo `travelSince` | `lostInTransit` falso in entrambi i casi: R5 e poi R6 (seconda auto, telefono che si allontana in un altro veicolo) |
| OBS-T63 | Come OBS-T57, poi nessuna conferma del contesto | `Tick` a `confirmedAt + motionMaxAgeMs` e R6 |
| OBS-T64 | Sessione in R5b, poi `ProcessRecovered` nello stesso boot e `VEHICLE_MOVING` subito dopo; variante con boot cambiato | Contesto `UNKNOWN`, `lostInTransit` falso. Stesso boot: R6 subito (`primaryGap` salvato già scaduto). Boot cambiato: R5 per `recoveryGraceMs`, poi R6 |
| OBS-T65 | Sessione in viaggio da `coTravelMinMs`, `ConditionsChanged{RADIO_OFF}` | R4 fino a `localLossEscalationMs`, poi R5b con `RADIO_OFF` tra i secondari; R6 all'interruzione |
| OBS-T66 | Nessun `MotionChanged` (sorgente assente), stessi input di OBS-T57 | Comportamento identico a OBS-T04: R6 dopo *G* |
| OBS-T67 | `MotionChanged` ripetuto con la stessa categoria; `MotionChanged` senza sessione | Solo `confirmedAt` cambia; nessun cambiamento di valutazione; fuori sessione nessun effetto |
| OBS-T68 | Perdita e `MotionChanged(VEHICLE_MOVING)` con lo stesso `receivedAt`, in entrambi gli ordini di arrivo | La classificazione usa lo stato al momento della transizione «da `CONNECTED`»: con il `MotionChanged` dopo la perdita il viaggio è nuovo e `lostInTransit` è falso |

Aggiungere test property-based sugli invarianti di RFC-001 §7 e test model-based su sequenze casuali di connessione, seduta, clip, fault, condizioni di piattaforma, riavvio e tick.

## 15. Esempi di sequenze

Tempi del simulatore (§4.3): *G* = 3 s, sincronizzazione 5 s, conferma di fine 2 s, grazia di ripristino 10 s, escalation locale 60 s; profili con `connectSampleFresh = true`.

### Caso A: cuscino, il conducente si allontana e torna

```text
00:00  Link CONNECTED (id 1)            -> NOT_MONITORING (NO_ACTIVE_SESSION)
00:01  SeatLoad LOAD_DETECTED           -> MONITORING, sessione S1 avviata
00:10  Link DISCONNECTED (TIMEOUT)      -> ATTENTION_REQUIRED (LINK_INTERRUPTED); primaryGap fino a 00:18
00:13  Tick                             -> ATTENTION_REQUIRED (LINK_LOST_WITH_POSITIVE_HISTORY)
00:40  Link CONNECTED (id 2)            -> ATTENTION_REQUIRED (SENSOR_STATE_UNKNOWN: limite cumulativo superato)
00:41  SeatLoad NO_LOAD (DIRECT)        -> MONITORING (SESSION_END_PENDING)
00:43  Tick                             -> EMPTY_OBSERVED, sessione S1 chiusa (SESSION_ENDED_EMPTY)
```

### Caso B: clip, fine viaggio normale

```text
00:00  Link CONNECTED
00:01  Restraint CLOSED                 -> MONITORING (RESTRAINT_CLOSED_ONLY), sessione S2
00:30  Restraint OPEN (DIRECT)          -> MONITORING (SESSION_END_PENDING)
00:32  Tick                             -> NOT_MONITORING, S2 chiusa (SESSION_ENDED_RESTRAINT_OPEN)
00:50  Link DISCONNECTED                -> NOT_MONITORING (NO_ACTIVE_SESSION), nessun allarme
```

### Caso C: riavvio del telefono durante una sessione

```text
Boot A: LOAD_DETECTED, sessione S3, poi spegnimento
Boot B: ProcessRecovered                -> record HISTORICAL; LINK_INTERRUPTED + RESTART_RECOVERY
Boot B: +10 s senza connessione         -> LINK_LOST_WITH_POSITIVE_HISTORY + RESTART_RECOVERY
Boot B: connessione e LOAD_DETECTED     -> MONITORING (S3 prosegue)
```

### Caso D: Bluetooth spento, poi il conducente si allontana

```text
00:00  sessione S4, MONITORING
05:00  ConditionsChanged{RADIO_OFF}     -> collegamento forzato a DISCONNECTED; ATTENTION_REQUIRED (RADIO_OFF)
06:00  Tick                             -> LINK_LOST_WITH_POSITIVE_HISTORY + RADIO_OFF (risposta critica, RFC-004)
Variante: 05:40 ConditionsChanged{}     -> LINK_INTERRUPTED fino a 05:50, poi LINK_LOST_WITH_POSITIVE_HISTORY
```

## 16. Decisioni

### Proposta da adottare

1. **Evidence-first:** valutazione derivata da evidenze tipizzate con validità calcolata.
2. **Freschezza per semantica:** età massima per heartbeat e lettura su richiesta; continuità della connessione per `ON_CHANGE`; nessun timeout universale.
3. **Collegamento ordinato:** `connectionId` del runtime per l'ordine, `connectionSerial` del Core per l'identità; istanti cambiati solo dalle transizioni reali; limite cumulativo `PrimaryGap`.
4. **Causa locale limitata:** vale solo con la condizione presente e per `localLossEscalationMs`; poi SAF-007.
5. **Sessione automatica:** inizio con la prima evidenza positiva, fine solo con evidenza diretta confermata, attestazione o disattivazione dopo la revisione del rischio; sessione presunta dopo una perdita di stato.
6. **Fail-degraded:** l'incertezza durante una sessione è sempre visibile e mai rassicurante.
7. **Reducer puro e totale**, che rivaluta tutti i dispositivi, con scadenze da un elenco chiuso e revisioni che cambiano solo con l'esito.
8. **No auto-resolve:** riconnessione e presa visione non cancellano rischi critici.

### Punti aperti

- Valori di `linkLossGraceMs`, `syncTimeoutMs`, `sessionEndConfirmMs`, `recoveryGraceMs` e `localLossEscalationMs` per profilo reale: da misurare e da analisi dei rischi (RFC-006 §8).
- Latenza di `NO_LOAD` alla rimozione rispetto a supervision timeout + *G*: misura obbligatoria al G0 per ogni profilo, perché una latenza maggiore produrrebbe un allarme a ogni fine viaggio rapida.

## Riferimenti

- RFC-001, RFC-002, RFC-004, RFC-005, RFC-007 di questo repository.
- [Android: BLE in background](https://developer.android.com/develop/connectivity/bluetooth/ble/background)

## Cronologia

| Versione | Data | Modifiche |
|---|---|---|
| 0.1 | 2026-12-19 | Bozza iniziale. |
| 0.2 | 2026-12-21 | `MonotonicInstant`; validità calcolata al posto del ciclo di vita memorizzato; freschezza per `UpdateMode` (chiude la questione dei sensori event-driven); record d'ingresso con istante assegnato dal Core; sessione di monitoraggio automatica; procedura di decisione R0…R14 senza alternative; `SAFE` → `EMPTY_OBSERVED`; `ReasonCode` completati; `nextEvaluationAt`; revisione solo su cambiamento; OBS-T05, T08, T11 ridefiniti; test OBS-T21…T34. Include i rilievi della revisione indipendente: requisiti OBS-014…018; `elapsedSince`, `Deadline` e confini inclusivi; controllo del clock solo nel reducer; `RejectReason` completati; deduplica per connessione con rinnovo, `SEQUENCE_CONFLICT`, epoche ritirate; `connectionId`/`connectionSerial`; transizioni di collegamento reali; condizioni locali che forzano la disconnessione e che, alla scomparsa, avviano la grazia di ripristino; `PrimaryGap`; ciclo di vita di fault e disponibilità; identificativi deterministici; sessione con origine, isteresi `sessionEndConfirmMs` e sessione presunta per stato illeggibile; `primaryReason`, `localAlarm`, `SessionEvent`; R4 limitato da `localLossEscalationMs`; R0/R1 solo senza sessione; R7 con `FIRMWARE_UNSUPPORTED`; `NO_ACTIVE_SESSION` al posto dei motivi vuoti; motivi secondari in tabella; `recoveryGraceMs`; elenco chiuso delle scadenze; semantica completa di `Configure`; precondizioni dei test precisate; test OBS-T35…T49; esempio D. Seconda verifica: `primaryCanReduceRisk` nella valutazione; grazia dopo la fine della causa locale solo per le perdite locali e limitata da `localLossEscalationMs`; ripristino nello stesso boot che conserva istanti e `primaryGap`; primario utilizzabile e `primaryGap` sempre presente quando non lo è; ordine dei `LinkChanged` con lo stesso id e connessione nuova senza disconnessione; `PROFILE_RESEARCH_ONLY` in R7; `DEVICE_RETIRED`; urgenza con candidati critici pendenti; evidenze per regola; `SafetyAuditRecord`; test OBS-T25, T37, T41, T44, T48 precisati e OBS-T50…T56. Analisi: `scaffolding/analyses/2026-12-21-revisione-specifiche/`. |
| 0.2 | 2026-12-22 | Decisioni del curatore (D-01…D-18) confermate, con D-01 modificata: perdita del collegamento in viaggio (contesto di viaggio del telefono, §5.5, `PhoneMotion`, `vehicleStopToleranceMs`, R5b, revisione indipendente applicata: `LINK_LOST_IN_TRANSIT`, OBS-019, `lostInTransit` con evidenza di viaggio comune (`coTravelMinMs`), contesto con età massima (`motionMaxAgeMs`), nessun rinvio dopo un ripristino; test OBS-T57…T68). Stato `Accepted`. |
| 0.2 | 2026-12-23 | §10.4: rinvio alla RFC-007 0.2 per la durata della perdita di stato. Sessione presunta per ogni dispositivo abilitato, anche `RESEARCH_ONLY`, come già in OBS-018 (decisione del curatore); OBS-T49 esteso. |
