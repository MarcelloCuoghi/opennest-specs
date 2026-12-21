# OpenNest RFC-004: Alarm Policy & Escalation

**Status:** Draft 0.1  
**Project:** Nido / OpenNest  
**Date:** 2026-12-19  
**Depends on:** RFC-001 Safety Model; RFC-002 Device Capability Model; RFC-003 Observation Lifecycle & Safety Evaluation  
**Scope:** Decisione, ciclo di vita, escalation, acknowledgement, risoluzione, deduplicazione e tracciamento degli allarmi.

> **Avvertenza di sicurezza:** specifica di progettazione e test, non validazione di un sistema antiabbandono. Tempi e livelli qui proposti non sono soglie certificate. La compatibilità con un sensore non implica conformità del sistema hardware-software al D.M. 122/2019. Prima dell'impiego reale servono analisi dei rischi, prove su hardware/telefoni e verifica normativa. Non sostituire l'app originale durante questa fase.

## 1. Scopo

Il Safety Assessment (RFC-003) determina **che cosa sappiamo**; l'Alarm Policy decide **quale risposta richiedere**; il Delivery subsystem prova a **eseguirla**. Un allarme richiesto, visualizzato, suonato, visto dall'utente e risolto sono cinque fatti diversi.

```text
SafetyAssessment
    -> AlarmPolicyEngine (pure reducer)
    -> AlarmIntent + EscalationSchedule
    -> AlarmOutbox (durable)
    -> DeliveryAdapters (Android / optional remote)
    -> DeliveryReceipt
    -> AlarmStateReducer
```

### Requisiti

- **ALM-001**: separare rischio, stato dell'allarme e stato di consegna.
- **ALM-002**: un acknowledgement non risolve il rischio.
- **ALM-003**: nessuna disconnessione, riconnessione o restart risolve automaticamente un allarme critico.
- **ALM-004**: allarmi critici non sono soggetti a snooze ordinario.
- **ALM-005**: deduplicare per incidente e destinatario/canale, non perdere nuove evidenze o escalation.
- **ALM-006**: notifiche e invii remoti sono best-effort; nessun falso `DELIVERED` senza prova.
- **ALM-007**: gli allarmi locali non dipendono da Internet o da un account.
- **ALM-008**: contatti remoti opzionali, con consenso esplicito e verifica preventiva.
- **ALM-009**: l'utente deve poter capire perché l'allarme è partito e cosa verificare.
- **ALM-010**: un guasto del canale di notifica deve risultare come protezione compromessa.
- **ALM-011**: un rischio nuovo dopo una risoluzione genera un nuovo incidente, non riapre silenziosamente il vecchio.
- **ALM-012**: i timer non sono garanzie temporali Android; le scadenze sono rivalutate alla ripresa del runtime.

## 2. Vocabolario e separazione dei domini

| Entità | Responsabilità |
|---|---|
| `SafetyAssessment` | Stato e motivi del rischio (RFC-003) |
| `AlarmIncident` | Un episodio di rischio identificabile |
| `AlarmLevel` | Severità della risposta richiesta |
| `AlarmLifecycle` | Stato del ciclo di vita dell'incidente |
| `AlarmIntent` | Comando idempotente da consegnare |
| `DeliveryAttempt` | Singolo tentativo su un canale |
| `DeliveryReceipt` | Risultato osservabile del tentativo |
| `EscalationStep` | Azione condizionata a una scadenza |
| `UserAction` | Presa visione, richiesta di aiuto, verifica di risoluzione |

Non trattare il livello `EMERGENCY` come una diagnosi medica o come autorizzazione a contattare automaticamente i servizi di emergenza.

## 3. Classi di evento e livelli

### 3.1 Eventi di rischio

- `CONFIRMED_SEPARATION_WITH_POSITIVE_EVIDENCE`: separazione conducente supportata da evidenza validata e indicazione di presenza/clip secondo il profilo.
- `POSSIBLE_SEPARATION_WITH_POSITIVE_HISTORY`: perdita di contatto o altra indicazione incerta con ultima evidenza positiva.
- `MONITORING_UNAVAILABLE`: permessi, Bluetooth, sensore o runtime indisponibili.
- `DEVICE_HEALTH_DEGRADED`: batteria bassa, firmware sconosciuto, sensore non verificabile.
- `ENVIRONMENTAL_HAZARD`: temperatura o altra condizione potenzialmente pericolosa, con affidabilità del sensore esplicita.
- `HARDWARE_ALARM`: segnale di allarme originato dall'hardware, con semantica documentata.

