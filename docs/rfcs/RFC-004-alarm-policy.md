# OpenNest RFC-004: Alarm Policy & Escalation

**Stato:** Draft 0.3 (2026-12-23), revisione della 0.2 `Accepted`
**Progetto:** Nido / OpenNest
**Data:** 2026-12-21
**Dipende da:** RFC-001, RFC-002, RFC-003
**Ambito:** famiglie di rischio, livelli, ciclo di vita degli incidenti, azioni utente, escalation, emissione degli intenti, consegna, idempotenza, ripristino.

> Specifica di progettazione e test, non validazione di un sistema antiabbandono. Tempi e livelli non sono soglie validate. Prima di qualsiasi uso reale servono analisi dei rischi, prove su hardware e telefoni e verifica normativa (RFC-006).

## 1. Scopo

La valutazione (RFC-003) dice **che cosa sappiamo**; la policy di allarme decide **quale risposta richiedere**; la consegna prova a **eseguirla**. Allarme richiesto, accettato dalla piattaforma, percepito, preso in visione e risolto sono cinque fatti diversi.

```text
SafetyAssessment + SessionEvent + condizioni del percorso d'avviso
    -> reduceAlarm (puro)
    -> AlarmIntent (+ nextDeadlineAt)
    -> AlarmOutbox (persistente, commit atomico con gli incidenti)
    -> Consegna di piattaforma (RFC-005)
    -> DeliveryReceipt -> reduceAlarm
```

### Requisiti

| ID | Requisito |
|---|---|
| ALM-001 | Separare rischio, stato dell'incidente e stato della consegna. |
| ALM-002 | Una presa visione non risolve il rischio. |
| ALM-003 | Disconnessione, riconnessione o riavvio non risolvono mai un incidente `CRITICAL` o `EMERGENCY`. |
| ALM-004 | Gli incidenti `CRITICAL` ed `EMERGENCY` non accettano snooze; nella serie 0.x nessun incidente lo accetta (§7). |
| ALM-005 | Deduplicare per incidente, emissione, canale e destinatario senza perdere nuove evidenze o aumenti di livello (§10). |
| ALM-006 | La consegna è best-effort: nessuno stato di consegna riuscita senza una prova. |
| ALM-007 | Gli allarmi locali non dipendono da Internet o da un account. |
| ALM-008 | Contatti remoti solo opzionali, con consenso esplicito e verifica preventiva; fuori dalla serie 0.x. |
| ALM-009 | L'utente deve capire perché l'allarme è partito e che cosa verificare. |
| ALM-010 | Un canale di avviso bloccato rende il monitoraggio compromesso e lo dichiara. |
| ALM-011 | Un rischio che si ripresenta dopo una risoluzione apre un nuovo incidente. |
| ALM-012 | Le scadenze non sono garanzie temporali della piattaforma; si rivalutano con il `now` effettivo. |
| ALM-013 | L'avvio di una sessione produce una conferma percepibile di attivazione (Allegato A, RFC-006 §3). |
| ALM-014 | Un allarme `CRITICAL` usa almeno un segnale visivo più uno acustico o aptico. |
| ALM-015 | L'attestazione dell'utente è un'azione distinta dalla presa visione, registrata come tale e mai implicita. |
| ALM-016 | Ogni incidente `ACTIVE` di livello ≥ `CRITICAL` senza presa visione valida ha un allarme sonoro o aptico continuo richiesto nella revisione d'azione corrente: ogni riarmo lo richiede di nuovo (§8, §10). |
| ALM-017 | Audio e vibrazione sono risorse condivise: fermare l'allarme di un incidente non zittisce quello di un altro (§8). |
| ALM-018 | L'attestazione vale per dispositivo e risolve tutti i suoi incidenti delle famiglie ammesse, qualunque sia la sessione (§7). |
| ALM-019 | Fuori sessione si aprono solo incidenti di dispositivo `HARDWARE_ALARM` e `DEVICE_BATTERY_LOW`, e l'incidente di telefono `ALERT_PATH_COMPROMISED` per una ricevuta `BLOCKED` o `FAILED`; con monitoraggio disabilitato o classe `RESEARCH_ONLY`, fuori sessione non si apre nessun incidente di dispositivo (§4). |
| ALM-020 | Un allarme sonoro o aptico continuo interrotto, bloccato o con esito incerto si richiede di nuovo finché l'incidente è `ACTIVE` ≥ `CRITICAL` senza presa visione valida (§8). |
| ALM-021 | In una revisione d'azione l'intensità di un canale continuo non scende (§8). |
| ALM-022 | Una perdita del collegamento in viaggio (`LINK_LOST_IN_TRANSIT`) apre solo `MONITORING_DEGRADED` `WARNING`; alla fine del viaggio si apre `POSSIBLE_SEPARATION` `CRITICAL` senza altro ritardo (§4, D-01). |

## 2. Vocabolario

| Entità | Responsabilità |
|---|---|
| `RiskFamily` | Tipo di rischio che identifica un incidente |
| `AlarmIncident` | Un episodio identificabile, con livello e ciclo di vita |
| `AlarmLevel` | Severità della risposta richiesta |
| `IncidentLifecycle` | A che punto è l'incidente |
| `EscalationStep` | Azione condizionata a una scadenza |
| `AlarmIntent` | Comando idempotente da eseguire su un canale |
| `DeliveryReceipt` | Risultato osservabile di un tentativo |
| `AlarmUserAction` | Presa visione, attestazione |

`EMERGENCY` è una severità applicativa: non è una diagnosi e non autorizza a contattare i servizi di emergenza.

## 3. Famiglie di rischio e livelli

```kotlin
enum class RiskFamily {
    CONFIRMED_SEPARATION,     // riservato: nessuna fonte nella serie 0.x
    POSSIBLE_SEPARATION,
    HARDWARE_ALARM,
    MONITORING_DEGRADED,
    DEVICE_BATTERY_LOW,
    ALERT_PATH_COMPROMISED
}

enum class AlarmLevel { INFO, WARNING, CRITICAL, EMERGENCY }
```

| Livello | Risposta |
|---|---|
| `INFO` | Interfaccia e log, senza disturbo; conferma di avvio sessione |
| `WARNING` | Notifica persistente con indicazione correttiva, senza ripetizioni |
| `CRITICAL` | Allarme locale urgente: notifica ad alta priorità, suono con uso «allarme» e vibrazione continui fino a presa visione, a `RESOLUTION_PENDING` o a risoluzione |
| `EMERGENCY` | Escalation aggiuntiva: nella serie 0.x solo locale, a intensità massima consentita; in futuro canali remoti opzionali |

## 4. Classificazione

Un incidente si apre quando una valutazione del dispositivo soddisfa il motivo scatenante della famiglia e non esiste già un incidente non risolto con la stessa identità (§5). «Motivo principale» è `SafetyAssessment.primaryReason` (RFC-003 §8.1).

| Famiglia | Motivo scatenante | Sessione | Livello all'apertura |
|---|---|---|---|
| `CONFIRMED_SEPARATION` | Motivo principale `SEPARATION_CONFIRMED` | Richiesta | `CRITICAL` |
| `POSSIBLE_SEPARATION` | Motivo principale `LINK_LOST_WITH_POSITIVE_HISTORY` | Richiesta | `CRITICAL` |
| `HARDWARE_ALARM` | `localAlarm = ACTIVE_CURRENT`, allarme hardware non attestato (§7), motivo principale diverso da `MONITORING_DISABLED` e classe diversa da `RESEARCH_ONLY` | Non richiesta | `CRITICAL` |
| `MONITORING_DEGRADED` | Stato `ATTENTION_REQUIRED` con motivo principale tra `RADIO_OFF`, `PERMISSION_MISSING`, `SENSOR_STATE_UNKNOWN`, `OBSERVATION_STALE`, `DEVICE_FAULT`, `NEGATIVE_EVIDENCE_UNVERIFIED`, `FIRMWARE_UNSUPPORTED`, `PROFILE_RESEARCH_ONLY`, `LINK_LOST_IN_TRANSIT`, e nessun incidente `ACTIVE` ≥ `CRITICAL` dello stesso dispositivo | Richiesta | `WARNING` |
| `DEVICE_BATTERY_LOW` | `BATTERY_LOW` tra i motivi, motivo principale diverso da `MONITORING_DISABLED` e classe diversa da `RESEARCH_ONLY` | Non richiesta | `WARNING` |
| `ALERT_PATH_COMPROMISED` | A livello di telefono: condizione del percorso d'avviso presente (`ALERT_PERMISSION_MISSING`, `ALERT_CHANNEL_BLOCKED`, `BACKGROUND_EXECUTION_RESTRICTED`) con almeno un dispositivo in sessione; oppure ricevuta `BLOCKED` o `FAILED` per un intento di un incidente di un'altra famiglia o per un `SESSION_CONFIRMATION` | — | `WARNING` |

