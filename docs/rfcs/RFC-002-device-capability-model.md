# OpenNest RFC-002: Device Capability Model

**Status:** Draft 0.1  
**Project:** Nido / OpenNest  
**Scope:** Modello universale di capacità, osservazioni e contratti per adattatori hardware  
**Dependencies:** RFC-001 Safety Model  
**Date:** 2026-12-19

## 1. Obiettivo

Definire un contratto Kotlin stabile tra hardware proprietario e OpenNest Core. Il contratto deve rappresentare **che cosa misura un dispositivo**, **quali dati l'adattatore può davvero leggere** e **quali dati sono attualmente affidabili**. Non deve fingere che una clip chiusa equivalga a un bambino presente.

### Non-obiettivi

- Decodificare in questa RFC protocolli proprietari di Chicco, Qshino o altri.
- Definire soglie certificate per l'allarme o dichiarare conformità normativa.
- Sostituire il Safety Assessment o implementare le notifiche Android.
- Imporre Bluetooth come unico trasporto.

## 2. Decisioni normative

- **MUST:** il Core non accetta `SAFE`/`DANGER` dichiarati dagli adattatori; riceve osservazioni e le valuta.
- **MUST:** distinguere capacità fisiche dichiarate, dati accessibili, dati validati in laboratorio e disponibilità runtime.
- **MUST:** ogni osservazione contiene device ID, origine, tempo di ricezione, sequenza o identificativo, qualità e semantica.
- **MUST:** `UNKNOWN` non si converte in `EMPTY`; una perdita di connessione non è un evento di assenza.
- **MUST:** i dati dopo riavvio sono considerati storici finché non sono rivalidati.
- **MUST:** gli adattatori sconosciuti o non validati non sono presentati come protezione operativa.
- **SHOULD:** conservare il raw payload in diagnostica opt-in e minimizzata, senza dati personali, quando consentito.
- **SHOULD:** testare eventi fuori ordine, duplicati, timeout, reboot, cambio firmware e connessioni multiple.

## 3. Tassonomia delle capacità

### 3.1 PhysicalSignal

| Codice | Semantica | Esempio |
|---|---|---|
| `SEAT_OCCUPANCY` | Sensore rileva un carico/presenza sulla seduta | Qshino, Tippy Pad |
| `RESTRAINT_CLOSURE` | Clip o fibbia chiusa/aperta | Chicco Easy-Tech, Memo Clip |
| `AMBIENT_TEMPERATURE` | Temperatura locale | Cybex SensorSafe |
| `MOTION` | Movimento rilevato | Dispositivi futuri |
| `VEHICLE_IGNITION` | Stato quadro/motore | Sistemi veicolo |
| `VEHICLE_DOOR` | Stato porta | Sistemi veicolo |
| `DEVICE_BATTERY` | Stato batteria dispositivo | Molti sensori BLE |
| `DEVICE_SELF_TEST` | Diagnostica interna | Se supportata |
| `DEVICE_LOCAL_ALARM` | Allarme autonomo generato dall'hardware | Ricevitori/centraline |

`SEAT_OCCUPANCY` significa *carico o presenza inferita dal sensore*, non identità certa del bambino. `RESTRAINT_CLOSURE` non significa presenza fisica.

### 3.2 Transport

`BLE_GATT`, `BLE_ADVERTISING`, `BLUETOOTH_CLASSIC`, `USB`, `LOCAL_BRIDGE`, `VENDOR_API`, `OTHER`.

Il trasporto può essere multiplo. Il supporto BLE non prova che un dato sia leggibile: autenticazione, cifratura e formati proprietari possono impedirlo.

### 3.3 CapabilityAccess

| Stato | Significato |
|---|---|
| `DECLARED` | Capacità documentata dal produttore, non verificata nell'adattatore |
| `DISCOVERED` | Segnale identificato durante analisi tecnica |
| `READABLE` | L'adattatore riesce a produrre osservazioni |
| `TESTED` | Lettura verificata con test ripetibili su modello/firmware indicati |
| `UNAVAILABLE` | Non accessibile nella configurazione attuale |

`TESTED` non significa certificato o sicuro per uso reale. La disponibilità runtime è separata dal livello di evidenza.

## 4. Modello Kotlin proposto

Codice illustrativo per `:opennest:core-api`, senza dipendenze Android:

```kotlin
@JvmInline value class DeviceId(val value: String)
@JvmInline value class AdapterId(val value: String)

enum class PhysicalSignal {
    SEAT_OCCUPANCY, RESTRAINT_CLOSURE, AMBIENT_TEMPERATURE,
    MOTION, VEHICLE_IGNITION, VEHICLE_DOOR,
    DEVICE_BATTERY, DEVICE_SELF_TEST, DEVICE_LOCAL_ALARM
}

enum class Transport {
    BLE_GATT, BLE_ADVERTISING, BLUETOOTH_CLASSIC,
    USB, LOCAL_BRIDGE, VENDOR_API, OTHER
}

enum class CapabilityAccess {
    DECLARED, DISCOVERED, READABLE, TESTED, UNAVAILABLE
}

enum class RuntimeAvailability {
    AVAILABLE, DEGRADED, UNAVAILABLE, UNKNOWN
}

data class CapabilityDescriptor(
    val signal: PhysicalSignal,
    val access: CapabilityAccess,
    val availability: RuntimeAvailability,
    val limitations: Set<String> = emptySet()
)

data class DeviceDescriptor(
    val deviceId: DeviceId,
    val adapterId: AdapterId,
    val manufacturer: String,
    val model: String,
    val firmwareVersion: String?,
    val transports: Set<Transport>,
    val capabilities: List<CapabilityDescriptor>,
    val protocolRevision: String?,
    val adapterVersion: String
)
```

Il catalogo statico descrive le capacità note; `RuntimeAvailability` viene aggiornato quando cambiano permessi, connessione, batteria o salute del sensore. Il Core non deve assumere che `TESTED` implichi `AVAILABLE`.

## 5. Tipi di osservazione

Per evitare un `Boolean occupied` ambiguo, gli eventi sono tipizzati:

```kotlin
sealed interface SignalValue {
    data class SeatLoad(val state: LoadState) : SignalValue
    data class Restraint(val state: ClosureState) : SignalValue
    data class TemperatureCelsius(val value: Double) : SignalValue
    data class BatteryPercent(val value: Int) : SignalValue
    data class VehicleIgnition(val on: Boolean) : SignalValue
    data class VehicleDoor(val open: Boolean) : SignalValue
    data class Motion(val detected: Boolean) : SignalValue
    data class SelfTest(val passed: Boolean) : SignalValue
    data class LocalAlarm(val active: Boolean) : SignalValue
}

enum class LoadState { LOAD_DETECTED, NO_LOAD, UNKNOWN }
enum class ClosureState { CLOSED, OPEN, UNKNOWN }
enum class ObservationQuality { DIRECT, INFERRED, DEGRADED, INVALID }

data class DeviceObservation(
    val observationId: String,
    val deviceId: DeviceId,
    val signal: PhysicalSignal,
    val value: SignalValue,
    val receivedElapsedRealtimeMs: Long,
    val bootSessionId: String,
    val deviceSequence: Long?,
    val quality: ObservationQuality,
    val source: String
)
```

### Validazioni obbligatorie

- `BatteryPercent` in `0..100`; temperatura finita e entro range fisicamente plausibile definito dall'adattatore; mai NaN.
- Il tipo `SignalValue` deve corrispondere a `PhysicalSignal`.
- Non accettare `INVALID` per aggiornare lo stato corrente.
- Rifiutare duplicati per `observationId` e sequenze precedenti quando la sequenza è attendibile.
- `receivedElapsedRealtimeMs` deve essere acquisito al confine del Core usando l'orologio monotono locale, **non** fornito liberamente dal produttore.
- Un eventuale timestamp del dispositivo resta separato, con accuratezza e sincronizzazione esplicite.
- `bootSessionId` impedisce di confrontare direttamente timestamp monotoni di sessioni di avvio diverse.

## 6. Eventi di trasporto e salute

La connessione non è un segnale di occupazione:

```kotlin
sealed interface AdapterEvent {
    data class Observation(val data: DeviceObservation) : AdapterEvent
    data class LinkChanged(
        val deviceId: DeviceId,
        val state: LinkState,
        val reason: LinkReason
    ) : AdapterEvent
    data class CapabilityChanged(
        val deviceId: DeviceId,
        val signal: PhysicalSignal,
        val availability: RuntimeAvailability
    ) : AdapterEvent
    data class Fault(
        val deviceId: DeviceId,
        val code: FaultCode,
        val recoverable: Boolean
    ) : AdapterEvent
}

enum class LinkState { CONNECTING, CONNECTED, DISCONNECTED, UNAVAILABLE }
enum class LinkReason { EXPECTED, TIMEOUT, RADIO_OFF, PERMISSION_DENIED, DEVICE_ERROR, UNKNOWN }
enum class FaultCode { AUTH_FAILED, PROTOCOL_ERROR, BATTERY_LOW, SENSOR_ERROR, UNSUPPORTED_FIRMWARE, UNKNOWN }
```

