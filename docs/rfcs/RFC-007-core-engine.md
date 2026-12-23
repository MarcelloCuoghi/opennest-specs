# OpenNest RFC-007: Core Engine & Ports

**Stato:** Accepted 0.4 (2026-12-23)
**Progetto:** Nido / OpenNest
**Data:** 2026-12-21
**Dipende da:** RFC-001, RFC-002, RFC-003, RFC-004
**Ambito:** orchestrazione dei reducer, coda serializzata, porte verso la piattaforma, persistenza atomica, esecuzione degli effetti, ripristino.

## 1. Obiettivo

RFC-003 e RFC-004 definiscono due reducer puri. Serve un componente che, senza dipendere da Android:

- riceva gli input da adattatori, runtime e interfaccia e li elabori **uno alla volta**;
- assegni gli istanti con un clock monotono iniettato;
- passi l'esito della valutazione alla policy di allarme in un ordine fisso;
- renda persistente tutto **prima** di eseguire effetti;
- pianifichi le scadenze ed esegua gli intenti di consegna;
- ripristini lo stato dopo un crash, anche quando lo stato salvato è illeggibile.

Senza questa specifica ogni host (app Android, simulatore, test di integrazione) dovrebbe reimplementare l'orchestrazione, con il rischio di ordini di esecuzione diversi. Il modulo è `core-engine` in `opennest-core`.

### Non-obiettivi

- Gestire Bluetooth, permessi, notifiche o servizi: lo fanno le implementazioni delle porte (RFC-005).
- Definire lo schema fisico del database: l'engine richiede solo una porta con commit atomico.

## 2. Requisiti

| ID | Requisito |
|---|---|
| ENG-001 | Gli input si elaborano uno alla volta, in ordine di accettazione; i reducer non sono mai eseguiti in concorrenza. |
| ENG-002 | `receivedAt` è l'istante monotono in cui l'engine accetta l'input nella coda, letto in modo atomico con l'accodamento; `now` è l'istante di elaborazione; vale sempre `receivedAt ≤ now`. |
| ENG-003 | Stato di sicurezza, incidenti, outbox e audit di un input si salvano in un unico commit atomico, prima di qualunque effetto. |
| ENG-004 | Gli effetti si eseguono solo a partire dall'outbox salvata e sono idempotenti per chiave (RFC-004 §10). |
| ENG-005 | È pianificata una sola scadenza, la minima tra `nextEvaluationAt` e `nextDeadlineAt`, con l'urgenza maggiore tra le due restituite dai reducer; un `Tick` in ritardo è ammesso e non salta transizioni (ENG-011). |
| ENG-006 | Se il commit fallisce, l'engine non perde rischi in silenzio: esegue comunque gli allarmi locali dallo stato in memoria, non esegue invii remoti e dichiara il monitoraggio compromesso (ENG-013). |
| ENG-007 | `core-engine` non dipende da Android: ogni interazione con la piattaforma passa da una porta. |
| ENG-008 | L'interfaccia legge solo snapshot di stato salvato e modifica lo stato solo inviando input. L'unica eccezione è lo stato in memoria pubblicato con `persistenceDegraded = true` (ENG-013). |
| ENG-009 | La coda non scarta mai input di sicurezza; i `Tick` pendenti si possono accorpare. |
| ENG-010 | `ConfirmPhysicalCheck` si elabora con entrambi i reducer nello stesso commit: prima l'attestazione nel reducer di sicurezza, poi l'azione nel reducer di allarme, poi le valutazioni cambiate. |
| ENG-011 | L'ordine delle chiamate ai reducer per un input è fisso (§4.1). Prima di un input diverso da `Tick`, se la scadenza pianificata è precedente o uguale al `receivedAt` dell'input, l'engine elabora e salva un `Tick`. |
| ENG-012 | Gli effetti si eseguono in serie per corsia (incidente o sessione, canale), nell'ordine dell'outbox. Si saltano le voci obsolete e quelle in corso. Un'eccezione dà una ricevuta `UNKNOWN`; una cancellazione non dà ricevuta (§4.2). |
| ENG-013 | Dopo un commit fallito lo stato in memoria resta la base degli input successivi e il commit completo si ritenta a ogni input, finché non riesce (§4.4). |
| ENG-014 | Uno stato persistito illeggibile non si scarta in silenzio: si conserva per la diagnostica e i dispositivi configurati ripartono con una sessione presunta (§5, RFC-003 §10.4). |
| ENG-015 | Gli esiti successivi di un effetto, come l'interruzione spontanea di un allarme continuo, rientrano nell'engine come ricevute (§3, §4.2). |
| ENG-016 | Una perdita di stato fa parte dello stato salvato e sopravvive alla morte del processo; termina solo con un `ConfigurationCompleted` salvato, senza `Configure` rifiutati in sospeso (§5). |
| ENG-017 | Uno store che non risponde non ferma la valutazione: `commit` e `load()` hanno un limite di tempo, oltre il quale valgono come falliti. Non ci sono mai due commit in corso, e un commit in ritardo non sovrascrive uno stato più recente (§4.4). |
| ENG-018 | Un `execute` che non ritorna entro il limite di tempo dà una ricevuta `UNKNOWN` e libera la corsia; un intento vecchio che si conclude in ritardo non prevale su uno più recente (§4.2). |