**Importante:** una perdita BLE da sola non conferma che il conducente si sia allontanato. Un sensore a clip non dimostra la presenza fisica del bambino.

### 3.2 Severità

```kotlin
enum class AlarmLevel { INFO, WARNING, CRITICAL, EMERGENCY }
```

| Livello | Uso proposto | Risposta |
|---|---|---|
| `INFO` | Cambio stato ordinario | UI e log, senza disturbo |
| `WARNING` | Monitoraggio degradato o rischio possibile | Notifica e indicazione correttiva |
| `CRITICAL` | Rischio significativo supportato da evidenze | Allarme locale urgente, persistente finché necessario |
| `EMERGENCY` | Rischio critico persistente non risolto | Escalation aggiuntiva configurata, se disponibile |

`EMERGENCY` è una **severità applicativa** e non sostituisce l'azione umana o i soccorsi.

## 4. Policy iniziale di classificazione

| Condizione | Livello candidato | Vincoli |
|---|---|---|
| `DANGER` con separazione confermata e presenza validata | `CRITICAL` immediato | Nessun debounce radio |
| Allarme critico persistente oltre soglia di escalation validata | `EMERGENCY` | Solo se ancora irrisolto; canali opzionali |
| `ATTENTION_REQUIRED` con ultima presenza positiva e link perso | `WARNING` urgente; possibile escalation | Non etichettare come abbandono certo |
| `MONITORING_LOST` senza evidenza positiva | `WARNING` | Descrivere perdita protezione |
| Sensore batteria bassa durante monitoraggio | `WARNING` | Distinguere preavviso da batteria esaurita |
| `MONITORING` operativo | `INFO` | Nessun allarme |
| `SAFE` limitato al sensore | `INFO` | Non dichiarare bambino certamente al sicuro |

Questa tabella è una **policy sperimentale**. La classificazione definitiva dipende da hazard analysis, prove e normativa. L'incertezza non va nascosta per ridurre i falsi allarmi.

## 5. Modello degli incidenti

```kotlin
@JvmInline value class IncidentId(val value: String)

enum class AlarmLifecycle {
    OPEN, ACKNOWLEDGED, ESCALATING,
    RESOLUTION_PENDING, RESOLVED, CLOSED
}

data class AlarmIncident(
    val id: IncidentId,
    val deviceId: DeviceId,
    val sessionId: String?,
    val triggerReason: ReasonCode,
    val level: AlarmLevel,
    val lifecycle: AlarmLifecycle,
    val firstAssessmentRevision: Long,
    val latestAssessmentRevision: Long,
    val openedAt: MonotonicInstant,
    val acknowledgedAt: MonotonicInstant?,
    val resolvedAt: MonotonicInstant?,
    val evidenceIds: Set<String>,
    val policyVersion: String
)
```

`CLOSED` indica chiusura amministrativa di un incidente già risolto; non deve essere utilizzato per nascondere un rischio non risolto. Conservare la cronologia anche se l'utente disinstalla un dispositivo dalla configurazione, secondo la policy di retention locale.

### Identità dell'incidente

Un incidente è identificato da `deviceId`, `sessionId` (se disponibile), famiglia del rischio e intervallo di continuità. La policy genera un `IncidentId` stabile e lo persiste **prima** di emettere azioni. Se arriva una nuova evidenza della stessa famiglia mentre l'incidente è aperto, aggiornare revisione e severità, non creare un nuovo incidente.

Se la condizione si risolve con evidenze valide e successivamente si ripresenta, creare un nuovo incidente. Non usare un semplice intervallo temporale fisso per sopprimere eventi distinti.

## 6. Macchina a stati

```text
OPEN -> ACKNOWLEDGED -> RESOLUTION_PENDING -> RESOLVED -> CLOSED
  |          |                  ^
  +------> ESCALATING ----------+
  |          |
  +----------+----> RESOLUTION_PENDING
```