**`POSSIBLE_SEPARATION` è `CRITICAL` per SAF-007.** Il collegamento perso durante una sessione con presenza ha due letture plausibili: il telefono si è allontanato (possibile abbandono) oppure il monitoraggio si è interrotto con il bambino a bordo. Entrambe sono pericolose. La grazia sul collegamento è già applicata dalla valutazione (R5 → R6), quindi qui non si aggiunge altro ritardo. Il testo non dice mai «abbandono» e dipende dalla classe, perché una clip chiusa non prova la presenza: per esempio «Il telefono non rileva più il seggiolino, che risultava occupato. Verifica subito il bambino.» con un cuscino, «Il telefono non rileva più la clip del seggiolino, che risultava chiusa. Verifica subito il bambino.» con una clip.

**Perdita del collegamento in viaggio (D-01).** Se telefono e seggiolino viaggiavano insieme in un veicolo in movimento quando il collegamento è caduto (RFC-003 §5.5) e il viaggio continua, la lettura «il telefono si è allontanato dal seggiolino» non è plausibile: la valutazione dà `LINK_LOST_IN_TRANSIT` (RFC-003 §5.5, R5b) e si apre `MONITORING_DEGRADED` `WARNING`, senza suono continuo al volante. Il testo dipende dalla classe, per esempio «Il telefono non rileva più il seggiolino durante il viaggio. Controlla il bambino appena puoi fermarti. Se scendi senza che il seggiolino sia di nuovo rilevato, Nido proverà ad avvisarti con un allarme.» con un cuscino, e «la clip del seggiolino» al posto di «il seggiolino» con una clip. Alla prima interruzione (a piedi, contesto sconosciuto o non aggiornato, sosta oltre `vehicleStopToleranceMs`, ripristino del processo) la valutazione passa a R6 e si apre `POSSIBLE_SEPARATION` `CRITICAL`; il `WARNING` diventa `SUPERSEDED`. Senza una sorgente del contesto di viaggio vale il paragrafo precedente (ALM-022, H-34).

**Bluetooth spento o permesso revocato** durante una sessione producono prima `MONITORING_DEGRADED` (`WARNING`): per un tempo limitato una lettura innocua è plausibile, per esempio l'adulto ha spento il Bluetooth accanto al bambino. Dopo `localLossEscalationMs` la valutazione passa a R6 (RFC-003 §8.2) e si apre `POSSIBLE_SEPARATION` `CRITICAL`, con il motivo locale tra i secondari: il suono del telefono non dipende dal Bluetooth (H-03, D-08).

**Motivi transitori.** Una valutazione transitoria (motivo principale `LINK_INTERRUPTED` o `SYNC_PENDING`) non apre incidenti e non cambia il ciclo di vita di quelli esistenti.

**Fuori sessione** si aprono solo `HARDWARE_ALARM` e `DEVICE_BATTERY_LOW` tra gli incidenti di dispositivo (ALM-019); `ALERT_PATH_COMPROMISED`, che è del telefono, si apre anche fuori sessione per una ricevuta `BLOCKED` o `FAILED`. La perdita del collegamento, `RECOVERY_GAP` (R11) e `SENSOR_STATE_UNKNOWN` senza sessione (R12) sono stati dell'interfaccia e della prontezza (RFC-005 §6), non incidenti: altrimenti ogni fine viaggio, aggiornamento dell'app o riavvio notturno produrrebbe un avviso (H-15).

**Monitoraggio disabilitato o classe `RESEARCH_ONLY`.** Non si aprono `HARDWARE_ALARM` né `DEVICE_BATTERY_LOW`. Il dispositivo non è presentato come protezione (INV-007), e un allarme hardware di classe `RESEARCH_ONLY` non si potrebbe risolvere per evidenza (RFC-003 §4.2). Così una valutazione con `MONITORING_DISABLED` non apre e chiude incidenti a ogni cambiamento.

**Priorità.** Quando per un dispositivo si apre, o torna `ACTIVE`, un incidente `CRITICAL` di separazione o di allarme hardware, gli incidenti `MONITORING_DEGRADED` non risolti dello stesso dispositivo si chiudono come `SUPERSEDED`, con riferimento a quell'incidente. Nella stessa chiamata la sostituzione prevale sulla risoluzione per evidenza dello stesso `MONITORING_DEGRADED` (§13). `DEVICE_BATTERY_LOW` e `ALERT_PATH_COMPROMISED` restano indipendenti. Nella stessa riduzione gli intenti degli incidenti di livello più alto entrano per primi nell'outbox (§9).

Questa tabella è una **policy sperimentale**: la classificazione definitiva dipende da analisi dei rischi, prove e normativa. L'incertezza non si nasconde per ridurre i falsi allarmi.

## 5. Modello degli incidenti

```kotlin
@JvmInline value class IncidentId(val value: String)   // "<deviceId>:i<n>" oppure "phone:i<n>"

enum class IncidentLifecycle { ACTIVE, RESOLUTION_PENDING, RESOLVED }
enum class ResolutionKind { EVIDENCE, USER_ATTESTATION, SUPERSEDED, DEVICE_REMOVED, MONITORING_DISABLED }

data class Acknowledgement(val at: MonotonicInstant, val wallClockMs: Long)

/** Ultimo ALERT emesso su un canale e non ancora fermato. */
data class ActiveAlert(val intentSeq: Long, val intensity: AlertIntensity, val continuous: Boolean)

data class Resolution(
    val kind: ResolutionKind,
    val at: MonotonicInstant,
    val wallClockMs: Long,
    val evidenceIds: Set<EvidenceId>,
    val supersededBy: IncidentId?
)

data class AlarmIncident(
    val id: IncidentId,
    val deviceId: DeviceId?,                           // null solo per ALERT_PATH_COMPROMISED
    val sessionId: SessionId?,                         // sessione aperta all'apertura, se esiste
    val family: RiskFamily,
    val level: AlarmLevel,
    val lifecycle: IncidentLifecycle,
    val openedAt: MonotonicInstant,                    // solo audit
    val openedWallClockMs: Long,                       // solo visualizzazione
    val levelReachedAt: Map<AlarmLevel, MonotonicInstant>,
    val armedAt: MonotonicInstant,                     // apertura o ultimo riarmo
    val acknowledgement: Acknowledgement?,             // valida finché now < at + ackHoldMs
    val actionRevision: Long,                          // da 1; +1 a ogni riarmo
    val executedSteps: Set<String>,                    // per actionRevision corrente
    val intentSeq: Long,                               // ultima sequenza d'emissione usata
    val activeChannels: Map<DeliveryChannel, ActiveAlert>,   // canali con un ALERT non ancora fermato
    val retryAt: Map<DeliveryChannel, MonotonicInstant>,     // riemissione di un ALERT continuo (§8)
    val blockedChannels: Set<DeliveryChannel>,         // solo ALERT_PATH_COMPROMISED
    val triggerRecordId: RecordId?,                    // HARDWARE_ALARM: record LocalAlarm d'apertura
    val resolution: Resolution?,
    val reasons: Set<ReasonCode>,
    val evidenceIds: Set<EvidenceId>,
    val firstAssessmentRevision: Long,
    val latestAssessmentRevision: Long,
    val policyVersion: String
)
```

**Identità.** Per ogni identità esiste al massimo un incidente non risolto:

| Famiglie | Identità |
|---|---|
| Separazione, `MONITORING_DEGRADED` | (`deviceId`, `sessionId`, `family`) |
| `HARDWARE_ALARM`, `DEVICE_BATTERY_LOW` | (`deviceId`, `family`), qualunque sessione |
| `ALERT_PATH_COMPROMISED` | (`phone`, `family`): un solo incidente per telefono |

L'`IncidentId` è deterministico, con un contatore per dispositivo (o per telefono) da 1, ed è persistito **prima** di qualunque effetto. Una nuova valutazione che soddisfa la stessa famiglia aggiorna motivi, evidenze e revisione della valutazione con quelli dell'ultima valutazione corrispondente; non crea un altro incidente. Dopo `RESOLVED` il ripresentarsi del rischio apre un nuovo incidente (ALM-011). Nessun intervallo temporale fisso sopprime eventi distinti.

Lo stato `CLOSED` della bozza 0.1 è eliminato: l'archiviazione è una questione di retention (§10), non di comportamento.

## 6. Ciclo di vita

| Famiglia | `ACTIVE` → `RESOLUTION_PENDING` | → `RESOLVED` (`EVIDENCE`) | `RESOLUTION_PENDING` → `ACTIVE` |
|---|---|---|---|
| `POSSIBLE_SEPARATION`, `CONFIRMED_SEPARATION` | Valutazione della stessa sessione con motivo principale `OCCUPANCY_OBSERVED`, `RESTRAINT_CLOSED_ONLY` o `SESSION_END_PENDING` e `primaryCanReduceRisk = true` (telefono di nuovo presso il seggiolino, dato fresco e diretto, RFC-003 §4.2); oppure `Ended(SESSION_ENDED_RESTRAINT_OPEN)` della sessione | `Ended(SESSION_ENDED_EMPTY)` della sessione dell'incidente, da `ACTIVE` o da `RESOLUTION_PENDING` | Il motivo scatenante ricompare nella stessa sessione |
| `HARDWARE_ALARM` | `localAlarm = INACTIVE_CURRENT` con una sessione aperta | `localAlarm = INACTIVE_CURRENT` senza sessione aperta; da `RESOLUTION_PENDING`, anche `Ended(SESSION_ENDED_EMPTY)` | `localAlarm = ACTIVE_CURRENT` con lo stesso record d'apertura o uno nuovo |
| `MONITORING_DEGRADED` | — | Valutazione non transitoria del dispositivo con motivo principale fuori dai motivi scatenanti della famiglia, oppure fine della sessione | — |
| `DEVICE_BATTERY_LOW` | — | `BATTERY_LOW` assente dai motivi (nuovo `Battery(low = false)`) | — |
| `ALERT_PATH_COMPROMISED` | — | Nessuna condizione del percorso d'avviso presente e, per ogni canale in `blockedChannels`, una ricevuta `ACCEPTED_BY_PLATFORM` successiva; oppure nessuna condizione presente e nessun dispositivo in sessione | — |