## 3. Porte e tipi condivisi

```kotlin
interface MonotonicClock { fun now(): MonotonicInstant }   // include la BootSessionId (RFC-003 §2)
interface WallClock { fun nowMs(): Long }                  // solo visualizzazione e audit

interface DeadlineScheduler {
    /** Sostituisce la scadenza precedente; all'istante `at` o dopo invoca onDeadline una volta. */
    fun scheduleAt(at: MonotonicInstant, urgency: DeadlineUrgency, onDeadline: () -> Unit)
    fun cancel()
}

interface StateStore {
    suspend fun load(): LoadResult
    suspend fun commit(change: StateCommit)                // tutto o niente; in caso di errore lancia un'eccezione
}

interface AlertDelivery {
    /** Ritorna quando la piattaforma ha accettato o rifiutato la richiesta; per un ALERT continuo, all'avvio. */
    suspend fun execute(intent: AlarmIntent): DeliveryOutcome   // RFC-004 §9
    /** Esiti successivi, per esempio FAILED quando un allarme continuo termina da solo. */
    val updates: Flow<DeliveryUpdate>
}

data class DeliveryUpdate(val idempotencyKey: String, val outcome: DeliveryOutcome)

sealed interface LoadResult {
    data object Empty : LoadResult                                     // primo avvio
    data class Loaded(val state: PersistedState) : LoadResult
    data class Unreadable(val schemaVersion: Int?, val diagnosticRef: String) : LoadResult
}

data class PersistedState(
    val schemaVersion: Int,
    val safety: SafetyState,
    val alarm: AlarmState,
    val lastCommitAt: MonotonicInstant?,
    val stateLost: Boolean                 // perdita non ancora chiusa (§5, ENG-016)
)

data class StateCommit(val state: PersistedState, val audit: List<AuditEnvelope>)   // snapshot completo

// In core-api, perché li usano anche i reducer:
enum class TerminationCause {
    USER_REQUESTED, CRASH, ANR, LOW_MEMORY, SYSTEM_KILLED,
    PERMISSION_CHANGE, DEVICE_REBOOT, APP_UPDATED, UNKNOWN
}
data class RecoveryGap(val cause: TerminationCause, val detail: String?)
```

| Porta | Android (RFC-005) | Test e simulatore |
|---|---|---|
| `MonotonicClock` | `SystemClock.elapsedRealtime()` + identificativo di boot (RFC-005 §10) | Clock virtuale |
| `WallClock` | `System.currentTimeMillis()` | Valore fisso o programmato |
| `DeadlineScheduler` | Timer nel servizio con wake lock limitato per `CRITICAL_WINDOW` (RFC-005 §8) | Scheduler virtuale |
| `StateStore` | Room in transazione, `PersistedState` come blob versionato (RFC-005 §10) | In memoria, con iniezione di errori |
| `AlertDelivery` | `PlatformAlarmDelivery` (RFC-005 §9) | Registro di intenti con esiti programmabili |