- `OPEN`: rischio attivo, nessuna presa visione.
- `ACKNOWLEDGED`: l'utente ha visto l'allarme; il rischio resta attivo.
- `ESCALATING`: almeno una condizione di escalation è stata raggiunta, indipendentemente dalla riuscita dell'invio.
- `RESOLUTION_PENDING`: è stata richiesta una verifica o è arrivata un'evidenza di possibile risoluzione, non ancora sufficiente.
- `RESOLVED`: la policy ha ricevuto evidenze sufficienti e aggiornate che il trigger non è più presente.
- `CLOSED`: archivio finale dopo risoluzione.

Una nuova evidenza critica mentre si è in `RESOLUTION_PENDING` riporta a stato attivo e può mantenere o aumentare il livello. Non usare `ACKNOWLEDGED` per abbassare automaticamente la severità.

## 7. Azioni utente

```kotlin
sealed interface AlarmUserAction {
    data class Acknowledge(val incidentId: IncidentId) : AlarmUserAction
    data class RequestHelp(val incidentId: IncidentId) : AlarmUserAction
    data class RequestResolutionCheck(val incidentId: IncidentId) : AlarmUserAction
    data class SnoozeWarning(val incidentId: IncidentId) : AlarmUserAction
}
```

- **Acknowledge:** registra la presa visione; può interrompere una specifica ripetizione sonora secondo policy, ma non elimina il rischio né annulla escalation obbligatorie.
- **RequestHelp:** avvia solo azioni esplicitamente configurate; richiede conferma e controlli anti-abuso per invii remoti manuali.
- **RequestResolutionCheck:** chiede nuova lettura del dispositivo o altra prova valida. Non è una risoluzione manuale.
- **SnoozeWarning:** ammesso solo per avvisi non critici, limitato nel tempo e revocato se la severità aumenta; mai per `CRITICAL`/`EMERGENCY`.

### Condizioni di risoluzione

Per un pad a pressione, una lettura `NO_LOAD` fresca e validata può chiudere il trigger di presenza, ma non prova che il bambino sia fuori dal veicolo. Per una clip, `OPEN` da sola non garantisce che il bambino sia stato rimosso. Se non esiste una prova sufficiente, il rischio resta aperto o passa a verifica richiesta. La policy di risoluzione deve essere specifica per profilo hardware e validata.

## 8. Escalation

Una escalation è una sequenza di **azioni condizionali**, non un timer che scatta ciecamente.

```kotlin
data class EscalationStep(
    val stepId: String,
    val afterIncidentOpenMs: Long,
    val minimumLevel: AlarmLevel,
    val requiresUnresolved: Boolean,
    val action: AlarmActionKind
)

enum class AlarmActionKind {
    LOCAL_NOTIFICATION, LOCAL_AUDIBLE_ALERT,
    LOCAL_VIBRATION, REMOTE_CONTACT_ALERT,
    IN_APP_STATUS
}
```

### Timeline di simulazione (NON validata)

| Tempo dal trigger | Azione proposta | Condizione |
|---|---|---|
| `t=0` | Allarme locale urgente | `CRITICAL` confermato |
| `t=10 s` | Ripetizione/escalation locale | Rischio ancora attivo |
| `t=30 s` | Tentativo verso contatti configurati | Rischio ancora attivo, consenso e canale disponibile |

**Questi numeri servono solo a testare il motore.** Non assumere che 10 o 30 secondi siano sicuri, né che Android possa rispettarli. In caso di rischio confermato, l'allarme locale parte senza attendere la prima scadenza.

### Condizioni prima di ogni step

1. Ricaricare l'ultima `SafetyAssessment` valida.
2. Verificare che l'incidente sia ancora aperto e che il livello sia sufficiente.
3. Verificare che la specifica azione non sia già stata eseguita o pianificata con la stessa chiave.
4. Verificare permessi, disponibilità del canale e consenso per destinatari remoti.
5. Registrare il tentativo e il risultato, anche se fallito.

Se il runtime riparte dopo la scadenza, rivalutare la condizione prima di inviare. Non riprodurre in blocco vecchi SMS o avvisi di emergenza senza verifica dello stato attuale.

## 9. Consegna: intenzione, tentativo e risultato

```kotlin
enum class DeliveryChannel {
    ANDROID_NOTIFICATION, LOCAL_AUDIO, VIBRATION,
    REMOTE_MESSAGE
}

enum class DeliveryStatus {
    QUEUED, ATTEMPTED, ACCEPTED_BY_PLATFORM,
    CONFIRMED_BY_PROVIDER, FAILED, BLOCKED, UNKNOWN
}

data class AlarmIntent(
    val incidentId: IncidentId,
    val stepId: String,
    val channel: DeliveryChannel,
    val recipientId: String?,
    val idempotencyKey: String
)

data class DeliveryReceipt(
    val idempotencyKey: String,
    val status: DeliveryStatus,
    val failureCode: String?,
    val observedAt: MonotonicInstant
)
```