In ogni stato non risolto valgono inoltre:

| Evento | Effetto | Famiglie |
|---|---|---|
| `ConfirmPhysicalCheck(deviceId)` | `RESOLVED` con `USER_ATTESTATION` (§7) | Separazione, `HARDWARE_ALARM`, `MONITORING_DEGRADED` del dispositivo, qualunque sessione |
| Apertura, o ritorno ad `ACTIVE`, di un `CRITICAL` di separazione o hardware per lo stesso dispositivo | `RESOLVED` con `SUPERSEDED` | `MONITORING_DEGRADED` |
| Valutazione con motivo principale `MONITORING_DISABLED` (disattivazione dopo la revisione del rischio, RFC-003 S1) | `RESOLVED` con `MONITORING_DISABLED` | Tutte, per il dispositivo |
| `DeviceRemoved(deviceId)` | `RESOLVED` con `DEVICE_REMOVED` | Tutte, per il dispositivo |

Regole:

- Riconnessione, riavvio e presa visione non portano mai un incidente critico in `RESOLVED` (ALM-003, INV-009). Con la riconnessione e una lettura positiva fresca il massimo è `RESOLUTION_PENDING`, perché il telefono è di nuovo presso il seggiolino. Un campione di connessione di un profilo con `connectSampleFresh = false`, o una lettura non diretta, non basta (`primaryCanReduceRisk = false`). L'incidente resta allora `ACTIVE`, con il suono, fino a un record che può ridurre il rischio, a una presa visione o a un'attestazione (H-09).
- Il passaggio diretto da `ACTIVE` a `RESOLVED` è ammesso: per esempio `SESSION_ENDED_EMPTY` mentre l'incidente è ancora `ACTIVE`.
- Per una clip, `OPEN` non prova che il bambino sia stato tolto: l'incidente resta `RESOLUTION_PENDING` finché l'utente non attesta la verifica. L'attestazione lo risolve anche dopo la chiusura della sessione (ALM-018).
- Il livello non scende mai in automatico finché l'incidente non è risolto; la presa visione non abbassa la severità.
- L'ingresso in `RESOLUTION_PENDING` ferma audio e vibrazione (§9): il telefono è presso il seggiolino e il dato è fresco. Un suono continuo fino all'attestazione spingerebbe ad attestare per abitudine (H-23). La notifica resta.
- Il ritorno da `RESOLUTION_PENDING` ad `ACTIVE` è sempre un **riarmo** (§8).
- La classe `RESEARCH_ONLY` limita solo l'**apertura** di `HARDWARE_ALARM` (§4). Un incidente già aperto torna `ACTIVE` anche se la classe è cambiata nel frattempo, per esempio dopo un aggiornamento del firmware. Con quella classe nessuna lettura riduce il rischio (RFC-003 §4.2): l'incidente si chiude solo con un'attestazione, con la disattivazione o la rimozione, oppure per evidenza se la classe torna idonea.

## 7. Azioni utente

```kotlin
sealed interface AlarmUserAction {
    data class Acknowledge(val incidentId: IncidentId) : AlarmUserAction
    data class ConfirmPhysicalCheck(val deviceId: DeviceId) : AlarmUserAction
    data class SnoozeWarning(val incidentId: IncidentId, val durationMs: Long) : AlarmUserAction   // riservato
}

enum class AlarmRejectReason { UNKNOWN_INCIDENT, ALREADY_RESOLVED, NOT_SUPPORTED, UNKNOWN_RECEIPT }
```

- **Acknowledge** (presa visione): ammessa su incidenti non risolti; altrimenti `UNKNOWN_INCIDENT` o `ALREADY_RESOLVED`. Registra istante e ora civile.
  - Su un incidente `ACTIVE` di livello ≥ `CRITICAL`:
    - emette `ALERT_STOP` su audio e vibrazione;
    - sospende fino a `at + ackHoldMs` gli step con `suspendedByAck` e il passaggio a `EMERGENCY`.
    - Allo scadere, se l'incidente è ancora `ACTIVE`, la presa visione scade (resta nella cronologia) e l'incidente si **riarma**.
  - Su un `WARNING` o in `RESOLUTION_PENDING` registra la presa visione senza altri effetti; la sua scadenza non riarma nulla.
  - Non risolve nulla e non abbassa il livello.
- **ConfirmPhysicalCheck** (attestazione): l'utente dichiara di aver controllato il veicolo con un'azione distinta e confermata in due passi, con testo esplicito come «Ho verificato: il bambino non è rimasto solo nel veicolo».
  - Risolve con `USER_ATTESTATION` tutti gli incidenti non risolti del dispositivo delle famiglie di separazione, `HARDWARE_ALARM` e `MONITORING_DEGRADED`, **qualunque sia il loro `sessionId`**. Restano esclusi `DEVICE_BATTERY_LOW` e `ALERT_PATH_COMPROMISED`.
  - Se l'allarme hardware del dispositivo è attivo (`localAlarm = ACTIVE_CURRENT`), lo segna come **attestato** (`localAlarmAttested`). Un allarme attestato non riapre `HARDWARE_ALARM` finché una valutazione non lo mostra non attivo (`localAlarm = INACTIVE_CURRENT`), che toglie la marcatura. Heartbeat, riletture e riconnessioni con l'allarme ancora attivo non contano: il motivo persiste, non è un nuovo evento.
  - L'engine elabora prima l'attestazione nel reducer di sicurezza, che chiude la sessione solo se non c'è un positivo corrente (RFC-003 §7.2). Poi l'azione nel reducer di allarme e infine le valutazioni cambiate, nello stesso commit (RFC-007, ENG-010).
  - L'attestazione è per dispositivo; l'interfaccia può inviarne una per ogni dispositivo dello stesso veicolo.
  - Il rischio residuo di un'attestazione falsa è H-23.
- **SnoozeWarning:** riservato, fuori dalla serie 0.x; rifiutato con `NOT_SUPPORTED`. Un `WARNING` non ha ripetizioni da sospendere.
- **RequestHelp** (richiesta manuale di aiuto ai contatti): riservata, fuori dalla serie 0.x.

## 8. Escalation

```kotlin
enum class DeliveryChannel { SYSTEM_NOTIFICATION, LOCAL_AUDIO, VIBRATION, IN_APP, REMOTE_MESSAGE }
enum class AlertIntensity { NORMAL, HIGH, MAX }

data class EscalationStep(
    val stepId: String,
    val minimumLevel: AlarmLevel,
    val families: Set<RiskFamily>?,     // null = tutte
    val afterMs: Long,                  // da max(levelReachedAt[minimumLevel], armedAt)
    val channels: Set<DeliveryChannel>,
    val intensity: AlertIntensity,
    val suspendedByAck: Boolean
)
```

Uno step si esegue al primo istante in cui valgono tutte le condizioni:

1. L'incidente è `ACTIVE`.
2. `levelReachedAt` contiene `minimumLevel`; uno step `WARNING` vale solo se il livello corrente è `WARNING`.
3. `families` è nullo o contiene la famiglia dell'incidente.
4. `now ≥ max(levelReachedAt[minimumLevel], armedAt) + afterMs`.
5. Lo step non è già stato eseguito nell'`actionRevision` corrente.
6. Se `suspendedByAck`, non c'è una presa visione valida.
7. Se il dispositivo dell'incidente è in attesa dopo un ripristino (`awaitingNonTransient`, §10), si eseguono solo gli step con `afterMs = 0` dei livelli `CRITICAL` e corrente. L'eccezione vale per ogni riarmo durante l'attesa, così INV-012 resta vero. Per `ALERT_PATH_COMPROMISED`, che non ha dispositivo, la condizione non si applica.
8. Per `REMOTE_MESSAGE`: consenso, destinatario e canale configurati (fuori dalla 0.x). I canali locali si tentano sempre: la loro disponibilità si scopre dalle ricevute (§9).

Gli step si valutano nell'ordine della policy. Si misurano dall'istante in cui l'incidente ha raggiunto il livello richiesto, o dall'ultimo riarmo se successivo, non dall'apertura.