Ogni evento viene avvolto dal runtime in un envelope con ordine di ricezione, ID e timestamp monotono. Il Core conserva l'ultima osservazione positiva come *storia*, non come prova corrente dopo perdita di monitoraggio.

## 7. Contratto adattatore

```kotlin
interface OpenNestDeviceAdapter {
    val adapterId: AdapterId
    fun supports(manufacturer: String, model: String, firmware: String?): Boolean
    suspend fun describe(deviceId: DeviceId): DeviceDescriptor
    fun events(deviceId: DeviceId): kotlinx.coroutines.flow.Flow<AdapterEvent>
    suspend fun connect(deviceId: DeviceId): ConnectResult
    suspend fun disconnect(deviceId: DeviceId)
}

sealed interface ConnectResult {
    data object Connected : ConnectResult
    data class Unavailable(val reason: String) : ConnectResult
    data class Failed(val reason: String) : ConnectResult
}
```

Il Core non gestisce direttamente Bluetooth, permessi Android, UI o credenziali. L'adattatore non può risolvere allarmi o dichiarare `SAFE`. Il lifecycle di `events()` e la concorrenza multi-client richiedono una specifica implementativa successiva.

## 8. Regole di inferenza del Safety Model

| Evidenza | Conclusione consentita | Conclusione vietata |
|---|---|---|
| `SeatLoad(LOAD_DETECTED)` fresco e valido | Seduta occupata secondo il sensore | Identità del bambino certa |
| `SeatLoad(NO_LOAD)` fresco e valido | Nessun carico secondo il sensore | Bambino sicuramente fuori dal veicolo |
| `Restraint(CLOSED)` | Clip chiusa | Bambino presente |
| `Restraint(OPEN)` | Clip aperta | Bambino assente |
| `LinkChanged(DISCONNECTED)` | Monitoraggio remoto perso | Seduta vuota / abbandono certo |
| Temperatura elevata | Ambiente potenzialmente pericoloso | Bambino presente, senza altra evidenza |
| `LocalAlarm(active=true)` | Hardware segnala allarme | Validità universale del motivo senza documentazione |

L'interpretazione dipende da qualità, freschezza, affidabilità dell'adattatore e segnali incrociati. I timeout saranno definiti in RFC separata e validati su hardware reale.

## 9. Profili minimi

| Profilo | Requisiti dati | Uso previsto |
|---|---|---|
| `OCCUPANCY_SENSOR` | `SEAT_OCCUPANCY` READABLE/TESTED | Pad a pressione |
| `RESTRAINT_SENSOR` | `RESTRAINT_CLOSURE` READABLE/TESTED | Clip intelligente |
| `ENVIRONMENT_SENSOR` | `AMBIENT_TEMPERATURE` READABLE/TESTED | Informazione supplementare |
| `AUTONOMOUS_ALARM` | `DEVICE_LOCAL_ALARM` READABLE/TESTED o ricevitore indipendente | Integrazione con sistemi autonomi |
| `RESEARCH_ONLY` | Nessun segnale validato | Diagnostica, non monitoraggio di sicurezza |

Il profilo è una classificazione tecnica, non un livello di conformità. Un dispositivo può appartenere a più profili.

## 10. Esempi di mapping

### Chicco BebèCare Easy-Tech

- Hardware documentato: chiusura clip, batteria, Bluetooth.
- Mapping candidato: `RESTRAINT_CLOSURE`, `DEVICE_BATTERY`, eventi link.
- Accesso OpenNest: **DECLARED** finché non si decodifica e testa il protocollo.
- Non emettere `SeatLoad(LOAD_DETECTED)` sulla sola chiusura.

### Qshino

- Hardware documentato: sensore peso, BLE, batteria.
- Mapping candidato: `SEAT_OCCUPANCY`, `DEVICE_BATTERY`, eventi link.
- Accesso OpenNest: **DECLARED** fino a verifica su dispositivo reale.

### Cybex SensorSafe