- `PersistedState` è l'**unica** fonte dello stato di sicurezza e di allarme. La serializzazione, versionata, è definita in `core-engine`.
- `load()` è ripetibile. Dopo uno stato illeggibile restituisce `Unreadable` a ogni chiamata, anche in processi successivi, finché un commit non riesce: spostare o cancellare i dati illeggibili non li trasforma in `Empty`. `Empty` vale solo se non è mai esistito uno stato salvato (ENG-016).
- La configurazione dei dispositivi (dispositivi associati, profilo, monitoraggio abilitato) è del runtime. A ogni avvio il runtime invia un `Configure` per dispositivo e poi un `ConfigurationCompleted`, anche se non c'è nessun dispositivo associato. Se non riesce a leggere la configurazione non invia `ConfigurationCompleted`: un elenco illeggibile non è un elenco vuoto. Lo stato di sicurezza ne conserva una copia per la valutazione.
- `RecoveryGap` lo fornisce il runtime con la causa della terminazione precedente, se nota (RFC-005 §10).
- `DeliveryOutcome` non porta l'istante: la `DeliveryReceipt` la costruisce l'engine con `observedAt = clock.now()`.
- `execute` non sospende per la durata di un allarme continuo: se lo facesse, l'`ALERT_STOP` della stessa corsia non partirebbe mai e una presa visione non fermerebbe il suono. L'interruzione successiva arriva da `updates` (ENG-015).

## 4. Ciclo di elaborazione

```kotlin
sealed interface EngineInput {
    data class FromAdapter(val event: AdapterEvent) : EngineInput
    data class FromPlatform(val event: PlatformEvent) : EngineInput
    data class Configure(
        val deviceId: DeviceId,
        val profile: DeviceProfile?,
        val monitoringEnabled: Boolean,
        val firmwareSupported: Boolean,
        val riskReviewConfirmed: Boolean
    ) : EngineInput
    /** Inviato dopo il `Configure` di tutti i dispositivi associati, a ogni avvio. */
    data object ConfigurationCompleted : EngineInput
    data class User(val action: AlarmUserAction) : EngineInput
    data object Tick : EngineInput
    // Interno: generato dall'engine, non inviato dall'host.
    data class Receipt(val receipt: DeliveryReceipt) : EngineInput
}

enum class EnginePhase { STARTING, RUNNING, CLOSED }

class OpenNestEngine(
    scope: CoroutineScope,            // dell'host; ospita coda ed effetti
    clock: MonotonicClock,
    wallClock: WallClock,
    scheduler: DeadlineScheduler,
    store: StateStore,
    delivery: AlertDelivery,
    safetyPolicy: SafetyPolicy,
    alarmPolicy: AlarmPolicyConfig,   // validata alla costruzione (RFC-004 §14)
    storeTimeouts: StoreTimeouts,     // §4.4
    deliveryTimeoutMs: Long           // §4.2
) {
    /** Thread-safe, non blocca; clock e accodamento sotto lo stesso lock. Ammesso anche prima di start. */
    fun submit(input: EngineInput)
    val snapshot: StateFlow<EngineSnapshot>
    /** Carica lo stato, esegue il ripristino (§5) e ritorna dopo il commit di ripristino. */
    suspend fun start(previous: RecoveryGap?)
    /** Smette di accettare input, attende l'input in corso e cancella gli effetti in volo. */
    suspend fun close()
}
```

### 4.1 Ordine per input

Per ogni input estratto dalla coda (ENG-011):

1. `now = clock.now()`, `wallClockMs = wallClock.nowMs()`: gli stessi valori valgono per tutte le chiamate di questo input.
2. **Scadenza superata.** Se l'input non è un `Tick` e la scadenza pianificata è ≤ `receivedAt` dell'input, l'engine esegue prima un ciclo completo per un `Tick`, con commit ed effetti, e poi l'input. Si confronta `receivedAt`, non `now`: un input arrivato prima della scadenza ma estratto dopo non deve subire una transizione che, al suo arrivo, non era ancora dovuta. Senza questa regola, una riconnessione arrivata dopo un `Tick` mancato cancellerebbe la transizione `LINK_LOST_WITH_POSITIVE_HISTORY` e la sua traccia (R1-08 della revisione).
3. **Controlli dell'engine** su `Configure`:
   - disattivazione o rimozione senza `riskReviewConfirmed` con incidenti non risolti del dispositivo → rifiuto `RISK_REVIEW_REQUIRED`, solo audit. Il reducer di sicurezza controlla le sessioni, l'engine gli incidenti;
   - con una perdita di stato aperta, il primo `Configure` di ogni dispositivo porta `stateLost = true` (§5).
4. **Sicurezza:** una chiamata a `reduceSafety` con l'input instradato:

   | Input dell'engine | `SafetyInput` |
   |---|---|
   | `FromAdapter`, `FromPlatform` | `Adapter`, `Platform` con `receivedAt` |
   | `Configure` | `Configure` con `receivedAt` e `stateLost` |
   | `User(ConfirmPhysicalCheck)` | `Attestation` |
   | `User` (altre azioni), `Receipt`, `ConfigurationCompleted`, `Tick` | `Tick` |

   Se l'esito è `CLOCK_VIOLATION`, l'engine salva solo l'audit, registra un fault diagnostico e non chiama `reduceAlarm`.