**Intensità non decrescente (ALM-021).** Uno step dovuto che emetterebbe su un canale continuo già in `activeChannels` con intensità maggiore si segna eseguito senza emettere su quel canale. Se nella stessa chiamata più step dovuti emettono sullo stesso canale continuo, si emette solo quello di intensità maggiore (a parità, il primo nella policy) e gli altri si segnano eseguiti. Senza questa regola `critical-1` (`HIGH`) sostituirebbe `emergency-0` (`MAX`) dieci secondi dopo ogni riarmo.

**`EMERGENCY`:** un incidente `CRITICAL` passa a `EMERGENCY` quando è `ACTIVE`, non ha una presa visione valida, soddisfa la condizione 7 e `now ≥ max(levelReachedAt[CRITICAL], armedAt) + emergencyAfterMs`.

**Riarmo:** `actionRevision + 1`, `executedSteps = ∅`, `acknowledgement = null`, `armedAt = now`. Avviene:

- alla scadenza della presa visione di un incidente `ACTIVE` ≥ `CRITICAL`;
- al ritorno da `RESOLUTION_PENDING` ad `ACTIVE`;
- al ripristino (§10).

Il riarmo non emette intenti da solo: li emettono gli step, che ripartono da `armedAt`. In questo modo un incidente già `EMERGENCY` che torna `ACTIVE` riesegue subito `emergency-0` (ALM-016).

**Continuità e risorse condivise.** Un `ALERT` su `LOCAL_AUDIO` o `VIBRATION` a livello ≥ `CRITICAL` è **continuo** (`continuous = true`): suona o vibra finché non arriva un `ALERT_STOP` dello stesso incidente per quel canale, oppure un nuovo `ALERT` dello stesso incidente e canale che lo sostituisce (per esempio a intensità maggiore). `AlertDelivery.execute` ritorna quando la riproduzione è avviata o rifiutata, mai alla fine del ciclo. Se il ciclo poi termina da solo, la consegna lo riporta con un esito successivo `FAILED` (RFC-007 §3). Gli altri `ALERT` sono singoli; una notifica resta visibile fino al suo `ALERT_STOP`. La piattaforma tiene un riferimento per incidente: `ALERT_STOP` ferma solo il contributo di quell'incidente, e il suono continua finché un altro incidente lo richiede (ALM-017, RFC-005 §9). «Intensità» è il guadagno del player entro il volume dello stream d'allarme, mai una modifica del volume di sistema.

**Riemissione (ALM-020).** Una ricevuta `FAILED`, `BLOCKED` o `UNKNOWN` per l'ultimo `ALERT` continuo di un canale (`activeChannels[c].intentSeq`) di un incidente `ACTIVE` ≥ `CRITICAL` senza presa visione valida imposta `retryAt[c] = observedAt + localAlertRetryMs`. A quell'istante il reducer emette un nuovo `ALERT` continuo sul canale, con l'intensità registrata, e cancella `retryAt[c]`. La riemissione si annulla con un `ALERT_STOP` del canale, con un riarmo, perché gli step ripartono, o con l'uscita da `ACTIVE`. Le ricevute di un `ALERT` già sostituito non la attivano. Il percorso compromesso si segnala comunque (§9). Senza questa regola un suono interrotto o con esito incerto lascerebbe un incidente critico in silenzio (INV-012).

### Timeline di simulazione (NON validata)

| Step | Livello | Famiglie | Dopo | Canali | Intensità | Sospeso da presa visione |
|---|---|---|---|---|---|---|
| `critical-0-visual` | `CRITICAL` | tutte | 0 s | notifica, in-app | `NORMAL` | no |
| `critical-0-audible` | `CRITICAL` | tutte | 0 s | audio, vibrazione (continui) | `NORMAL` | sì |
| `critical-1` | `CRITICAL` | tutte | 10 s | audio (continuo) | `HIGH` | sì |
| `emergency-0` | `EMERGENCY` | tutte | 0 s | audio, vibrazione (continui) | `MAX` | sì |
| `warning-0` | `WARNING` | tutte tranne `ALERT_PATH_COMPROMISED` | 0 s | notifica, in-app | `NORMAL` | no |
| `path-0` | `WARNING` | `ALERT_PATH_COMPROMISED` | 0 s | notifica, in-app, vibrazione breve | `NORMAL` | no |

`path-0` aggiunge una vibrazione breve perché il percorso compromesso riguarda spesso proprio le notifiche.

Parametri di simulazione: `ackHoldMs = 60 000`, `emergencyAfterMs = 60 000`, `localAlertRetryMs = 5 000`. **Servono solo a testare il motore**: non si assume che siano adeguati né che Android li rispetti. Per confronto, i prodotti in commercio dichiarano escalation dell'ordine di decine di secondi o di minuti (MR-001 §3). I valori reali richiedono l'analisi dei rischi (RFC-006 §4).

### Scadenze

Il reducer restituisce `nextDeadlineAt`, il minimo di un **elenco chiuso** di candidati, per ogni incidente non risolto:

1. istante di esecuzione di ogni step applicabile non ancora eseguito, se non è bloccato da una presa visione valida o dalla condizione 7;
2. scadenza della presa visione (`at + ackHoldMs`) di un incidente `ACTIVE` ≥ `CRITICAL`;
3. soglia di `EMERGENCY` di un incidente `CRITICAL`, se non è bloccata;
4. ogni `retryAt` di un incidente `ACTIVE` ≥ `CRITICAL`.

Contano solo i candidati strettamente successivi a `now` e dello stesso boot. Un candidato bloccato da una condizione non temporale non conta finché il blocco non cade. L'urgenza della scadenza restituita è `CRITICAL_WINDOW` se almeno un candidato pendente, anche successivo al minimo, è di un incidente ≥ `CRITICAL`; altrimenti `NORMAL`. Così una scadenza normale più vicina non toglie il wake lock a una finestra critica successiva. L'engine pianifica un `Tick` al minimo tra questa scadenza e quella della valutazione (RFC-007 §4).

## 9. Consegna

```kotlin
enum class IntentKind { SESSION_CONFIRMATION, ALERT, ALERT_UPDATE, ALERT_STOP }

enum class DeliveryStatus {
    QUEUED, ATTEMPTED, ACCEPTED_BY_PLATFORM,
    CONFIRMED_BY_PROVIDER, FAILED, BLOCKED, UNKNOWN
}

data class AlarmIntent(
    val idempotencyKey: String,
    val kind: IntentKind,
    val incidentId: IncidentId?,
    val sessionId: SessionId?,
    val deviceId: DeviceId?,              // null per ALERT_PATH_COMPROMISED
    val level: AlarmLevel,
    val channel: DeliveryChannel,
    val intensity: AlertIntensity,
    val continuous: Boolean,
    val actionRevision: Long,             // dell'incidente al momento dell'emissione; 0 per SESSION_CONFIRMATION
    val intentSeq: Long,
    val recipientId: String?,
    val reasons: Set<ReasonCode>          // l'app compone il testo; il Core non produce stringhe UI
)

data class DeliveryOutcome(val status: DeliveryStatus, val failureCode: String?)   // da AlertDelivery

data class DeliveryReceipt(
    val idempotencyKey: String,
    val status: DeliveryStatus,
    val failureCode: String?,
    val observedAt: MonotonicInstant      // assegnato dall'engine
)
```

### Emissione degli intenti (normativa)

Ogni riga è un'**emissione**: incrementa `intentSeq` dell'incidente di 1. Tutti i canali della riga condividono la sequenza e si distinguono per canale nella chiave.

| Evento | Intento | Canali |
|---|---|---|
| `SessionEvent.Started` | `SESSION_CONFIRMATION`, `INFO`, una sola volta per sessione | Notifica e vibrazione breve |
| Step dovuto | `ALERT` al livello dell'incidente, con intensità e continuità dello step | Canali dello step, salvo quelli esclusi dalla regola dell'intensità (§8) |
| Riemissione dovuta (§8) | `ALERT` continuo con l'intensità registrata | Il canale da riemettere |
| Cambio di livello o di motivi di un incidente non risolto, senza cambio di ciclo di vita | `ALERT_UPDATE` | Notifica, in-app |
| Presa visione su un incidente `ACTIVE` ≥ `CRITICAL` | `ALERT_STOP` | Audio e vibrazione presenti in `activeChannels` |
| `ACTIVE` → `RESOLUTION_PENDING` | `ALERT_STOP`, poi `ALERT_UPDATE` | Stop: audio e vibrazione presenti in `activeChannels`; aggiornamento: notifica, in-app |
| → `RESOLVED` | `ALERT_STOP` | Ogni canale in `activeChannels` |
| Riarmo | Nessuno: lo seguono gli step | — |
| Ripristino di un incidente non risolto che non si riarma (§10) | `ALERT_UPDATE` | Notifica, in-app |

`activeChannels` associa a ogni canale con un `ALERT` non ancora fermato la sequenza, l'intensità e la continuità dell'ultimo `ALERT`: notifica e in-app dopo un `ALERT` su quei canali, audio e vibrazione dopo un `ALERT` continuo. Un `ALERT_STOP` rimuove il canale e il suo `retryAt`. La conferma di sessione usa notifica **e** vibrazione: un'alternativa sarebbe vietata da SAF-004.

### Ricevute