- Hardware documentato: clip, temperatura, tempo di permanenza e avvisi.
- Mapping candidato: `RESTRAINT_CLOSURE`, `AMBIENT_TEMPERATURE`, eventuali eventi locali se leggibili.
- La durata di permanenza è preferibilmente derivata nel Core da osservazioni attendibili, se disponibili.

## 11. Compatibilità, versione e provenienza

Ogni integrazione pubblicata deve indicare:

- Produttore, modello esatto, hardware revision, firmware.
- Versione adattatore, commit di test e versione Android/SDK.
- Segnali documentati, leggibili, testati, indisponibili.
- Requisiti di pairing, autenticazione, rete e dipendenze dall'app originale.
- Prove riproducibili, casi negativi, limiti, stato della validazione.
- Eventuale incompatibilità tra app proprietaria e OpenNest con connessione simultanea.

Stati di supporto proposti: `RESEARCH`, `EXPERIMENTAL`, `VALIDATED_LAB`, `RELEASE_CANDIDATE`. Nessuno di questi stati equivale automaticamente a conformità normativa.

## 12. Test di accettazione RFC-002

- CAP-01: clip chiusa non produce occupazione fisica.
- CAP-02: disconnessione dopo presenza positiva produce perdita monitoraggio, non `EMPTY`.
- CAP-03: osservazione invalida o batteria fuori range viene scartata.
- CAP-04: evento duplicato non altera due volte lo stato.
- CAP-05: evento con sequenza obsoleta non sovrascrive dato recente.
- CAP-06: reboot invalida la freschezza delle osservazioni persistite.
- CAP-07: capacità dichiarata ma non leggibile non abilita il monitoraggio.
- CAP-08: revoca permesso BLE produce `UNAVAILABLE` senza falsi eventi di assenza.
- CAP-09: due dispositivi conservano ID, sequenze e osservazioni indipendenti.
- CAP-10: firmware sconosciuto viene classificato `RESEARCH_ONLY` o degradato secondo policy.
- CAP-11: temperatura NaN/Infinity non viene accettata.
- CAP-12: allarme hardware non viene silenziato implicitamente dalla riconnessione.

## 13. Struttura suggerita del repository

```text
opennest/
  core-api/
    src/main/kotlin/.../capability/
    src/main/kotlin/.../observation/
    src/main/kotlin/.../adapter/
  core-safety/
  transport-ble/
  adapters/
    simulator/
    chicco-bebecare/       # ricerca, non compatibile ancora
    qshino/                # ricerca, non compatibile ancora
  test-fixtures/
docs/
  rfcs/RFC-001-safety-model.md
  rfcs/RFC-002-device-capability-model.md
  devices/
```

## 14. Questioni aperte

1. Definire in RFC-003 la policy di freschezza per segnale e la semantica dopo reboot.
2. Stabilire come rappresentare una stima di presenza derivata da più segnali senza attribuirla falsamente all'hardware.
3. Specificare ownership del device, gestione di più caregiver e conflitti di connessione BLE.
4. Definire test su telefoni Android e modalità di verifica della consegna dell'allarme.
5. Valutare requisiti normativi italiani D.M. 122/2019 e validazione dell'insieme hardware/software prima dell'uso reale.

## 15. Decisione richiesta

**Proposta da adottare:** API capability-based, tipizzate, con distinzione netta tra capacità fisiche, accessibilità e disponibilità runtime. Avviare l'implementazione con `SimulatorAdapter`, un `RestraintAdapter` simulato e un `OccupancyAdapter` simulato prima di integrare hardware reale.

## Riferimenti

- [Chicco BebèCare Easy-Tech](https://www.chicco.it/prodotti/in-auto-e-a-passeggio/in-auto/accessori-viaggio/chicco-beb%C3%A8care-easy-tech-8058664124817-00079463100000.html)
- [Qshino](https://qshino.it/)
- [Cybex SensorSafe](https://www.cybex-online.com/it/it/sensorsafe-safety-kit.html)
- [Android Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
- [Android BLE background](https://developer.android.com/develop/connectivity/bluetooth/ble/background?hl=it)
- [D.M. 122/2019](https://www.normattiva.it/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=2019-10-23&atto.codiceRedazionale=19G00130&tipoDettaglio=singolavigenza&classica=true&dataVigenza=01/07/2025&generaTabId=true&bloccoAggiornamentoBreadCrumb=true&title=lbl.dettaglioAtto)