`ACCEPTED_BY_PLATFORM` significa che Android o un provider ha accettato la richiesta, **non** che una persona abbia visto o sentito l'allarme. `CONFIRMED_BY_PROVIDER` può significare consegna tecnica, non lettura umana. La lettura richiede un segnale distinto, se disponibile.

### Canali locali Android

- Notifiche ad alta importanza e comportamento audio/vibrazione devono rispettare canali e permessi Android.
- Verificare `POST_NOTIFICATIONS` su Android 13+, stato del canale, modalità silenziosa/DND e limiti di background.
- Full-screen intent e avvisi a schermo bloccato non sono garantiti e sono soggetti a restrizioni di piattaforma e policy.
- Se il dispositivo è spento, senza batteria, o l'app è forzatamente arrestata, Nido potrebbe non poter generare alcun avviso.
- Non dichiarare consegna riuscita solo perché `NotificationManager.notify()` non ha lanciato eccezioni.

### Contatti remoti

Il sistema **non può assumere** che un'app Android possa inviare automaticamente SMS in modo affidabile, gratuito e senza permessi/limitazioni. Il trasporto remoto sarà un plugin separato con provider, costi, disponibilità, consenso e trattamento dei dati espliciti. Nessun server è richiesto per la sicurezza locale di base. Non inviare automaticamente messaggi ai servizi di emergenza pubblici.

## 10. Idempotenza, retry e outbox

Persistenza atomica dell'incidente e delle intenzioni di consegna in una `AlarmOutbox`. Chiave suggerita:

`incidentId + stepId + channel + recipientId + actionRevision`

- Un retry dello **stesso tentativo logico** riusa la stessa chiave.
- Un nuovo step di escalation usa una chiave diversa.
- Un aggiornamento del rischio non produce nuove notifiche identiche se l'incidente è già attivo, ma può aggiornare il contenuto e la severità.
- Per provider remoti senza idempotenza server-side, il risultato incerto (`UNKNOWN`) **non** autorizza automaticamente il reinvio: un doppio messaggio potrebbe essere dannoso o confondere i destinatari.
- Backoff e retry sono specifici del canale; non ritardano l'allarme locale iniziale.

### Crash recovery

Al riavvio, ricostruire incidenti aperti, outbox e ricevute. Prima di qualsiasi escalation remota scaduta, ottenere un assessment aggiornato. Se il rischio non è rivalutabile, registrare monitoraggio compromesso e applicare una policy prudenziale validata, senza assumere risoluzione.

## 11. Falsi allarmi e fatigue

Ridurre rumore senza mascherare rischi:

- Raggruppare notifiche ripetute dello **stesso** incidente.
- Distinguere `WARNING` per batteria bassa da `CRITICAL` per rischio confermato.
- Debounce solo per eventi tecnici intermittenti e solo quando non ritarda un rischio confermato.
- Usare messaggi specifici: “Connessione persa mentre il sensore segnalava presenza” anziché “Bambino abbandonato” senza prove.
- Consentire snooze temporaneo soltanto per warning non critici, con limite e scadenza visibile.
- Misurare tasso di falsi allarmi, ritardo di rilevamento e tasso di notifiche non consegnate durante i test.

Non ottimizzare il numero di allarmi a scapito dei falsi negativi. Le scelte di soglia richiedono hazard analysis e test su dispositivi reali.

## 12. Multi-device e multi-caregiver

Ogni dispositivo genera incidenti separati. La UI può mostrare una vista aggregata, ma non deve perdere `deviceId`, causa e stato.

Per più caregiver:

- Distinguere proprietario/configuratore da persona attualmente responsabile del viaggio; non inferire responsabilità dalla sola vicinanza BLE.
- Non inviare automaticamente avvisi a tutti i telefoni associati senza regole di ownership, consenso e gestione della privacy.
- Una conferma su un telefono non equivale a risoluzione fisica su un altro.
- Connettività concorrente BLE e consegna remota richiedono prove per modello/firmware.

Le regole di coordinamento tra caregiver restano aperte per una RFC dedicata.