5. **Allarme:** chiamate a `reduceAlarm` in quest'ordine, tutte con gli stessi `now` e `wallClockMs`:
   1. `RuntimeRecovered`, solo nel ciclo di ripristino;
   2. `UserAction` o `DeliveryResult`, se l'input li contiene;
   3. `PlatformChanged`, se l'input è un `ConditionsChanged`. Un `MotionChanged` (contesto di viaggio) va solo a `reduceSafety`: all'allarme arriva tramite le valutazioni cambiate;
   4. `DeviceRemoved` per ogni dispositivo rimosso;
   5. `AssessmentChanged` per ogni valutazione cambiata, in ordine di `DeviceId`, ciascuna con i `SessionEvent` del proprio dispositivo;
   6. `Tick`, sempre per ultimo.

   Vale il `nextDeadlineAt` dell'ultima chiamata.
6. **Commit** atomico dello snapshot completo: stato di sicurezza, stato di allarme, `AuditEnvelope` dell'input.
7. **Scadenza:** `scheduleAt` della minima tra `nextEvaluationAt` e `nextDeadlineAt`, con l'urgenza maggiore tra le due. Ogni reducer restituisce `CRITICAL_WINDOW` se ha almeno un candidato critico pendente, anche successivo al minimo (RFC-003 §11, RFC-004 §8). `cancel()` se non ce n'è nessuna. `onDeadline` invia `submit(Tick)`.
8. **Effetti** (§4.2).
9. Pubblicazione dello snapshot.

### 4.2 Esecuzione degli effetti

- L'engine tiene in memoria l'insieme `inFlight` delle chiavi in esecuzione; non si persiste. Una chiave resta in `inFlight` dall'inizio di `execute` fino al commit della sua ricevuta, così la voce, ancora `QUEUED` nello stato salvato, non si riesegue nel frattempo. La corsia passa alla voce successiva appena `execute` ritorna.
- Una **corsia** è la coppia (incidente oppure sessione, canale). In ogni corsia le voci `QUEUED` si eseguono una alla volta, nell'ordine di inserimento nell'outbox. In corsie diverse si eseguono in parallelo. Così un `ALERT_STOP` non sorpassa l'`ALERT` che deve fermare (R1-10, R2-07 della revisione).
- Prima di eseguire una voce l'engine verifica che non sia obsoleta rispetto allo stato salvato più recente (RFC-004 §10) e che non sia già in `inFlight`.
- L'esito di `AlertDelivery.execute` diventa una `DeliveryReceipt` con `observedAt = clock.now()`, inviata come input `Receipt`. Lo stesso vale per ogni `DeliveryUpdate`, che l'engine raccoglie da `updates` dall'avvio alla chiusura.
- Un'eccezione diversa dalla cancellazione produce un esito `UNKNOWN` con `failureCode = "exception:<tipo>"`.
- Una cancellazione (per esempio con `close()`) non produce ricevuta: la voce resta `QUEUED` e si riesegue al prossimo avvio con la stessa chiave.
- **`execute` che non risponde (ENG-018).** Oltre `deliveryTimeoutMs` l'engine registra `UNKNOWN` con `failureCode = "timeout"` e la corsia passa alla voce successiva, compreso un `ALERT_STOP`. Per l'ultimo `ALERT` continuo di un incidente critico `UNKNOWN` attiva già la riemissione (RFC-004 §8).
  - La chiamata scaduta non si annulla subito: un allarme lento a partire deve comunque suonare. Si annulla quando sta per partire la voce successiva della corsia. Se si conclude prima, il suo esito vale come uno successivo (ENG-015).
  - Una chiamata può ignorare la cancellazione e avere effetto in ritardo. Per questo `AlertDelivery` ignora un intento con `intentSeq` minore dell'ultimo ricevuto per lo stesso incidente e canale: un vecchio `ALERT` non riparte dopo lo stop, e un vecchio `ALERT_STOP` non zittisce un allarme nuovo.
  - Il valore di partenza è 5 secondi, da confermare con misure su telefoni reali (RFC-006 §8). Deve superare con margine il tempo normale di avvio di un suono.
- Lo stato di una voce si ricontrolla all'avvio effettivo. Una voce che il commit in corso rende obsoleta non parte più.
- Gli effetti sono asincroni e non bloccano la coda: un effetto lento non ritarda la valutazione dell'input successivo.

