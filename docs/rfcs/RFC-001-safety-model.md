# OpenNest Safety Model

**RFC-001 | Versione 0.1 | Draft**

> Documento di archivio della proposta discussa. Le soglie temporali sono ipotesi di test, non parametri di sicurezza validati. Nido non deve essere usata come unica protezione prima di validazione tecnica e normativa.

## 1. Principi

| ID | Principio | Descrizione |
|---|---|---|
| SAF-001 | Fail-safe | In caso di incertezza, non dichiarare una situazione sicura senza prove |
| SAF-002 | Hardware agnostic | Nessuna logica di sicurezza del produttore nel Core |
| SAF-003 | Event-driven | Cambiamenti basati su eventi identificabili |
| SAF-004 | Deterministic | Stesso stato + stessi eventi = stesso risultato |
| SAF-005 | Observable | Decisioni spiegabili e verificabili |
| SAF-006 | Offline-first | Allarmi locali indipendenti da Internet |

## 2. Dimensioni indipendenti

```kotlin
enum class OccupancyState { OCCUPIED, EMPTY, UNKNOWN }
enum class ConnectionState { CONNECTED, CONNECTING, DISCONNECTED, UNAVAILABLE }
enum class JourneyState { INACTIVE, ACTIVE, ENDING, UNKNOWN }
enum class AlarmState { IDLE, WARNING, CRITICAL, ACKNOWLEDGED, RESOLVED }
```

Non confondere presenza, connessione, viaggio e allarme. `UNKNOWN` non equivale a `EMPTY`. La disconnessione non dimostra che il bambino sia stato rimosso.

## 3. Evidenze e freschezza

```kotlin
data class OccupancyObservation(
    val state: OccupancyState,
    val observedAt: Long,
    val source: String
)
```

Distinguere ultimo stato osservato, stato corrente validato e stato sconosciuto. Usare un orologio monotono per i timeout in esecuzione. Dopo riavvio, trattare con prudenza le osservazioni persistite.

## 4. Stato complessivo

```kotlin
enum class SafetyStatus {
    NOT_MONITORING, SAFE, MONITORING,
    ATTENTION_REQUIRED, DANGER, MONITORING_LOST
}
```

| Situazione | Valutazione |
|---|---|
| Presenza confermata e monitoraggio operativo | MONITORING |
| Assenza confermata, dato recente | SAFE, nel senso limitato del modello |
| Presenza confermata e allontanamento confermato | DANGER |
| Presenza nell'ultima osservazione, connessione persa | ATTENTION_REQUIRED o DANGER secondo evidenze |
| Connessione persa, presenza sconosciuta | MONITORING_LOST |
| Bluetooth o permessi disabilitati | MONITORING_LOST; avviso urgente se ultima presenza positiva |

`SAFE` non è una garanzia assoluta di sicurezza.

## 5. Capacità hardware

```kotlin
enum class DeviceCapability {
    OCCUPANCY_DETECTION, CONNECTION_MONITORING,
    MOTION_DETECTION, RESTRAINT_DETECTION,
    BATTERY_MONITORING, VEHICLE_STATE
}
```

L'adattatore dichiara ciò che sa osservare. Il Core valuta le evidenze; non deve accettare un generico `SAFE` dichiarato dal dispositivo.

## 6. Alarm Engine

Pipeline: osservazioni normalizzate → validazione/freschezza → Safety Assessment → Alarm Policy → Alarm Delivery.

| Livello | Azione |
|---|---|
| INFO | Aggiornamento interfaccia |
| WARNING | Notifica e avviso |
| CRITICAL | Allarme locale urgente |
| EMERGENCY | Escalation configurata per rischio persistente |

Soglie *sperimentali*, da validare: 0 secondi per rischio confermato; 3 secondi per brevi interruzioni BLE; escalation dopo 10 e 30 secondi. Non ritardare allarmi già confermati a causa del debounce.

## 7. Conferma vs risoluzione

```kotlin
sealed interface AlarmAction {
    data object Acknowledge : AlarmAction
    data object Snooze : AlarmAction
    data object Resolve : AlarmAction
}
```

Acknowledgement significa presa visione, non rimozione del rischio. Niente snooze per allarmi critici; la risoluzione richiede evidenze verificabili.

## 8. Guasti

- Bluetooth disattivato / permessi revocati: monitoraggio non disponibile.
- Batteria esaurita: avviso e possibile perdita di monitoraggio.
- App terminata o telefono riavviato: recupero prudenziale quando Android lo consente.
- Notifiche disabilitate: protezione compromessa.
- Connessione intermittente: debounce e timeout da validare.
- Eventi invalidi o vecchi: scarto e diagnostica.

Android impone restrizioni ai servizi in background e richiede autorizzazioni per Bluetooth e notifiche.

## 9. Contratto adattatori preliminare

```kotlin
interface OpenNestDeviceAdapter {
    val deviceId: String
    val capabilities: Set<DeviceCapability>
    val events: kotlinx.coroutines.flow.Flow<DeviceEvent>
    suspend fun connect()
    suspend fun disconnect()
}

sealed interface DeviceEvent {
    data class OccupancyChanged(val occupied: Boolean) : DeviceEvent
    data object ConnectionLost : DeviceEvent
    data object ConnectionRestored : DeviceEvent
    data class BatteryChanged(val percentage: Int) : DeviceEvent
}
```

L'API è concettuale: va estesa con timestamp, provenienza, validità e identificativi.

## 10. Invarianti

- INV-001: disconnessione ≠ passaggio da OCCUPIED a EMPTY.
- INV-002: assenza di eventi ≠ prova di assenza.
- INV-003: acknowledgement ≠ risoluzione di un allarme critico.
- INV-004: osservazioni obsolete non sovrascrivono quelle più recenti.
- INV-005: non dichiarare monitoraggio operativo se mancano capacità o permessi.
- INV-006: ogni allarme conserva il motivo di attivazione.
- INV-007: un dispositivo con dati insufficienti non viene presentato come pienamente protetto.
- INV-008: perdita del monitoraggio durante possibile occupazione non può diventare silenziosamente SAFE.

## 11. Test iniziali

T01 presenza rilevata; T02 rimozione confermata; T03 disconnessione con presenza; T04 disconnessione dopo assenza confermata; T05 Bluetooth spento; T06 riconnessione; T07 batteria esaurita; T08 acknowledgement; T09 evento obsoleto; T10 due seggiolini; T11 riavvio app; T12 notifiche revocate. Aggiungere property-based testing.

## 12. Normativa

Per l'Italia verificare D.M. 2 ottobre 2019 n. 122 e Allegato A. La compatibilità software non implica automaticamente la conformità dell'insieme hardware/software. Non sostituire l'app originale in uso di sicurezza senza validazione.

## 13. Decisione proposta

Supportare sia dispositivi che generano allarmi propri sia dispositivi che forniscono soltanto osservazioni di presenza/connessione. Per questi ultimi OpenNest può derivare il rischio, ma deve dichiarare l'incertezza e non equiparare perdita BLE ad abbandono certo.

## Riferimenti

- [D.M. 122/2019, Normattiva](https://www.normattiva.it/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=2019-10-23&atto.codiceRedazionale=19G00130&tipoDettaglio=singolavigenza&classica=true&dataVigenza=01/07/2025&generaTabId=true&bloccoAggiornamentoBreadCrumb=true&title=lbl.dettaglioAtto)
- [Android BLE background](https://developer.android.com/develop/connectivity/bluetooth/ble/background?hl=it)
- [Android Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
- [Android notification permission](https://developer.android.com/develop/ui/compose/notifications/notification-permission?hl=it)