## 13. Contratto Kotlin del motore

```kotlin
interface AlarmPolicyEngine {
    fun reduce(
        previous: AlarmPolicyState,
        input: AlarmInput,
        now: MonotonicInstant,
        policy: AlarmPolicyConfig
    ): AlarmReduction
}

sealed interface AlarmInput {
    data class AssessmentChanged(val assessment: SafetyAssessment) : AlarmInput
    data class UserAction(val action: AlarmUserAction) : AlarmInput
    data class DeliveryResult(val receipt: DeliveryReceipt) : AlarmInput
    data class DeadlineReached(val stepId: String) : AlarmInput
    data object RuntimeRecovered : AlarmInput
}

data class AlarmReduction(
    val state: AlarmPolicyState,
    val intents: List<AlarmIntent>,
    val audit: List<AlarmAuditRecord>
)
```

`AlarmPolicyEngine` è puro e non dipende da Android. Il runtime serializza input, persiste stato e outbox e solo dopo esegue gli effetti. I tipi `AlarmPolicyState`, `AlarmPolicyConfig`, `AlarmAuditRecord` e `MonotonicInstant` saranno definiti nel modulo `core-alarm` con schema versionato; questo frammento è un contratto, non codice compilabile standalone.

## 14. Policy configurabile e limiti

```kotlin
data class AlarmPolicyConfig(
    val version: String,
    val steps: List<EscalationStep>,
    val remoteEscalationEnabled: Boolean,
    val warningSnoozeMaxMs: Long,
    val requireFreshEvidenceForResolution: Boolean = true
)
```

**Non configurabili dall'utente in modo da compromettere la sicurezza:** disattivazione silenziosa di `CRITICAL`, risoluzione senza evidenza, soppressione permanente della perdita di monitoraggio, rimozione dei log di un incidente attivo. Le preferenze possono modificare canali secondari e testi, nei limiti della piattaforma, senza promettere bypass di DND o volume.

## 15. Audit e privacy

Ogni incidente conserva:

- Motivo e revisione dell'assessment che lo ha generato.
- Timestamp monotono e ora civile solo per visualizzazione.
- Stato e severità con cronologia delle transizioni.
- Azioni utente con tipo e momento, senza presumere che l'utente abbia verificato fisicamente il bambino.
- Intenzioni, tentativi, ricevute e failure code dei canali.
- Versione della policy e dell'adattatore.

Dati locali minimizzati. Posizione e numeri dei contatti solo se necessari per escalation esplicitamente attivata; cifratura e retention da definire. Evitare nomi di bambini, numeri e coordinate nei log diagnostici di default.

## 16. Test di accettazione

| ID | Scenario | Risultato atteso |
|---|---|---|
| ALM-T01 | Separazione confermata con presenza validata | `CRITICAL` immediato |
| ALM-T02 | BLE perso con ultima presenza positiva | `WARNING` urgente, non abbandono certo |
| ALM-T03 | BLE perso senza presenza nota | Warning per `MONITORING_LOST` |
| ALM-T04 | `Acknowledge` su `CRITICAL` | Rischio ancora aperto |
| ALM-T05 | `SnoozeWarning` su `CRITICAL` | Rifiutato |
| ALM-T06 | `SnoozeWarning` su warning | Limitato e tracciato |
| ALM-T07 | Riconnessione BLE | Non risolve incidente critico |
| ALM-T08 | Nuova prova di risoluzione | Transizione secondo policy profilo |
| ALM-T09 | Due assessment identici | Nessun doppio incidente |
| ALM-T10 | Stesso step ritentato | Stessa idempotency key |
| ALM-T11 | Nuova escalation | Nuova chiave, stesso incidente |
| ALM-T12 | Provider remoto timeout incerto | `UNKNOWN`, nessun reinvio cieco |
| ALM-T13 | Notifiche Android negate | `BLOCKED`, protezione compromessa |
| ALM-T14 | `notify()` chiamato | Non marcare “utente avvisato” |
| ALM-T15 | Riavvio con incidente aperto | Ripristino, nessuna auto-risoluzione |
| ALM-T16 | Deadline scaduta durante crash | Rivalutare prima di inviare remoto |
| ALM-T17 | Due seggiolini | Incidenti e destinatari isolati |
| ALM-T18 | Severità sale WARNING→CRITICAL | Allarme urgente non soppresso da dedup |
| ALM-T19 | Incidente risolto, nuovo rischio | Nuovo incident ID |
| ALM-T20 | Batteria bassa + rischio confermato | Priorità al rischio critico |
| ALM-T21 | Assenza Internet | Allarme locale ancora richiesto |
| ALM-T22 | Utente non ha configurato contatti | Nessuna escalation remota implicita |
| ALM-T23 | Temperatura alta senza prova presenza | Non dichiarare abbandono certo |
| ALM-T24 | Clip aperta senza prova rimozione | Nessuna risoluzione automatica certa |