- `ACCEPTED_BY_PLATFORM` significa che Android o un provider ha accettato la richiesta, **non** che una persona abbia visto o sentito l'avviso. La percezione umana si prova solo con una presa visione o un'attestazione.
- Una ricevuta `BLOCKED` o `FAILED` per un intento di un incidente di un'altra famiglia, o di un `SESSION_CONFIRMATION`, apre o aggiorna `ALERT_PATH_COMPROMISED` e aggiunge il canale a `blockedChannels`. Non impedisce gli altri canali: suono e vibrazione non dipendono dal permesso notifiche. Le ricevute `BLOCKED` o `FAILED` degli intenti dello stesso `ALERT_PATH_COMPROMISED` non aprono né aggiornano nulla, senza ricorsione.
- Una ricevuta `ACCEPTED_BY_PLATFORM` su un canale presente in `blockedChannels` lo rimuove, qualunque sia l'intento.
- `FAILED`, `BLOCKED` e `UNKNOWN` sull'ultimo `ALERT` continuo locale di un incidente critico attivano anche la riemissione (§8).
- `UNKNOWN`: altrimenti solo audit. Per i provider remoti senza idempotenza lato server non autorizza il reinvio automatico.
- Una ricevuta con una chiave sconosciuta è rifiutata `UNKNOWN_RECEIPT` e registrata.
- `ATTEMPTED` e `CONFIRMED_BY_PROVIDER` sono riservati: nessuna consegna della 0.x li produce.
- Corrispondenza con `PlatformDeliveryResult` (RFC-005 §9.4): `REQUEST_ACCEPTED` → `ACCEPTED_BY_PLATFORM`; `PERMISSION_BLOCKED` e `CHANNEL_BLOCKED` → `BLOCKED`; `PLATFORM_REJECTED` → `FAILED`; `UNKNOWN` → `UNKNOWN`.

### Contatti remoti

Fuori dalla serie 0.x. Un'app non può assumere di inviare SMS in modo affidabile, gratuito e senza permessi o restrizioni di store. Il trasporto remoto sarà un plugin separato, con provider, costi, consenso e trattamento dei dati espliciti. Nessun server è richiesto per l'allarme locale. Nessun invio automatico ai servizi di emergenza.

## 10. Idempotenza, outbox e ripristino

Incidenti e intenti si scrivono in un'unica transazione nella `AlarmOutbox` (RFC-007 §4).

**Chiave di idempotenza:** `v1/<ambito>/<intentSeq>/<canale>/<destinatario>`, dove:

- `<ambito>` è `I:<incidentId>`, oppure `S:<sessionId>` per `SESSION_CONFIRMATION`;
- `<intentSeq>` è la sequenza d'emissione dell'incidente, e vale `1` per la conferma di sessione;
- `<destinatario>` è `recipientId`, oppure `-` se assente.

Gli identificativi non contengono `/` (RFC-003 §7.1).

- Un retry dello **stesso** tentativo logico riusa la chiave.
- Un nuovo step, un aggiornamento, uno stop o un riarmo usano una nuova emissione, quindi una chiave diversa. Due `ALERT_UPDATE` della stessa revisione non collidono.
- Un intento con una chiave già presente nell'outbox non cambia nulla.
- Backoff e retry sono per canale e non ritardano mai l'allarme locale iniziale.

```kotlin
data class OutboxEntry(
    val intent: AlarmIntent,
    val enqueuedAt: MonotonicInstant,
    val status: DeliveryStatus,
    val receipts: List<DeliveryReceipt>,
    val obsolete: Boolean
)
```

**Obsolescenza.** Una voce `QUEUED` diventa obsoleta, e non si esegue più, quando la sua `actionRevision` è minore di quella corrente dell'incidente, oppure quando l'incidente è risolto e la voce è un `ALERT` o un `ALERT_UPDATE`. Così un `ALERT_STOP` di una revisione vecchia non zittisce il riarmo (R1-10 della revisione).

**Retention.** Le voci non `QUEUED`, o obsolete, di incidenti risolti, e quelle di `SESSION_CONFIRMATION` di sessioni terminate, si possono eliminare dopo `outboxRetentionMs`. Le voci `QUEUED` di incidenti non risolti non si eliminano mai.

### Ripristino dopo un crash o un riavvio

All'input `RuntimeRecovered`, per ogni incidente non risolto:

1. **Normalizzazione, sempre.** Audio e vibrazione escono da `activeChannels` e `retryAt` si svuota, perché il processo terminato li ha interrotti. Con boot cambiato, inoltre, gli istanti di `levelReachedAt` e `armedAt` diventano `now` e la presa visione si annulla, perché gli istanti di un altro boot non sono confrontabili (`elapsedSince` nullo); `openedAt` resta solo per l'audit. Si prosegue in ogni caso con i passi successivi.
2. **Incidente `ACTIVE` ≥ `CRITICAL`:** con una presa visione ancora valida, possibile solo nello stesso boot, la presa visione resta e il riarmo avviene alla sua scadenza. Altrimenti riarmo ed esecuzione immediata degli step con `afterMs = 0` dei livelli `CRITICAL` e corrente (`critical-0-visual`, `critical-0-audible`, `emergency-0` se il livello è `EMERGENCY`), per la condizione 7 di §8.
3. **Ogni incidente non risolto che non si riarma** (`WARNING`, `RESOLUTION_PENDING`, critico con presa visione valida): un `ALERT_UPDATE` su notifica e in-app, perché la notifica può essere stata rimossa con il processo, per esempio da un arresto forzato o da un riavvio del telefono.
4. Ogni dispositivo resta in attesa di una valutazione non transitoria (`awaitingNonTransient`). Fino ad allora non si eseguono altri step e non si passa a `EMERGENCY`. Una valutazione con soli `LINK_INTERRUPTED` o `SYNC_PENDING` non basta.
5. Le voci `QUEUED` obsolete restano non eseguite; le altre voci locali si rieseguono con la stessa chiave (RFC-007, ENG-T01). Mai riprodurre in blocco vecchi avvisi remoti senza la verifica dello stato attuale.

## 11. Falsi allarmi e fatica

- Raggruppare gli avvisi ripetuti dello **stesso** incidente; usare `ALERT_UPDATE` invece di nuove notifiche.
- Nessun incidente fuori sessione per la perdita del collegamento: niente avvisi a ogni fine viaggio.
- Distinguere `WARNING` di batteria o di prontezza da `CRITICAL`. Un `WARNING` è una notifica persistente, senza ripetizioni; la sua presa visione non riarma.
- La grazia sul collegamento si applica solo agli eventi tecnici intermittenti e mai a `DANGER` o agli allarmi hardware.
- Testi specifici e per classe: «Il telefono non rileva più il seggiolino, che risultava occupato» con un cuscino, «Il telefono non rileva più la clip del seggiolino, che risultava chiusa» con una clip; mai «Bambino abbandonato».
- Misurare in prova tasso di falsi allarmi, latenza di rilevamento e tasso di avvisi non consegnati (RFC-006 §8.4).

Non si ottimizza il numero di allarmi a scapito dei falsi negativi.

## 12. Più dispositivi, un solo telefono

- Ogni dispositivo ha incidenti propri; la vista aggregata non perde `deviceId`, causa e stato. `ALERT_PATH_COMPROMISED` è l'unico incidente di telefono.
- Cuscino e clip sullo stesso seggiolino sono due dispositivi: possono aprire due incidenti, che condividono audio e vibrazione (§8).
- **Serie 0.x: un solo telefono per dispositivo.** Coordinamento tra più caregiver, deleghe e avvisi su più telefoni sono fuori ambito e richiederanno una RFC dedicata. Una presa visione su un telefono non sarebbe comunque una risoluzione fisica su un altro.
- La connessione contemporanea dell'app originale è trattata in RFC-005 §4.4 e in RFC-006 (H-13).

## 13. Contratto del reducer

```kotlin
sealed interface AlarmInput {
    data class AssessmentChanged(
        val assessment: SafetyAssessment,
        val sessionEvents: List<SessionEvent>     // solo quelli dello stesso dispositivo
    ) : AlarmInput
    data class DeviceRemoved(val deviceId: DeviceId) : AlarmInput
    data class PlatformChanged(val conditions: Set<PlatformCondition>) : AlarmInput
    data class UserAction(val action: AlarmUserAction) : AlarmInput
    data class DeliveryResult(val receipt: DeliveryReceipt) : AlarmInput
    data class RuntimeRecovered(val gap: RecoveryGap) : AlarmInput
    data object Tick : AlarmInput
}

fun reduceAlarm(
    state: AlarmState,
    input: AlarmInput,
    now: MonotonicInstant,
    wallClockMs: Long,
    policy: AlarmPolicyConfig
): AlarmReduction

data class AlarmReduction(
    val state: AlarmState,
    val rejected: AlarmRejectReason?,
    val intents: List<AlarmIntent>,       // nuove voci dell'outbox, in ordine di inserimento
    val nextDeadlineAt: Deadline?,
    val audit: List<AlarmAuditRecord>
)

data class AlarmState(
    val incidents: Map<IncidentId, AlarmIncident>,
    val outbox: Map<String, OutboxEntry>,               // chiave = idempotencyKey, in ordine di inserimento
    val devices: Map<DeviceId, AlarmDeviceContext>,
    val alertPathConditions: Set<PlatformCondition>,
    val nextPhoneIncidentNumber: Long                   // da 1
)

data class AlarmDeviceContext(
    val lastAssessment: SafetyAssessment,
    val openSessionId: SessionId?,
    val confirmedSessions: Set<SessionId>,              // SESSION_CONFIRMATION già emessa; si toglie alla fine della sessione
    val awaitingNonTransient: Boolean,                  // dopo un ripristino (§10)
    val localAlarmAttested: Boolean,                    // §7; falso dopo una valutazione con INACTIVE_CURRENT
    val nextIncidentNumber: Long                        // da 1
)
```