### 4.3 Vincolo d'ordine dell'host

Quando una connessione si stabilisce, il runtime invia `LinkChanged(CONNECTED)` con `submit` **prima** di iniziare a raccogliere il flusso `attach` dell'adattatore (RFC-002 §7.1, RFC-005 AND-014). Poiché `submit` è atomico e la coda è FIFO, l'evento di connessione è elaborato prima delle osservazioni di quella connessione. Altrimenti le prime osservazioni risulterebbero storiche (RFC-003 §5.1) e la sessione potrebbe non partire per tutto il viaggio.

Allo stesso modo, quando l'utente disattiva o rimuove un dispositivo, il runtime invia il `Configure` e ne attende l'elaborazione **prima** di chiudere i collegamenti con `LinkChanged(DISCONNECTED, REQUESTED)` (RFC-005 §11). Altrimenti la disconnessione arriverebbe con la sessione ancora aperta e produrrebbe R5 e poi R6.

### 4.4 Commit fallito

Se `commit` lancia un'eccezione:

- lo stato calcolato resta in memoria come base degli input successivi;
- gli allarmi locali (`LOCAL_AUDIO`, `VIBRATION`, `SYSTEM_NOTIFICATION`, `IN_APP`) si eseguono comunque dallo stato in memoria; nessun invio remoto;
- lo snapshot pubblica lo stato in memoria con `persistenceDegraded = true`, e l'interfaccia dichiara il monitoraggio compromesso;
- a ogni input successivo l'engine ritenta il commit completo; le ricevute degli intenti eseguiti nel frattempo restano nello stato e si salvano con il primo commit riuscito;
- dopo un commit riuscito `persistenceDegraded` torna falso.

**Commit che non risponde (ENG-017).** Senza un limite, un `commit` che non ritorna fermerebbe ogni valutazione successiva, senza nemmeno dichiararlo. Quindi:

- oltre `commitMs` il commit vale come fallito: si applicano le regole qui sopra, compresi gli allarmi locali;
- l'engine lo annulla, ma il commit può concludersi in ritardo, e non si sa se è riuscito. Finché non è terminato non ne parte un altro: lo stato più vecchio non può sovrascrivere quello più recente;
- dopo un commit scaduto il successivo parte solo passati `commitRetryMs`. È un'eccezione alla regola del ritentativo a ogni input: altrimenti ogni input attenderebbe di nuovo `commitMs` e la coda si allungherebbe. Allo scadere l'engine ritenta anche senza altri input;
- anche ogni tentativo di `load()` ha un limite, `loadMs`: scaduto, vale come un'eccezione (§5).

```kotlin
data class StoreTimeouts(
    val commitMs: Long = 2_000,
    val loadMs: Long = 5_000,        // per ogni tentativo
    val commitRetryMs: Long = 10_000
)
```

I valori sono di partenza e vanno confermati con misure su telefoni reali (RFC-006 §8). Nel caso peggiore `commitMs` si somma alla latenza del primo allarme.

Lo store non blocca il thread di chi lo chiama e rispetta la cancellazione. Se la ignora, la valutazione prosegue ma non si salva più nulla fino al suo termine, e `close()` lo attende.

Se il processo termina prima di un commit riuscito, gli input non salvati sono persi: il rischio è dichiarato come H-24.

## 5. Ripristino

`start(previous)` ritorna solo dopo il commit di ripristino. Gli input inviati prima o durante l'avvio restano in coda e si elaborano dopo, nell'ordine di accettazione.

1. `load()`.
2. **`Empty`:** stato vuoto, commit iniziale.
3. **`Loaded`:** ciclo di ripristino, con un unico commit:
   1. `SafetyInput.ProcessRecovered(gap = previous ?: RecoveryGap(UNKNOWN, null), lastCommitAt, receivedAt = now)`;
   2. `AlarmInput.RuntimeRecovered(gap)`, prima degli `AssessmentChanged` prodotti dal ripristino;
   3. il resto della sequenza di §4.1.

   Dopo il commit si eseguono le voci `QUEUED` non obsolete. Il riarmo ha già reso obsolete le voci di revisioni precedenti (RFC-004 §10).