Testare inoltre sequenze casuali con clock virtuale, crash tra commit e consegna, retry e fallimenti dei provider. Misurare separatamente **detection latency**, **intent latency**, **platform acceptance** e **human acknowledgement**, senza confonderli.

## 17. Esempi di sequenze

### A. Allarme critico e presa visione

```text
00:00 Assessment DANGER validato     -> incidente I-1 OPEN / CRITICAL
00:00 AlarmIntent LOCAL_AUDIO        -> outbox persistita
00:01 Receipt ACCEPTED_BY_PLATFORM   -> consegna umana NON provata
00:05 User Acknowledge               -> I-1 ACKNOWLEDGED, rischio attivo
00:10 Deadline locale                -> policy rivaluta; può reiterare
00:30 Deadline remoto                -> solo se ancora attivo e configurato
00:40 Nuova evidenza valida          -> RESOLUTION_PENDING / RESOLVED secondo profilo
```

### B. Disconnessione ambigua

```text
00:00 SeatLoad LOAD_DETECTED         -> MONITORING
00:20 Link DISCONNECTED              -> ATTENTION_REQUIRED
00:20 Incident I-2 WARNING           -> testo: monitoraggio perso con presenza precedente
00:25 Link CONNECTED                 -> nessuna risoluzione automatica
00:26 Nuova osservazione valida      -> rivalutazione; chiusura solo se giustificata
```

### C. Crash durante escalation

```text
00:00 Incident I-3 OPEN              -> outbox step locale salvato
00:01 Processo terminato             -> consegna non garantita
00:45 Processo ripristinato          -> carica I-3 e outbox
00:46 Assessment aggiornato          -> verifica rischio prima di step remoto
00:47 Tentativo remoto condizionale  -> registra risultato o UNKNOWN
```

## 18. Decisioni proposte

1. **Incident-centric:** un incidente per episodio, con revisione e cause, non una notifica per evento BLE.
2. **Safety-first:** `ACKNOWLEDGED` e `DELIVERED` non significano `RESOLVED`.
3. **Local-first:** allarme locale prioritario, remoto opzionale e separato.
4. **Outbox idempotente:** persistente, con ricevute esplicite e gestione dell'incertezza.
5. **No blind escalation:** ogni step rivaluta il rischio prima dell'invio.
6. **No false guarantees:** Android e provider remoti non garantiscono percezione umana dell'avviso.

## 19. Questioni aperte per RFC-005 e RFC-006

- Mappatura concreta su NotificationChannel, permessi, foreground service e limiti Android per versione/OEM.
- Progettazione del provider remoto e consenso/gestione contatti; costi e privacy.
- Politiche di risoluzione per pad, clip e hardware con allarme autonomo.
- Definizione di tempi e soglie solo dopo hazard analysis e test.
- Valutazione di conformità del sistema integrato secondo D.M. 122/2019 e Allegato A.
- Test end-to-end con telefoni reali, schermo spento, DND, battery saver, force-stop e riavvio.

## Riferimenti

- RFC-001: OpenNest Safety Model.
- RFC-002: OpenNest Device Capability Model.
- RFC-003: OpenNest Observation Lifecycle & Safety Evaluation.
- [Android: notification runtime permission](https://developer.android.com/develop/ui/compose/notifications/notification-permission?hl=it)
- [Android: BLE background](https://developer.android.com/develop/connectivity/bluetooth/ble/background?hl=it)
- [Android: Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
- [D.M. 2 ottobre 2019 n. 122](https://www.normattiva.it/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=2019-10-23&atto.codiceRedazionale=19G00130&tipoDettaglio=singolavigenza&classica=true&dataVigenza=01/07/2025&generaTabId=true&bloccoAggiornamentoBreadCrumb=true&title=lbl.dettaglioAtto)