Ordine canonico dentro una chiamata:

1. effetti dell'input. Per `AssessmentChanged`, in quest'ordine: risoluzioni per disattivazione; aperture e ritorni ad `ACTIVE`, con la sostituzione dei `MONITORING_DEGRADED`, che prevale sulla loro risoluzione per evidenza; aggiornamenti e altre transizioni di ciclo di vita; infine l'apertura di `MONITORING_DEGRADED`, valutata di nuovo dopo le transizioni: se l'incidente critico che lo impediva non è più `ACTIVE`, il degrado si dichiara nella stessa riduzione. Per gli altri input: presa visione, attestazione, ricevute, ripristino;
2. per ogni incidente non risolto, in ordine di `IncidentId`: scadenza della presa visione e riarmo, passaggio di livello, riemissioni dovute, step dovuti;
3. emissione degli intenti (§9), con gli incidenti di livello più alto per primi e poi in ordine di `IncidentId`;
4. obsolescenza delle voci dell'outbox (§10);
5. calcolo di `nextDeadlineAt`.

Il reducer è puro e non dipende da Android. Ogni chiamata applica prima l'input e poi tutte le transizioni temporali dovute a `now`, per tutti gli incidenti. Gli istanti sono quelli di RFC-003 §2. `AlarmState` è serializzato insieme allo stato di sicurezza in un'unica `PersistedState` versionata da `core-engine` (RFC-007 §3).

## 14. Policy configurabile e limiti

```kotlin
data class AlarmPolicyConfig(
    val version: String,
    val steps: List<EscalationStep>,
    val ackHoldMs: Long,
    val emergencyAfterMs: Long,
    val outboxRetentionMs: Long,
    val localAlertRetryMs: Long,
    val remoteEscalationEnabled: Boolean = false
)
```

Una policy è valida solo se ha almeno uno step `CRITICAL` con `afterMs = 0` e `families = null` su un canale visivo e uno su un canale sonoro o aptico (ALM-014), e se `localAlertRetryMs > 0`. Uno step limitato ad alcune famiglie non basta: un `HARDWARE_ALARM` resterebbe senza suono. L'engine rifiuta di partire con una policy non valida (RFC-007 §4).

**Non configurabili dall'utente:** disattivazione di `CRITICAL`, risoluzione senza evidenza o attestazione, soppressione di `MONITORING_DEGRADED` durante una sessione, cancellazione della cronologia di un incidente non risolto. Le preferenze possono cambiare canali secondari e testi entro i limiti della piattaforma, senza promettere di aggirare la modalità Non disturbare o il volume.

## 15. Audit, retention e privacy

Ogni incidente conserva:

- motivi e revisioni della valutazione;
- transizioni con istante monotono e ora civile;
- azioni utente con tipo e momento;
- intenti, tentativi, ricevute e failure code;
- versione della policy;
- riferimento al profilo e all'adattatore della valutazione.

```kotlin
enum class AlarmAuditKind {
    INCIDENT_OPENED, LIFECYCLE_CHANGED, LEVEL_CHANGED, REARMED, ACKNOWLEDGED, ATTESTED,
    INTENT_EMITTED, RECEIPT_RECORDED, RETRY_SCHEDULED, INPUT_REJECTED
}

data class AlarmAuditRecord(
    val at: MonotonicInstant,
    val wallClockMs: Long,
    val kind: AlarmAuditKind,
    val incidentId: IncidentId?,
    val deviceId: DeviceId?,
    val family: RiskFamily?,
    val previous: String?,              // ciclo di vita o livello precedente
    val current: String?,
    val actionRevision: Long?,
    val assessmentRevision: Long?,
    val reasons: Set<ReasonCode>,
    val evidenceIds: Set<EvidenceId>,
    val idempotencyKeys: List<String>,
    val status: DeliveryStatus?,
    val failureCode: String?,
    val rejected: AlarmRejectReason?,
    val policyVersion: String
)
```

Presa visione e attestazione si registrano come eventi distinti, senza presumere che l'utente abbia controllato il bambino quando ha solo preso visione. L'engine aggiunge processo, boot e versione dell'app (RFC-007 §6).

Dati locali minimizzati; retention configurabile ma mai inferiore alla durata di un incidente non risolto. Nessun nome di bambino, numero di telefono o coordinata nei log diagnostici predefiniti.

## 16. Test di accettazione

Salvo indicazione, policy di simulazione di §8.