4. **`Unreadable`:** il file illeggibile si conserva (`diagnosticRef`) e non si sovrascrive. L'engine riparte da uno stato vuoto, registra la perdita nell'audit e pubblica `stateLost = true`. Il primo `Configure` di ogni dispositivo dopo la perdita porta `stateLost = true`, e il reducer di sicurezza apre una sessione presunta per ogni dispositivo abilitato, qualunque sia la classe (RFC-003 §10.4, H-30).

   **Durata della perdita (ENG-016).** `stateLost` si salva in `PersistedState`, già dal primo commit, e si ricarica con `Loaded`. Senza questo campo, un processo terminato dopo il commit dello stato vuoto e prima di tutti i `Configure` farebbe dimenticare la perdita, e un incidente critico perso resterebbe senza sessione presunta.
   - «Primo» `Configure` significa che il dispositivo non è ancora nello stato di sicurezza: vale anche tra processi diversi. Un `Configure` rifiutato non conta.
   - La perdita termina con `ConfigurationCompleted`, nello stesso commit di quell'input. Se in questo processo il primo `Configure` di un dispositivo è stato rifiutato e non ne è seguito uno accettato, la perdita resta aperta. Il runtime invia di nuovo `ConfigurationCompleted` dopo aver corretto la configurazione, oppure al prossimo avvio.
   - **`load()` che lancia un'eccezione o scade.** Dopo i ritentativi l'engine riparte come con `Unreadable`, ma non esegue commit per tutto il processo (eccezione a ENG-013): i dati potrebbero essere validi e non si sovrascrivono. Restano `persistenceDegraded = true` e `stateLost = true`, che `ConfigurationCompleted` non chiude. Se il processo termina, ciò che è accaduto nel frattempo è perso (H-24) e il successivo riparte dallo stato salvato in precedenza.
   - Le sessioni presunte già aperte non si chiudono con la perdita: seguono le regole normali.
   - Se il runtime non invia mai `ConfigurationCompleted`, l'esito è prudente: la perdita resta dichiarata, e un dispositivo associato in seguito parte con una sessione presunta (possibile falso allarme, non mancato).
5. Solo dopo questo commit l'engine passa a `RUNNING`.

## 6. Snapshot e audit

```kotlin
data class EngineSnapshot(
    val phase: EnginePhase,
    val assessments: Map<DeviceId, SafetyAssessment>,
    val sessions: Map<DeviceId, MonitoringSession>,
    val openIncidents: List<AlarmIncident>,       // non RESOLVED, per livello decrescente e poi IncidentId
    val persistenceDegraded: Boolean,
    val stateLost: Boolean,
    val lastCommitAt: MonotonicInstant?
)

data class AuditEnvelope(
    val processId: String,
    val boot: BootSessionId,
    val at: MonotonicInstant,
    val wallClockMs: Long,
    val appVersion: String,
    val inputKind: String,
    val safety: List<SafetyAuditRecord>,
    val alarm: List<AlarmAuditRecord>
)
```

- Durante `STARTING` l'interfaccia mostra «avvio in corso», mai uno stato rassicurante: lo snapshot iniziale senza incidenti non significa «nessun rischio» (OBS-006).
- La prontezza Android (RFC-005 §6) è calcolata dal runtime e affiancata allo snapshot nell'interfaccia. Non entra nello stato del Core, salvo che come `PlatformCondition`.
- Il registro completo degli input (journal) è facoltativo e serve a diagnostica e replay. L'audit è obbligatorio.

## 7. Concorrenza

- Un solo consumatore della coda, per esempio una coroutine con canale illimitato nello `scope` dell'host. Reducer ed effetti non condividono stato mutabile.
- `submit` è thread-safe: legge il clock e accoda sotto lo stesso lock, così l'ordine della coda coincide con l'ordine di `receivedAt` (ENG-002).
- Gli effetti girano nello stesso `scope`, serializzati per corsia (§4.2).
- `close()` porta lo snapshot a `CLOSED`; gli input successivi sono ignorati e registrati.

## 8. Test di accettazione