| ID | Scenario | Risultato atteso |
|---|---|---|
| ALM-T01 | *Riservato:* valutazione con `SEPARATION_CONFIRMED` iniettata, con sessione | `CONFIRMED_SEPARATION` `CRITICAL` immediato |
| ALM-T02 | `LINK_LOST_WITH_POSITIVE_HISTORY` | `POSSIBLE_SEPARATION` `CRITICAL`; intenti con i motivi e senza testo (il testo si verifica in `nido-android`) |
| ALM-T03 | Collegamento perso senza sessione; R11 e R12 fuori sessione | Nessun incidente |
| ALM-T04 | `Acknowledge` su `CRITICAL` | Incidente non risolto; `ALERT_STOP` su audio e vibrazione; la notifica resta |
| ALM-T05 | `SnoozeWarning` su `CRITICAL` | Rifiutato `NOT_SUPPORTED` |
| ALM-T06 | `SnoozeWarning` su `WARNING` | *Aspettativa cambiata:* rifiutato `NOT_SUPPORTED` (snooze riservato nella 0.x) |
| ALM-T07 | Riconnessione durante `POSSIBLE_SEPARATION` | Mai `RESOLVED` |
| ALM-T08 | Per ogni riga di §6, l'evento di risoluzione | Lo stato di ciclo di vita indicato dalla tabella |
| ALM-T09 | Due valutazioni identiche | Nessun nuovo incidente e nessun nuovo intento |
| ALM-T10 | Stesso tentativo ritentato | Stessa chiave di idempotenza |
| ALM-T11 | Nuovo step di escalation | Nuova chiave, stesso incidente |
| ALM-T12 | *Fuori dalla 0.x:* provider remoto finto in timeout incerto | `UNKNOWN`, nessun reinvio automatico (test del futuro plugin) |
| ALM-T13 | Ricevuta `BLOCKED` su notifica critica | `ALERT_PATH_COMPROMISED`; audio e vibrazione comunque richiesti |
| ALM-T14 | Piattaforma accetta la notifica | `ACCEPTED_BY_PLATFORM`, mai «utente avvisato» |
| ALM-T15 | Riavvio con incidente `CRITICAL` attivo | Ripristinato, non risolto; riarmo e `critical-0-visual` e `critical-0-audible` eseguiti subito |
| ALM-T16 | Scadenze superate durante il crash | `critical-1` ed `EMERGENCY` solo dopo una valutazione non transitoria dello stesso dispositivo |
| ALM-T17 | Due seggiolini | Incidenti e intenti isolati |
| ALM-T18 | `MONITORING_DEGRADED` attivo, poi `LINK_LOST_WITH_POSITIVE_HISTORY` | Nuovo incidente `CRITICAL` immediato; il `WARNING` diventa `SUPERSEDED`, mai `EVIDENCE` |
| ALM-T19 | Incidente risolto, rischio ripresentato | Nuovo `IncidentId` |
| ALM-T20 | Batteria scarica e rischio critico nella stessa riduzione | Due incidenti; gli intenti `CRITICAL` precedono quelli `WARNING` nell'outbox |
| ALM-T21 | Nessuna connessione Internet | Allarme locale invariato |
| ALM-T22 | Nessun contatto configurato | Nessuna escalation remota |
| ALM-T23 | Segnale di temperatura (riservato) | Nessun incidente nella serie 0.x |
| ALM-T24 | Clip `OPEN` dopo `POSSIBLE_SEPARATION` | `RESOLUTION_PENDING`, mai `RESOLVED` senza attestazione |
| ALM-T25 | Avvio di una sessione | Un solo `SESSION_CONFIRMATION` per sessione, su notifica e vibrazione |
| ALM-T26 | Presa visione e poi `ackHoldMs` con rischio ancora presente | Riarmo: `actionRevision + 1`, `critical-0-visual` e `critical-0-audible` di nuovo, `critical-1` a `armedAt + 10 s` |
| ALM-T27 | `MONITORING_DEGRADED` `WARNING` aperto da tempo, poi `POSSIBLE_SEPARATION` dello stesso dispositivo | *Aspettativa precisata:* step critici misurati dall'apertura del nuovo incidente, non dal `WARNING`; il `WARNING` è `SUPERSEDED` |
| ALM-T28 | `POSSIBLE_SEPARATION`, riconnessione e `LOAD_DETECTED` fresco | `RESOLUTION_PENDING`; `ALERT_STOP` su audio e vibrazione; nessuno step né `EMERGENCY` |
| ALM-T29 | Cuscino: `SESSION_ENDED_EMPTY` dopo `POSSIBLE_SEPARATION` | `RESOLVED` con `EVIDENCE`; `ALERT_STOP` su ogni canale in `activeChannels` |
| ALM-T30 | `ConfirmPhysicalCheck` | `RESOLVED` con `USER_ATTESTATION`; audit distinto dalla presa visione |
| ALM-T31 | `MONITORING_DEGRADED` e ritorno a `MONITORING` | `RESOLVED` con `EVIDENCE` |
| ALM-T32 | `HARDWARE_ALARM` | `CRITICAL` immediato |
| ALM-T33 | `RADIO_OFF` durante una sessione | `MONITORING_DEGRADED` `WARNING`, non `CRITICAL` prima di `localLossEscalationMs` |
| ALM-T34 | Solo `LINK_INTERRUPTED` o `SYNC_PENDING` | Nessun incidente nuovo; ciclo di vita invariato |
| ALM-T35 | `CRITICAL` attivo senza presa visione per `emergencyAfterMs` | `EMERGENCY`. *Aspettativa precisata:* una presa visione valida lo rinvia a `max(levelReachedAt[CRITICAL], armedAt) + emergencyAfterMs` dopo il riarmo |
| ALM-T36 | `RESOLUTION_PENDING` e di nuovo `LINK_LOST_WITH_POSITIVE_HISTORY` | Torna `ACTIVE` con riarmo: `critical-0-audible` rieseguito (`emergency-0` se il livello è `EMERGENCY`) |
| ALM-T37 | `RADIO_OFF` in sessione per `localLossEscalationMs` | `POSSIBLE_SEPARATION` `CRITICAL` con `RADIO_OFF` tra i motivi; `MONITORING_DEGRADED` `SUPERSEDED` |
| ALM-T38 | `ConfirmPhysicalCheck` dopo la chiusura della sessione (clip `OPEN` dopo `POSSIBLE_SEPARATION`) e per un incidente senza sessione | Entrambi `RESOLVED` con `USER_ATTESTATION` |
| ALM-T39 | `HARDWARE_ALARM` senza sessione, poi `LocalAlarm(false)` corrente | `RESOLVED` con `EVIDENCE` |
| ALM-T40 | Attestazione con `LocalAlarm(true)` ancora corrente; poi heartbeat e rilettura dopo una riconnessione, ancora attivi; poi `LocalAlarm(false)` corrente e di nuovo `LocalAlarm(true)` | *Aspettativa precisata:* incidente risolto; nessun nuovo incidente per heartbeat e riletture; nuovo incidente solo dopo la valutazione con `INACTIVE_CURRENT` |
| ALM-T41 | Ripristino con incidente `EMERGENCY` `ACTIVE` | Riarmo; `critical-0-visual`, `critical-0-audible` ed `emergency-0` subito; `critical-1` solo dopo una valutazione non transitoria |
| ALM-T42 | Ripristino nello stesso boot con presa visione valida; ripristino dopo cambio di boot | *Aspettativa precisata:* nello stesso boot presa visione conservata, `ALERT_UPDATE` al ripristino e riarmo alla scadenza; con boot cambiato presa visione annullata, istanti a `now`, riarmo e `critical-0-visual` e `critical-0-audible` eseguiti subito |
| ALM-T43 | Due incidenti `CRITICAL` (cuscino e clip), presa visione su uno | `ALERT_STOP` solo per quell'incidente; l'`ALERT` continuo dell'altro resta attivo |
| ALM-T44 | Presa visione scaduta durante `RESOLUTION_PENDING`, poi ritorno ad `ACTIVE` | Riarmo; nessuna presa visione residua; step rieseguiti |
| ALM-T45 | Ingresso in `RESOLUTION_PENDING`; presa visione su un `WARNING` | `ALERT_STOP` su audio e vibrazione e `ALERT_UPDATE`; per il `WARNING` nessun riarmo né notifiche aggiuntive alla scadenza |
| ALM-T46 | Batteria scarica in due sessioni successive; percorso d'avviso bloccato con due dispositivi in sessione | Un solo `DEVICE_BATTERY_LOW` per dispositivo; un solo `ALERT_PATH_COMPROMISED` per telefono |
| ALM-T47 | Ricevuta `BLOCKED` su un intento di `ALERT_PATH_COMPROMISED`; poi condizioni rimosse e `ACCEPTED_BY_PLATFORM` sul canale bloccato | Nessun nuovo incidente; poi `ALERT_PATH_COMPROMISED` `RESOLVED` |
| ALM-T48 | Due `ALERT_UPDATE` nella stessa revisione; intento con chiave già presente | Chiavi distinte nel formato di §10; il duplicato non cambia nulla |
| ALM-T49 | Disattivazione del monitoraggio dopo la revisione del rischio; rimozione del dispositivo | Incidenti del dispositivo `RESOLVED` con `MONITORING_DISABLED`; con `DEVICE_REMOVED` |
| ALM-T50 | Ricevuta `FAILED` per un `ALERT` audio continuo di un incidente `CRITICAL` | `ALERT_PATH_COMPROMISED` con il canale in `blockedChannels`; l'incidente resta `ACTIVE` |
| ALM-T51 | Ricevuta `FAILED` (ciclo audio terminato da solo), `BLOCKED` o `UNKNOWN` per l'ultimo `ALERT` audio continuo di un `CRITICAL` `ACTIVE` senza presa visione; ricevuta di un `ALERT` audio già sostituito | Nuovo `ALERT` audio continuo, con la stessa intensità, a `observedAt + localAlertRetryMs`, ripetuto finché serve; nessuna riemissione dopo una presa visione, in `RESOLUTION_PENDING` o per l'`ALERT` sostituito |
| ALM-T52 | Incidente `EMERGENCY` riarmato per presa visione scaduta o ritorno ad `ACTIVE` | A `armedAt` un solo `ALERT` audio e uno di vibrazione, a intensità `MAX`; a `armedAt + 10 s` `critical-1` non emette sull'audio, che resta `MAX` |
| ALM-T53 | Monitoraggio disabilitato con `BATTERY_LOW` tra i motivi e `localAlarm = ACTIVE_CURRENT`; dispositivo `RESEARCH_ONLY` senza sessione con `localAlarm = ACTIVE_CURRENT` | Nessun incidente; nessuna apertura e chiusura ripetuta a ogni valutazione |
| ALM-T54 | Clip: `POSSIBLE_SEPARATION` in `RESOLUTION_PENDING` dopo `SESSION_ENDED_RESTRAINT_OPEN`, senza attestazione; nuova sessione con `RADIO_OFF` | `MONITORING_DEGRADED` `WARNING` aperto nella nuova sessione |
| ALM-T55 | `POSSIBLE_SEPARATION`, riconnessione con `LOAD_DETECTED` come campione di connessione e `connectSampleFresh = false`; poi un record che può ridurre il rischio | Prima l'incidente resta `ACTIVE`, senza `ALERT_STOP`; poi `RESOLUTION_PENDING` |
| ALM-T56 | Ripristino con un `WARNING` `ACTIVE`, un incidente in `RESOLUTION_PENDING` e un `CRITICAL` con presa visione valida nello stesso boot | Un `ALERT_UPDATE` su notifica e in-app per ciascuno; nessun riarmo prima della scadenza della presa visione |
| ALM-T57 | Ricevuta `BLOCKED` per un `SESSION_CONFIRMATION`; ricevuta `BLOCKED` per il `WARNING` di batteria fuori sessione | `ALERT_PATH_COMPROMISED` aperto in entrambi i casi |
| ALM-T58 | Policy con lo step `CRITICAL` sonoro a ritardo 0 limitato a `POSSIBLE_SEPARATION`; policy con `localAlertRetryMs = 0` | Entrambe rifiutate (§14) |
| ALM-T59 | Incidente aperto, poi una nuova valutazione della stessa famiglia con altri motivi ed evidenze | `reasons`, `evidenceIds` e `latestAssessmentRevision` dell'ultima valutazione; `firstAssessmentRevision` invariata; `ALERT_UPDATE`; nessun nuovo incidente (INV-006) |
| ALM-T60 | Sessione, valutazione `LINK_LOST_IN_TRANSIT` | `MONITORING_DEGRADED` `WARNING`; nessun `POSSIBLE_SEPARATION`, nessun suono continuo |
| ALM-T61 | Come ALM-T60, poi `LINK_LOST_WITH_POSITIVE_HISTORY` per fine del viaggio | `POSSIBLE_SEPARATION` `CRITICAL` nella stessa riduzione, step critici dall'apertura; il `WARNING` è `SUPERSEDED` |
| ALM-T62 | `RADIO_OFF` in viaggio oltre `localLossEscalationMs` (motivo da `RADIO_OFF` a `LINK_LOST_IN_TRANSIT`) | Lo stesso `MONITORING_DEGRADED` resta `ACTIVE`, nessun nuovo incidente, nessun `CRITICAL` |
| ALM-T63 | Testi di `LINK_LOST_IN_TRANSIT` per cuscino e clip | Testi distinti per classe; mai «abbandono», mai rassicuranti |
| ALM-T64 | In sessione, `HARDWARE_ALARM` `ACTIVE` e monitoraggio degradato; poi `localAlarm = INACTIVE_CURRENT` con il degrado ancora presente | `RESOLUTION_PENDING` e `MONITORING_DEGRADED` aperto nella stessa riduzione |
| ALM-T65 | `HARDWARE_ALARM` in `RESOLUTION_PENDING`; la classe diventa `RESEARCH_ONLY`; `localAlarm = ACTIVE_CURRENT` | Lo stesso incidente torna `ACTIVE` con riarmo; con la stessa classe nessun incidente nuovo |

Testare inoltre sequenze casuali con clock virtuale, crash tra commit e consegna, retry e fallimenti dei provider finti. Misurare separatamente **latenza di rilevamento**, **latenza dell'intento**, **accettazione della piattaforma** e **presa visione umana**.

## 17. Esempi di sequenze

Tempi del simulatore (§8); profilo simulato con `connectSampleFresh = true`.

### A. Possibile separazione con cuscino

```text
00:00 LINK_LOST_WITH_POSITIVE_HISTORY   -> I-1 POSSIBLE_SEPARATION ACTIVE / CRITICAL, armedAt 00:00
00:00 critical-0-visual, -audible       -> notifica + in-app; audio e vibrazione continui (outbox)
00:01 Ricevuta ACCEPTED_BY_PLATFORM     -> percezione umana NON provata
00:05 Acknowledge                       -> ALERT_STOP audio/vibrazione; presa visione fino a 01:05
00:40 Link CONNECTED + LOAD_DETECTED    -> I-1 RESOLUTION_PENDING; ALERT_UPDATE
05:00 NO_LOAD diretto                   -> SESSION_END_PENDING (I-1 resta RESOLUTION_PENDING)
05:02 SESSION_ENDED_EMPTY               -> I-1 RESOLVED (EVIDENCE); ALERT_STOP notifica e in-app
```

### B. Presa visione senza ritorno

```text
00:00 I-2 POSSIBLE_SEPARATION CRITICAL  -> critical-0-visual, critical-0-audible
00:05 Acknowledge                       -> ALERT_STOP audio/vibrazione; critical-1 ed EMERGENCY sospesi fino a 01:05
01:05 Tick, rischio ancora presente     -> riarmo (rev 2, armedAt 01:05): critical-0-visual, critical-0-audible
01:15 Tick                              -> critical-1 (audio HIGH)
02:05 Tick, nessuna presa visione       -> EMERGENCY = max(00:00, 01:05) + 60 s; emergency-0
```

### C. Crash durante un incidente

```text
00:00 I-3 ACTIVE / CRITICAL             -> outbox salvata
00:01 Processo terminato                -> nessun avviso possibile
00:45 Processo ripristinato             -> riarmo; critical-0-visual e -audible subito (§10, passo 2)
00:45 Valutazione LINK_INTERRUPTED      -> transitoria: critical-1 ed EMERGENCY bloccati
00:55 Valutazione LINK_LOST_...         -> non transitoria: critical-1 (00:45 + 10 s); EMERGENCY a 01:45 senza presa visione
```

## 18. Decisioni proposte

1. **Incident-centric:** un incidente per famiglia e identità di §5, non una notifica per evento BLE.
2. **`POSSIBLE_SEPARATION` critico (SAF-007):** la perdita del collegamento con storia positiva è la principale rilevazione dell'architettura basata sul telefono e riceve un allarme urgente, senza dichiarare l'abbandono. Una causa locale lo rinvia solo per `localLossEscalationMs`; un viaggio comune di telefono e seggiolino, in corso quando il collegamento cade, lo rinvia fino alla prima interruzione, con un `WARNING` (D-01, ALM-022).
3. **Presa visione con riarmo:** la presa visione ferma il suono per un intervallo limitato; se il rischio persiste l'allarme riparte. Ogni ritorno ad `ACTIVE` e ogni ripristino riarmano.
4. **Attestazione distinta e per dispositivo:** unica via di risoluzione quando manca una prova di assenza (clip, collegamento perso); vale per tutti gli incidenti del dispositivo.
5. **Emissione normativa:** tabella transizione → intenti, audio e vibrazione continui e condivisi, chiave con sequenza d'emissione.
6. **Local-first:** allarme locale prioritario; remoto e snooze fuori dalla serie 0.x.
7. **Outbox idempotente** con ricevute esplicite, obsolescenza per revisione e gestione dell'incertezza.

## 19. Questioni aperte

- Valori di `ackHoldMs`, `emergencyAfterMs`, `localLossEscalationMs`, `vehicleStopToleranceMs`, `coTravelMinMs` e `motionMaxAgeMs` per l'uso reale, da analisi dei rischi e prove di usabilità (H-15, H-23).
- Provider remoto, consenso e gestione dei contatti; costi e privacy.
- Coordinamento multi-caregiver (RFC dedicata).
- Semantica documentata dell'allarme hardware per i singoli prodotti.

## Riferimenti

- RFC-001, RFC-002, RFC-003, RFC-005, RFC-007 di questo repository.
- [Android: permesso notifiche](https://developer.android.com/develop/ui/compose/notifications/notification-permission)

## Cronologia

| Versione | Data | Modifiche |
|---|---|---|
| 0.1 | 2026-12-19 | Bozza iniziale. |
| 0.2 | 2026-12-21 | `RiskFamily` esplicite; `POSSIBLE_SEPARATION` `CRITICAL` (prima `WARNING urgente`, livello inesistente); nessun incidente fuori sessione; ciclo di vita `ACTIVE` / `RESOLUTION_PENDING` / `RESOLVED`, con presa visione come attributo e senza `ESCALATING`/`CLOSED`; attestazione `ConfirmPhysicalCheck`; presa visione con riarmo; step relativi al livello raggiunto; `EMERGENCY` definito; intenti `SESSION_CONFIRMATION` e `ALERT_STOP`; `DeadlineReached` sostituito da `Tick` + `nextDeadlineAt`; contatti remoti fuori dalla 0.x; test ALM-T25…T36. Include i rilievi della revisione indipendente: requisiti ALM-016…019; classificazione per motivo principale e `localAlarm`; famiglie ammesse fuori sessione; identità per batteria, allarme hardware e percorso d'avviso; `armedAt`, riarmo al ritorno in `ACTIVE` e al ripristino; ingresso in `RESOLUTION_PENDING` che ferma audio e vibrazione; attestazione per dispositivo con qualunque sessione e riapertura dell'allarme hardware solo con un nuovo record; risoluzione per disattivazione; `SnoozeWarning` riservato e `warningSnoozeMaxMs` rimosso; step applicabili per livello e famiglia, `critical-0` diviso, `path-0`; continuità e condivisione di audio e vibrazione; intensità; tabella normativa di emissione; chiave con `intentSeq`; ricevute `FAILED` e `BLOCKED` senza ricorsione; obsolescenza e retention dell'outbox; ripristino senza contraddizioni; `AlarmState`, `AlarmDeviceContext`, `wallClockMs`; ordine canonico; elenco chiuso delle scadenze; validazione della policy; ALM-T06, T27 e T35 precisati; test ALM-T37…T50. Seconda verifica: ripristino con normalizzazione e riarmo anche dopo un cambio di boot, `ALERT_UPDATE` per gli incidenti non riarmati; riemissione degli allarmi continui interrotti (ALM-020) e intensità non decrescente (ALM-021); `RESOLUTION_PENDING` solo con `primaryCanReduceRisk`; nessun incidente di dispositivo con monitoraggio disabilitato o classe `RESEARCH_ONLY`; `MONITORING_DEGRADED` soppresso solo da un critico `ACTIVE`; allarme hardware attestato fino a una lettura non attiva; testo di R6 per classe; ordine delle transizioni nell'input; urgenza con candidati critici pendenti; `SESSION_CONFIRMATION` bloccato e retention; validazione della policy con `families = null` e `localAlertRetryMs`; `AlarmAuditRecord`; ALM-T18, T40, T42 precisati e ALM-T51…T59. Analisi: `scaffolding/analyses/2026-12-21-revisione-specifiche/`. |
| 0.2 | 2026-12-22 | Decisioni del curatore (D-01…D-18) confermate, con D-01 modificata: perdita del collegamento in viaggio come `MONITORING_DEGRADED` `WARNING` fino alla fine del viaggio (ALM-022, test ALM-T60…T63). Stato `Accepted`. |
| 0.3 | 2026-12-23 | Chiarimenti emersi dai test model-based: `RESEARCH_ONLY` limita solo l'apertura (§6); `MONITORING_DEGRADED` valutato anche dopo le transizioni (§13); ALM-T64 e ALM-T65. Da approvare. |