| ID | Scenario | Aspettativa |
|---|---|---|
| ENG-T01 | Crash dopo il commit e prima dell'effetto | Al ripristino le voci non obsolete si eseguono con la stessa chiave; quelle di una revisione precedente al riarmo no |
| ENG-T02 | Crash prima del commit | Nessun effetto eseguito per quell'input |
| ENG-T03 | Commit fallito con incidente `CRITICAL` | Allarme locale eseguito; nessun remoto; `persistenceDegraded = true` |
| ENG-T04 | Scadenze di sicurezza e di allarme diverse; una scadenza `NORMAL` precede una `CRITICAL_WINDOW` | *Aspettativa precisata:* pianificata solo la minima, con urgenza `CRITICAL_WINDOW` se un candidato critico è pendente; il `Tick` aggiorna entrambe |
| ENG-T05 | Input inviati da più thread | Ordine della coda uguale all'ordine di `receivedAt`; `receivedAt ≤ now` |
| ENG-T06 | `ConfirmPhysicalCheck` | Un solo commit con sessione chiusa (se ammesso) e incidenti risolti |
| ENG-T07 | Avvio con stato persistito e input inviati prima di `start` | `ProcessRecovered` e `RuntimeRecovered` in un unico commit, prima di quegli input |
| ENG-T08 | Stessa sequenza di input con `MonotonicClock` e `WallClock` virtuali | Stati persistiti identici (determinismo, replay) |
| ENG-T09 | Snapshot durante l'elaborazione | Lo snapshot riflette solo stato salvato, salvo `persistenceDegraded` |
| ENG-T10 | Schema persistito illeggibile | *Aspettativa cambiata:* ripartenza esplicita, file conservato, `stateLost = true`; i `Configure` aprono sessioni presunte (prima: solo `RECOVERY_GAP`) |
| ENG-T11 | Host che invia `LinkChanged(CONNECTED)` dopo la prima osservazione | Osservazione storica; il test documenta il vincolo di §4.3. Con l'ordine corretto l'osservazione è corrente |
| ENG-T12 | Scadenza di R6 superata senza `Tick`, poi `LinkChanged(CONNECTED)` ricevuto dopo la scadenza | Prima un ciclo `Tick` con R6 e `POSSIBLE_SEPARATION`, poi la connessione |
| ENG-T13 | `ALERT` e `ALERT_STOP` nella stessa corsia; voce obsoleta in coda | Esecuzione nell'ordine dell'outbox; la voce obsoleta non si esegue |
| ENG-T14 | Dopo `Unreadable`, due `Configure` dello stesso dispositivo; un primo `Configure` rifiutato | Solo il primo accettato apre una sessione presunta; con un rifiuto in sospeso `ConfigurationCompleted` non chiude la perdita |
| ENG-T15 | Commit fallito, poi riuscito | Stato in memoria conservato; commit completo ritentato al primo input; ricevute intermedie salvate; `persistenceDegraded` torna falso |
| ENG-T16 | `ConfirmPhysicalCheck` con collegamento perso e `MONITORING_DEGRADED` aperto | L'incidente si risolve con `USER_ATTESTATION`, non con `EVIDENCE` |
| ENG-T17 | `execute` lancia un'eccezione; `close()` durante un effetto | Ricevuta `UNKNOWN` con `exception:`; nessuna ricevuta e voce `QUEUED`, rieseguita al prossimo avvio |
| ENG-T18 | Disattivazione senza `riskReviewConfirmed`, senza sessione, con un incidente non risolto | Rifiutata `RISK_REVIEW_REQUIRED` dall'engine |
| ENG-T19 | Policy di allarme senza step `CRITICAL` visivo e sonoro a ritardo 0 | Costruzione dell'engine rifiutata (RFC-004 §14) |
| ENG-T20 | `LinkChanged(CONNECTED)` ricevuto prima della scadenza di R6 ed estratto dalla coda dopo | Nessun `Tick` di recupero; nessun R6 né `POSSIBLE_SEPARATION` |
| ENG-T21 | `ALERT` audio continuo accettato da `execute`, poi `DeliveryUpdate` con `FAILED`; `ALERT_STOP` nella stessa corsia mentre l'audio suona | Ricevuta `FAILED` elaborata e riemissione pianificata (RFC-004 §8); l'`ALERT_STOP` parte subito dopo il ritorno di `execute` |
| ENG-T22 | `execute` ritorna, la ricevuta è in coda e un altro input fa ripartire gli effetti | La voce non si riesegue finché la ricevuta non è salvata |
| ENG-T23 | Disattivazione con sessione e `riskReviewConfirmed`, seguita dalla chiusura dei collegamenti | Sessione chiusa prima della disconnessione; nessun R5 né R6 |
| ENG-T24 | Dopo `Unreadable`, crash con il primo commit fallito, prima del primo `Configure`, oppure tra i `Configure` di due dispositivi | Al riavvio `stateLost = true`; sessione presunta per ogni dispositivo non ancora configurato, nessuna riapertura per gli altri |
| ENG-T25 | `ConfigurationCompleted` salvato, oppure con commit fallito e crash; poi un dispositivo nuovo | Salvato: perdita chiusa, sessioni presunte invariate, nessuna sessione presunta per il dispositivo nuovo. Non salvato: perdita ancora aperta |
| ENG-T26 | Commit che non ritorna mai durante l'apertura di un incidente `CRITICAL` | Oltre `commitMs` allarme locale eseguito, nessun remoto, `persistenceDegraded = true`; gli input successivi non attendono; dopo `commitRetryMs` nuovo commit completo, anche senza input |
| ENG-T27 | Commit scaduto che si conclude in ritardo, dopo altri input | Nessun commit parte mentre è in corso; l'ultimo stato salvato è il più recente |
| ENG-T28 | `load()` che non ritorna mai, oppure solo la prima volta | Avvio degradato con `stateLost = true` e nessun commit, allarmi locali attivi; nel secondo caso ripristino normale |
| ENG-T29 | `execute` di un `ALERT` continuo che non ritorna mai; poi riemissione, oppure attestazione | Ricevuta `UNKNOWN` con `timeout`; la riemissione parte sulla corsia liberata; l'`ALERT_STOP` si esegue e la chiamata scaduta è annullata |
| ENG-T30 | `execute` che ritorna dopo il limite; `execute` che ignora la cancellazione | Esito in ritardo registrato dopo `UNKNOWN`; la corsia prosegue e nessuna chiave è rieseguita |

## 9. Decisioni proposte

1. Un modulo `core-engine` con le porte di §3, condiviso da app, simulatore e test.
2. Commit prima degli effetti; effetti solo dall'outbox, in serie per corsia.
3. Una sola scadenza pianificata, derivata dai reducer, con urgenza; `Tick` di recupero prima di un input se la scadenza è passata.
4. Ordine canonico delle chiamate ai reducer per ogni input.
5. In caso di guasto della persistenza prevale l'allarme locale; con stato illeggibile, sessioni presunte.

## Riferimenti

- RFC-003 §2, §5, §10, §11, §12; RFC-004 §8…§10, §13, §14; RFC-005 §8…§10.

## Cronologia

| Versione | Data | Modifiche |
|---|---|---|
| 0.1 | 2026-12-21 | Prima bozza: colma l'assenza, nelle RFC 0.1, di un contratto di orchestrazione tra reducer, persistenza ed effetti. Include i rilievi della revisione indipendente: `LoadResult`, `PersistedState` unica fonte, `StateCommit` come snapshot completo, `RecoveryGap` e `TerminationCause` in core-api, `DeliveryOutcome`; `DeadlineScheduler` con urgenza e callback; costruttore con `CoroutineScope`, `submit` atomico e ammesso prima di `start`, `close()`, `EnginePhase`; ordine canonico per input con `Tick` di recupero; controllo degli incidenti per la disattivazione; esecuzione degli effetti per corsia; commit fallito con ritentativo; stato illeggibile con sessioni presunte; `AuditEnvelope`; requisiti ENG-011…014; ENG-T10 cambiato; test ENG-T12…T19. Seconda verifica: `AlertDelivery.updates` e ENG-015; `Tick` di recupero confrontato con `receivedAt`; urgenza maggiore tra i reducer; chiave in `inFlight` fino al commit della ricevuta; ordine dell'host alla disattivazione; `ProcessRecovered` con `receivedAt`; ENG-T04 e ENG-T12 precisati, ENG-T20…T23. |
| 0.1 | 2026-12-22 | Decisioni del curatore confermate; `MotionChanged` instradato solo a `reduceSafety` (D-01). Stato `Accepted`. |
| 0.2 | 2026-12-23 | Perdita di stato persistente: `stateLost` in `PersistedState`, input `ConfigurationCompleted`, ENG-016, contratto di `load()`, ENG-T14 precisato, ENG-T24 e ENG-T25. Nella 0.1 un crash prima del primo `Configure` la faceva dimenticare. Sessione presunta per ogni dispositivo abilitato. Approvata dal curatore. |
| 0.3 | 2026-12-23 | Limiti di tempo dello store, chiesti dal curatore: ENG-017, `StoreTimeouts`, ENG-T26…T28 (§4.4). Approvata dal curatore; valori da confermare con misure. |
| 0.4 | 2026-12-23 | Limite di tempo di `execute`: ENG-018, `deliveryTimeoutMs`, regola su `intentSeq` per `AlertDelivery`, ENG-T29 e ENG-T30 (§4.2). Chiude la questione aperta della 0.3. Approvata dal curatore; valore da confermare con misure. |
