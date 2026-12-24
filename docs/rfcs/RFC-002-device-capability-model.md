# OpenNest RFC-002: Device Capability Model

**Stato:** Accepted 0.2 (2026-12-22)
**Progetto:** Nido / OpenNest
**Data:** 2026-12-21
**Dipende da:** RFC-001
**Ambito:** segnali, capacità, profili di dispositivo, osservazioni, eventi e contratto tra adattatori, Core e trasporto.

## 1. Obiettivo

Definire un contratto Kotlin stabile tra hardware proprietario e OpenNest Core. Il contratto rappresenta:

- **che cosa misura un dispositivo**;
- **che cosa l'adattatore riesce davvero a leggere**;
- **con quale semantica temporale**;
- **che cosa è disponibile in questo momento**.

Non deve mai far passare una clip chiusa per un bambino presente.

### Non-obiettivi

- Decodificare in questa RFC protocolli proprietari: le conclusioni di protocollo arrivano dalla ricerca e si documentano nelle schede dispositivo.
- Definire soglie validate o dichiarare conformità normativa.
- Definire la valutazione del rischio (RFC-003) o la consegna degli allarmi (RFC-004, RFC-005).
- Supportare nella serie 0.x trasporti diversi da BLE GATT e dal simulatore. Gli altri trasporti sono censiti ma non specificati (§3.2).

## 2. Requisiti

| ID | Livello | Requisito |
|---|---|---|
| DEV-001 | MUST | Il Core non accetta valutazioni (`SafetyStatus`) dagli adattatori: riceve osservazioni ed eventi e li valuta. |
| DEV-002 | MUST | Sono distinti: livello di accesso di ogni capacità (§3.3), maturità del profilo (RFC-006 §6) e disponibilità a runtime (§6). |
| DEV-003 | MUST | Ogni osservazione accettata ha dispositivo, profilo, valore tipizzato e qualità. Il Core le aggiunge identificativo, sequenza d'ingresso, connessione e istante di ricezione (RFC-003 §5). Sequenza e chiave di deduplica del dispositivo sono presenti quando il protocollo le fornisce. |
| DEV-004 | MUST | `UNKNOWN` non si converte mai in `NO_LOAD`; una perdita di collegamento non è mai un'osservazione di assenza. |
| DEV-005 | MUST | Le osservazioni persistite sono storiche dopo un riavvio, finché non arriva una nuova lettura. |
| DEV-006 | MUST | Un profilo `RESEARCH_ONLY` (§9) non avvia sessioni di monitoraggio e non è presentato come protezione. |
| DEV-007 | MUST | L'istante di ricezione è assegnato dal Core con il clock monotono locale, mai dall'adattatore o dal dispositivo. |
| DEV-008 | MUST | Un profilo è idoneo al monitoraggio solo se lo stato del segnale primario si ottiene dopo **ogni** connessione, con una lettura o con un heartbeat. |
| DEV-009 | MUST | Gli adattatori non accedono alla radio: usano la porta di trasporto (§7.2). Connessione, permessi e radio appartengono al runtime di piattaforma. |
| DEV-010 | SHOULD | Il payload grezzo si conserva solo in diagnostica locale opt-in e minimizzata; non entra nelle esportazioni predefinite né in segnalazioni pubbliche. |
| DEV-011 | SHOULD | Testare eventi fuori ordine, duplicati, timeout, riavvio, cambio firmware e connessioni multiple. |
| DEV-012 | MUST | Il profilo dichiara se lo stato pubblicato alla connessione è un campione nuovo (`connectSampleFresh`). Finché non è provato al gate G0 vale `false`, e la prima lettura dopo una connessione non riduce il rischio (RFC-003 §4.2). |
| DEV-013 | MUST | Ogni evento di collegamento porta un `connectionId` monotono per dispositivo, assegnato dal runtime a ogni tentativo di connessione; il Core rifiuta gli eventi di una connessione superata (RFC-003 §5.2). |

## 3. Tassonomia

```kotlin
enum class PhysicalSignal {
    SEAT_OCCUPANCY, RESTRAINT_CLOSURE, DEVICE_BATTERY, DEVICE_LOCAL_ALARM, DEVICE_SELF_TEST,
    AMBIENT_TEMPERATURE, MOTION, VEHICLE_IGNITION, VEHICLE_DOOR
}

enum class Transport {
    BLE_GATT, BLE_ADVERTISING, BLUETOOTH_CLASSIC, USB, LOCAL_BRIDGE, VENDOR_API, SIMULATED, OTHER
}

enum class CapabilityAccess { DECLARED, DISCOVERED, READABLE, TESTED }   // ordine crescente
```

### 3.1 PhysicalSignal

| Codice | Semantica | Esempio di prodotto (MR-001) | Serie 0.x |
|---|---|---|---|
| `SEAT_OCCUPANCY` | Il sensore rileva un carico sulla seduta | Cuscini a pressione | Valutato |
| `RESTRAINT_CLOSURE` | Clip o fibbia chiusa o aperta | Clip su cinture | Valutato |
| `DEVICE_BATTERY` | Stato della batteria del dispositivo | Molti sensori BLE | Valutato |
| `DEVICE_LOCAL_ALARM` | Il dispositivo sta generando un proprio allarme | Ricevitori indipendenti | Valutato (§8) |
| `DEVICE_SELF_TEST` | Esito della diagnostica interna | Se supportata | Solo diagnostica |
| `AMBIENT_TEMPERATURE` | Temperatura locale | Clip con sensore di temperatura | Riservato |
| `MOTION` | Movimento rilevato | Dispositivi futuri | Riservato, senza `SignalValue` |
| `VEHICLE_IGNITION` | Stato del quadro o motore | Sistemi del veicolo | Riservato, senza `SignalValue` |
| `VEHICLE_DOOR` | Stato delle porte | Sistemi del veicolo | Riservato, senza `SignalValue` |

`SEAT_OCCUPANCY` significa *carico rilevato dal sensore*, non identità o presenza certa del bambino. `RESTRAINT_CLOSURE` non significa presenza fisica. I segnali «riservati» esistono nel tipo per stabilità dell'API, ma la serie 0.x li registra solo in diagnostica.

### 3.2 Transport

Un dispositivo può usare più trasporti. Il supporto BLE non prova che un dato sia leggibile: autenticazione, cifratura e formati proprietari possono impedirlo. Nella serie 0.x sono specificati solo `BLE_GATT` e `SIMULATED`. Per `BLE_ADVERTISING` manca ancora la semantica del collegamento (§14).

### 3.3 CapabilityAccess

Livello di evidenza **statico** per un segnale su un profilo, in ordine crescente:

| Livello | Significato |
|---|---|
| `DECLARED` | Documentato dal produttore, non verificato da OpenNest |
| `DISCOVERED` | Segnale individuato durante l'analisi tecnica |
| `READABLE` | L'adattatore produce osservazioni corrette in prove manuali |
| `TESTED` | Lettura verificata da test ripetibili su modello e firmware indicati |

Un segnale non accessibile semplicemente non compare tra le capacità del profilo. `TESTED` non significa validato per l'uso reale: la maturità del profilo è un concetto distinto (RFC-006 §6), così come la disponibilità a runtime (§6).

## 4. Profilo del dispositivo

Il profilo è il **metadato statico e versionato** che un adattatore dichiara per un modello e un intervallo di firmware. I valori derivano da prove documentate, non dal nome del marchio.

```kotlin
@JvmInline value class DeviceId(val value: String)    // generato da Nido a ogni associazione, mai il MAC, mai riusato
@JvmInline value class AdapterId(val value: String)
@JvmInline value class ProfileId(val value: String)   // es. "simulator-pad/1"

data class DeviceProfile(
    val profileId: ProfileId,
    val adapterId: AdapterId,
    val adapterVersion: String,
    val manufacturer: String,
    val model: String,
    val hardwareRevisions: Set<String>?,       // null = non identificate
    val firmwareVersions: Set<String>?,        // null = non identificate → RESEARCH_ONLY
    val transports: Set<Transport>,
    val transportRequirements: TransportRequirements,
    val primarySignal: PhysicalSignal?,        // SEAT_OCCUPANCY o RESTRAINT_CLOSURE; null = nessuno
    val capabilities: Map<PhysicalSignal, CapabilityDescriptor>,
    val temperatureRangeCelsius: TemperatureRange?,   // obbligatorio se AMBIENT_TEMPERATURE è tra le capacità
    val maturity: MaturityLevel,               // RFC-006 §6
    val limitations: Set<String> = emptySet()
)

data class CapabilityDescriptor(
    val access: CapabilityAccess,
    val semantics: ObservationSemantics
)

data class ObservationSemantics(
    val updateMode: UpdateMode,
    val heartbeatIntervalMs: Long?,            // obbligatorio se updateMode = HEARTBEAT
    val stateOnConnect: StateOnConnect,
    val ordering: OrderingGuarantee,
    val connectSampleFresh: Boolean            // DEV-012; false finché non è provato al G0
)

enum class UpdateMode { HEARTBEAT, ON_CHANGE, READ_ON_DEMAND }
enum class StateOnConnect { READ_AVAILABLE, SENT_ON_SUBSCRIBE, HEARTBEAT_ONLY, NOT_AVAILABLE }
enum class OrderingGuarantee { DEVICE_SEQUENCE, CONNECTION_ORDER, UNVERIFIED }

data class TemperatureRange(val minCelsius: Double, val maxCelsius: Double)

data class TransportRequirements(
    val requiresBonding: Boolean?,             // null = non verificato
    val addressRotation: AddressRotation,
    val advertisesWhenIdle: Boolean?,          // il sensore è rilevabile anche a seduta vuota?
    val maxConcurrentCentrals: Int?,           // coesistenza con l'app originale
    val requiresContinuousConnection: Boolean,
    val livenessProbe: CharacteristicRef?      // caratteristica da leggere per provare che risponde (RFC-005, AND-017); null = non verificata
)

enum class AddressRotation { NONE, RESOLVABLE, NON_RESOLVABLE, UNKNOWN }

enum class MaturityLevel {
    L0_RESEARCH, L1_PROTOCOL_EXPERIMENTAL, L2_FUNCTIONAL_LAB,
    L3_SYSTEM_VALIDATED, L4_RELEASE_APPROVED, SIMULATED
}

/** Unico predicato ammesso per la maturità operativa: SIMULATED non è mai operativo (INV-007). */
fun MaturityLevel.isOperational(): Boolean =
    this == MaturityLevel.L3_SYSTEM_VALIDATED || this == MaturityLevel.L4_RELEASE_APPROVED
```

Semantica di `UpdateMode`:

- `HEARTBEAT`: il dispositivo ripete lo stato a intervallo noto; il dato vale per un'età massima definita dalla policy per quel segnale (RFC-003 §4).
- `ON_CHANGE`: il dispositivo notifica **ogni** cambiamento su una connessione attiva. Il dato resta valido finché la connessione su cui è arrivato è ininterrotta (RFC-003 §4). È un'affermazione che va provata con test, non presunta; il runtime verifica la vitalità del collegamento (RFC-005, AND-017).
- `READ_ON_DEMAND`: lo stato si legge su richiesta; vale per un'età massima definita dalla policy.

`livenessProbe` indica una caratteristica leggibile, la cui lettura non cambia lo stato del dispositivo. Un profilo `ON_CHANGE` che non la dichiara non supera il gate G0, salvo che un'altra prova di risposta della periferica sia documentata: senza, una periferica bloccata resterebbe `CONNECTED` (H-25).

`SIMULATED` è riservato al simulatore e non è un livello di maturità: l'interfaccia lo mostra sempre come «simulazione». Un confronto per ordinale su `MaturityLevel` è vietato: si usa `isOperational()`.

### 4.1 Validazione del profilo

Un profilo che viola una di queste regole non è valido e il `Configure` che lo usa è rifiutato con `SCHEMA` (RFC-003 §12):

1. `primarySignal` è `SEAT_OCCUPANCY`, `RESTRAINT_CLOSURE` oppure `null`; se presente, compare tra le capacità.
2. Se seduta e ritenuta hanno entrambe accesso ≥ `READABLE`, il primario è `SEAT_OCCUPANCY`; la clip è supplementare.
3. `HEARTBEAT` richiede `heartbeatIntervalMs > 0`; `stateOnConnect = HEARTBEAT_ONLY` richiede `updateMode = HEARTBEAT`.
4. `AMBIENT_TEMPERATURE` tra le capacità richiede `temperatureRangeCelsius` con minimo minore del massimo.
5. I segnali riservati senza `SignalValue` non compaiono tra le capacità.

## 5. Osservazioni

Per evitare un `Boolean occupied` ambiguo i valori sono tipizzati, e il segnale si **deriva** dal tipo di valore: non può esistere un'osservazione con segnale e valore incoerenti.

```kotlin
sealed interface SignalValue {
    val signal: PhysicalSignal

    data class SeatLoad(val state: LoadState) : SignalValue {
        override val signal get() = PhysicalSignal.SEAT_OCCUPANCY
    }
    data class Restraint(val state: ClosureState) : SignalValue {
        override val signal get() = PhysicalSignal.RESTRAINT_CLOSURE
    }
    data class Battery(val low: Boolean, val percent: Int?) : SignalValue {
        override val signal get() = PhysicalSignal.DEVICE_BATTERY
    }
    data class LocalAlarm(val active: Boolean) : SignalValue {
        override val signal get() = PhysicalSignal.DEVICE_LOCAL_ALARM
    }
    data class SelfTest(val passed: Boolean) : SignalValue {
        override val signal get() = PhysicalSignal.DEVICE_SELF_TEST
    }
    data class TemperatureCelsius(val value: Double) : SignalValue {
        override val signal get() = PhysicalSignal.AMBIENT_TEMPERATURE
    }
}

enum class LoadState { LOAD_DETECTED, NO_LOAD, UNKNOWN }
enum class ClosureState { CLOSED, OPEN, UNKNOWN }
enum class ObservationQuality { DIRECT, INFERRED, DEGRADED }

data class DeviceObservation(
    val deviceId: DeviceId,
    val value: SignalValue,
    val quality: ObservationQuality,
    val deviceSequence: Long?,        // dal protocollo, se esiste; obbligatorio con DEVICE_SEQUENCE
    val deviceEpoch: String?,         // cambia quando la sequenza del dispositivo può ripartire
    val dedupKey: String?,            // unica per emissione del dispositivo, non per contenuto
    val deviceTimestamp: Long?        // millisecondi, origine definita dal dispositivo; solo informativo
)
```

L'adattatore **non** fornisce identificativo, istante di ricezione, connessione né sessione di boot: li assegna il Core all'ingresso (RFC-003 §5). Un dato che l'adattatore non riesce a decodificare non diventa un'osservazione: diventa un `Fault(PROTOCOL_ERROR)`.

Qualità:

- `DIRECT`: lettura diretta dello stato dal dispositivo.
- `INFERRED`: stato dedotto dall'adattatore, ad esempio da un pacchetto parziale.
- `DEGRADED`: lettura con un problema noto, ad esempio batteria critica.

Solo le osservazioni che soddisfano RFC-003 §4.2 (correnti, `DIRECT`, ordinate) possono **ridurre** il rischio, cioè chiudere una sessione, produrre `EMPTY_OBSERVED` o contribuire a risolvere un incidente. Le altre possono solo mantenerlo o aumentarlo.

`dedupKey` deve essere unica per **emissione**: due letture successive dello stesso stato hanno chiavi diverse. Una chiave derivata dal solo contenuto è vietata, perché scarterebbe la rilettura dopo una riconnessione (DEV-008). La proprietà va provata al gate G0.

### Validazioni d'ingresso

Regole complete in RFC-003 §5. In sintesi:

- `Battery.percent`, se presente, in `0..100`; altrimenti `OUT_OF_RANGE`.
- `TemperatureCelsius.value` finito e dentro `temperatureRangeCelsius`; NaN e infiniti sono `OUT_OF_RANGE`.
- Il segnale deve comparire tra le capacità del profilo associato al dispositivo (`SIGNAL_NOT_IN_PROFILE`).
- Con ordinamento `DEVICE_SEQUENCE` la sequenza è obbligatoria (`SCHEMA` se manca).
- Duplicati e sequenze obsolete si valutano **sulla connessione** e per segnale (RFC-003 §5.1).

## 6. Eventi

Gli eventi hanno **due fonti distinte**, che non si sovrappongono (INV-011):

```kotlin
// Prodotti dall'adattatore (protocollo).
sealed interface AdapterEvent {
    data class Observation(val data: DeviceObservation) : AdapterEvent
    data class CapabilityChanged(
        val deviceId: DeviceId,
        val signal: PhysicalSignal,
        val availability: RuntimeAvailability
    ) : AdapterEvent
    data class Fault(
        val deviceId: DeviceId,
        val code: FaultCode,
        val affectedSignals: Set<PhysicalSignal>,   // vuoto = tutti i segnali del profilo
        val recoverable: Boolean                    // solo diagnostico
    ) : AdapterEvent
}

// Prodotti dal runtime di piattaforma (radio, connessione, permessi).
sealed interface PlatformEvent {
    data class LinkChanged(
        val deviceId: DeviceId,
        val state: LinkState,
        val cause: LinkCause?,          // obbligatoria per DISCONNECTED e UNAVAILABLE
        val connectionId: Long          // DEV-013
    ) : PlatformEvent
    data class ConditionsChanged(val conditions: Set<PlatformCondition>) : PlatformEvent   // insieme completo
    data class MotionChanged(val motion: PhoneMotion) : PlatformEvent   // contesto di viaggio del telefono
}

/** Movimento del telefono, non del seggiolino. Solo una categoria: mai coordinate né velocità. */
enum class PhoneMotion { VEHICLE_MOVING, STATIONARY, ON_FOOT, UNKNOWN }

enum class RuntimeAvailability { AVAILABLE, DEGRADED, UNAVAILABLE }
enum class LinkState { CONNECTING, CONNECTED, DISCONNECTED, UNAVAILABLE }
enum class LinkCause { REQUESTED, TIMEOUT, RADIO_OFF, PERMISSION_DENIED, DEVICE_ERROR, UNKNOWN }
enum class FaultCode { AUTH_FAILED, PROTOCOL_ERROR, SENSOR_ERROR, UNSUPPORTED_FIRMWARE, SYNC_FAILED, UNKNOWN }
enum class PlatformCondition {
    RADIO_OFF, TRANSPORT_PERMISSION_MISSING,
    ALERT_PERMISSION_MISSING, ALERT_CHANNEL_BLOCKED,
    BACKGROUND_EXECUTION_RESTRICTED
}
```

- `LinkState.UNAVAILABLE`: la connessione non può nemmeno essere tentata (radio spenta, permesso mancante).
- `connectionId` identifica un tentativo di connessione. Per lo stesso id gli stati avanzano soltanto: `CONNECTING` → `CONNECTED` → `DISCONNECTED` o `UNAVAILABLE`. Un nuovo tentativo usa un id maggiore.
- `LinkCause` è **informativa** e serve all'audit e ai testi. Il Core classifica una perdita come *locale* solo quando la `PlatformCondition` corrispondente (`RADIO_OFF`, `TRANSPORT_PERMISSION_MISSING`) è presente (RFC-003 §8.2, R4). Tutte le altre perdite durante una sessione sono *compatibili con un allontanamento*, compresa `REQUESTED` se non segue la disattivazione decisa dall'utente. Il runtime deve quindi inviare `ConditionsChanged` a ogni cambiamento di radio o permessi.
- `ConditionsChanged` porta sempre l'insieme completo delle condizioni presenti, non una differenza.
- `BACKGROUND_EXECUTION_RESTRICTED` compromette il percorso d'avviso: il Core lo tratta come `ALERT_PATH_BLOCKED` (RFC-003 §8.3).
- La batteria non è un `FaultCode`: è il segnale `DEVICE_BATTERY`.
- `PlatformCondition` è la vista neutra, indipendente da Android, delle condizioni che il runtime rileva (RFC-005 §6).
- `MotionChanged` descrive il telefono e non il seggiolino: non è un'osservazione e non prova né la presenza né l'assenza del bambino. Il runtime lo deriva da riconoscimento dell'attività o velocità della posizione (RFC-005 §6.3). Invia `UNKNOWN` quando la sorgente manca, è disattivata o non è affidabile, e un nuovo `MotionChanged` a ogni cambiamento di categoria. Il Core lo usa solo per rinviare la risposta critica a una perdita del collegamento avvenuta in viaggio (RFC-003 §5.5, D-01).

## 7. Contratto dell'adattatore e porta di trasporto

### 7.1 Adattatore

```kotlin
interface DeviceAdapter {
    val adapterId: AdapterId
    val profiles: List<DeviceProfile>

    /** Filtri per scansione e associazione: UUID di servizio, manufacturer data, prefisso nome. */
    fun discoveryFilters(): List<DiscoveryFilter>

    /** A ogni connessione: legge modello, revisione e firmware e sceglie il profilo. Non lancia eccezioni. */
    suspend fun identify(link: GattLink): Identification

    /**
     * Flusso freddo, raccolto una sola volta per connessione. All'avvio esegue la procedura
     * di sincronizzazione del profilo e pubblica lo stato corrente del segnale primario, poi
     * le notifiche. Termina quando il collegamento cade. Non emette mai eventi di collegamento.
     */
    fun attach(deviceId: DeviceId, profile: DeviceProfile, link: GattLink): Flow<AdapterEvent>
}

data class FirmwareInfo(val model: String?, val hardwareRevision: String?, val firmware: String?)

sealed interface Identification {
    val info: FirmwareInfo
    data class Supported(override val info: FirmwareInfo, val profileId: ProfileId) : Identification
    data class Unsupported(override val info: FirmwareInfo, val reason: String) : Identification
}
```

Con `Unsupported` il runtime non raccoglie `attach` e invia al Core `Configure(firmwareSupported = false)` con l'ultimo profilo noto (RFC-003 §12): il dispositivo diventa `RESEARCH_ONLY` e, se c'è una sessione, la sessione non si chiude (RFC-003 §8.2, R7). L'identificazione si ripete a **ogni** connessione, perché un aggiornamento del firmware può avvenire tra due viaggi.

**Contratto delle coroutine:**

- Lo scope della raccolta è del runtime. Alla caduta del collegamento il runtime cancella la raccolta.
- Il runtime invia `LinkChanged(CONNECTED)` e ne attende l'accettazione da parte dell'engine (`submit` completato) **prima** di raccogliere `attach` (RFC-007 §4).
- Gli errori di protocollo diventano `Fault(PROTOCOL_ERROR)` e non eccezioni. Un'eccezione uscita da `attach` è un difetto dell'adattatore: il runtime chiude la connessione, la registra in diagnostica e riconnette con un nuovo `connectionId`. Non crea eventi di adattatore al suo posto (INV-011).
- Il runtime inoltra gli eventi senza perdite: buffer illimitato, nessun `conflate`.

Il simulatore implementa lo stesso contratto con un `GattLink` finto e flussi programmabili.

### 7.2 Porta di trasporto GATT

Interfaccia implementata dal runtime (Android in `nido-android`, finta nei test). Rappresenta una connessione **già stabilita**: l'adattatore non apre e non chiude connessioni.

```kotlin
interface GattLink {
    suspend fun services(): List<GattServiceInfo>
    suspend fun read(ref: CharacteristicRef): GattResult<ByteArray>
    suspend fun write(ref: CharacteristicRef, value: ByteArray, mode: WriteMode): GattResult<Unit>
    fun notifications(ref: CharacteristicRef): Flow<ByteArray>   // abilita il CCCD alla raccolta
}

// Tipi di supporto: forma provvisoria, annotata come sperimentale in core-api.
data class CharacteristicRef(val serviceUuid: String, val characteristicUuid: String)
data class GattServiceInfo(val uuid: String, val characteristicUuids: List<String>)
enum class WriteMode { WITH_RESPONSE, WITHOUT_RESPONSE }

sealed interface GattResult<out T> {
    data class Ok<out T>(val value: T) : GattResult<T>
    data class Failed(val reason: GattFailure, val platformStatus: Int?) : GattResult<Nothing>
}
enum class GattFailure { LINK_LOST, TIMEOUT, NOT_PERMITTED, NOT_FOUND, BUSY, OTHER }

sealed interface DiscoveryFilter {
    data class ServiceUuid(val uuid: String) : DiscoveryFilter
    data class NamePrefix(val prefix: String) : DiscoveryFilter
    data class ManufacturerData(val companyId: Int, val prefix: ByteArray?) : DiscoveryFilter
}
```

- Le operazioni sono serializzate per dispositivo dal runtime (RFC-005 §7).
- Dopo la caduta del collegamento `read` e `write` restituiscono `Failed(LINK_LOST)`, e i flussi `notifications()` completano normalmente.
- `platformStatus` conserva il codice grezzo della piattaforma (per esempio lo stato GATT di Android) solo per la diagnostica.

I tipi di supporto sono provvisori: il simulatore li usa da subito e un ADR li conferma o li modifica al primo adattatore reale. Sono invece vincolanti i principi di questa sezione: protocollo nell'adattatore, radio nel runtime, nessun evento di collegamento dall'adattatore.

## 8. Regole di inferenza

| Evidenza | Conclusione consentita | Conclusione vietata |
|---|---|---|
| `SeatLoad(LOAD_DETECTED)` corrente | Seduta occupata secondo il sensore | Identità del bambino certa |
| `SeatLoad(NO_LOAD)` corrente e `DIRECT` | Nessun carico secondo il sensore | Bambino sicuramente fuori dal veicolo |
| `Restraint(CLOSED)` | Clip chiusa | Bambino presente |
| `Restraint(OPEN)` | Clip aperta; fine sessione per il profilo clip (RFC-003 §7) | Bambino assente |
| `LinkChanged(DISCONNECTED)` | Osservazione interrotta; senza una condizione locale presente, possibile allontanamento del telefono | Seduta vuota, abbandono certo |
| `LocalAlarm(active = true)` | Il dispositivo segnala un proprio allarme | Validità del motivo senza documentazione |
| `Battery(low = true)` | Batteria in esaurimento secondo il dispositivo | Dispositivo ancora affidabile a lungo |
| Temperatura elevata | Ambiente potenzialmente pericoloso | Bambino presente, senza altra evidenza |

Le regole complete, con freschezza e precedenze, sono in RFC-003 §8.

## 9. Classificazione di monitoraggio

```kotlin
enum class MonitoringClass { OCCUPANCY, RESTRAINT, RESEARCH_ONLY }

/** Derivazione pura in core-api, unica logica ammessa nel modulo. */
fun monitoringClass(profile: DeviceProfile, firmwareSupported: Boolean): MonitoringClass
```

La classe si **deriva** dal profilo, non si dichiara:

| Classe | Condizione | Uso |
|---|---|---|
| `OCCUPANCY` | `primarySignal = SEAT_OCCUPANCY` e condizioni comuni | Cuscino a pressione |
| `RESTRAINT` | `primarySignal = RESTRAINT_CLOSURE` e condizioni comuni | Clip |
| `RESEARCH_ONLY` | Tutti gli altri casi | Diagnostica, mai monitoraggio |

Condizioni comuni sul segnale primario:

- accesso ≥ `READABLE`;
- firmware identificato (`firmwareVersions ≠ null`) e `firmwareSupported = true`;
- `stateOnConnect ≠ NOT_AVAILABLE` (DEV-008);
- ordinamento `DEVICE_SEQUENCE` o `CONNECTION_ORDER`. Con `UNVERIFIED` nessuna lettura potrebbe mai chiudere una sessione, e ogni fine viaggio produrrebbe un allarme (H-15).

La qualità `DIRECT` dei valori di fine sessione (`NO_LOAD`, `OPEN`) non è un campo del profilo: è un requisito del gate G0 (RFC-006 §6). La classe è una categoria tecnica, non un livello di conformità; la maturità (L0…L4) resta un concetto separato e compare sempre nell'interfaccia.

## 10. Esempi di mapping

Ipotesi di ricerca, tutte `DECLARED` finché il protocollo non è decodificato e testato. Le schede in `docs/devices/` sono la fonte aggiornata. [SEC] indica una fonte secondaria (MR-001).

### Chicco BebèCare Easy-Tech (clip)

- Documentato: chiusura della clip, batteria, Bluetooth; un solo smartphone connesso al dispositivo [SEC] (MR-001 §3).
- Mapping candidato: `RESTRAINT_CLOSURE` primario, `DEVICE_BATTERY`.
- Da verificare: stato leggibile dopo la connessione (DEV-008), freschezza del campione alla connessione (DEV-012), coesistenza con l'app originale (RFC-005 §4.4).
- Non emettere mai `SeatLoad` dalla sola chiusura della clip.

### UnipolTech Qshino (cuscino)

- Documentato dal produttore: cuscino con sensore di peso BLE, batteria; due smartphone non possono connettersi contemporaneamente (MR-001 §3).
- Mapping candidato: `SEAT_OCCUPANCY` primario, `DEVICE_BATTERY`.
- Da verificare: semantica di aggiornamento, stato e freschezza alla connessione, rotazione degli indirizzi, rilevabilità a seduta vuota, coesistenza con l'app originale.

### Clip con sensore di temperatura

- Esempio: Cybex SensorSafe (MR-001 §3). Il trasporto è da verificare: il manuale [SEC] indica Bluetooth «classe 2», non necessariamente Low Energy, che la serie 0.x non supporta (§3.2).
- Mapping candidato: `RESTRAINT_CLOSURE` primario, `DEVICE_BATTERY` (stato della batteria inviato all'app [SEC]), `AMBIENT_TEMPERATURE` riservato; leggibilità dei valori non nota.
- Una durata di permanenza va derivata dal Core da osservazioni attendibili, non presa dal dispositivo.

## 11. Compatibilità, versione e provenienza

Ogni profilo pubblicato indica:

- Produttore, modello esatto, revisione hardware, firmware.
- Versione dell'adattatore, commit di test, versione Android e telefono usati.
- Segnali e livello di accesso; semantica di aggiornamento, stato e freschezza alla connessione, ordinamento, unicità di `dedupKey`.
- Requisiti di associazione, bonding, autenticazione, rete e dipendenze dall'app originale.
- Prove riproducibili, casi negativi, limiti, livello di maturità (RFC-006 §6).
- Comportamento con l'app originale connessa in contemporanea (RFC-006, H-13).

Il livello di maturità del profilo segue **solo** la scala L0…L4 di RFC-006 §6. Gli stati di supporto della bozza 0.1 (`RESEARCH`, `EXPERIMENTAL`, `VALIDATED_LAB`, `RELEASE_CANDIDATE`) sono deprecati.

## 12. Test di accettazione

| ID | Scenario | Aspettativa |
|---|---|---|
| CAP-01 | Clip chiusa | Nessuna osservazione `SeatLoad` emessa; classe `RESTRAINT`; motivo `RESTRAINT_CLOSED_ONLY` (RFC-003) |
| CAP-02 | Disconnessione dopo seduta occupata | Collegamento perso con storia positiva, mai `NO_LOAD` |
| CAP-03 | Batteria 150% | Osservazione rifiutata `OUT_OF_RANGE` e registrata in diagnostica |
| CAP-04 | Osservazione duplicata (stessa `dedupKey`, stessa connessione) | Rifiutata `DUPLICATE`; lo stato non cambia |
| CAP-05 | Sequenza che retrocede nella stessa epoca | Rifiutata `OBSOLETE_SEQUENCE`; non sovrascrive il dato più recente |
| CAP-06 | Riavvio del telefono | Le osservazioni persistite sono storiche |
| CAP-07 | Segnale primario solo `DECLARED` | Classe `RESEARCH_ONLY`; nessuna sessione |
| CAP-08 | *Spostato*: la revoca del permesso è un comportamento del runtime (RFC-005, AND-T05) | — |
| CAP-09 | Due dispositivi con sequenze uguali | Record, sequenze d'ingresso e validità indipendenti per `DeviceId` |
| CAP-10 | `identify` restituisce `Unsupported` | `Configure(firmwareSupported = false)`; classe `RESEARCH_ONLY` con `FIRMWARE_UNSUPPORTED`; `attach` non raccolto |
| CAP-11 | Temperatura NaN o infinita | Osservazione rifiutata `OUT_OF_RANGE` |
| CAP-12 | Allarme hardware attivo, poi disconnessione e riconnessione senza nuova lettura | Nessun `ALERT_STOP`; l'incidente `HARDWARE_ALARM` resta `ACTIVE` |
| CAP-13 | Profilo con `stateOnConnect = NOT_AVAILABLE` | Classe `RESEARCH_ONLY` (DEV-008) |
| CAP-14 | `Fault(SENSOR_ERROR)` sul segnale primario | L'evidenza primaria non è più corrente |
| CAP-15 | `NO_LOAD` diretto con ordinamento `UNVERIFIED` | Non riduce il rischio |
| CAP-16 | `NO_LOAD` di qualità `INFERRED` | Non chiude la sessione e non produce `EMPTY_OBSERVED` |
| CAP-17 | Payload non decodificabile | `Fault(PROTOCOL_ERROR)`, nessuna osservazione |
| CAP-18 | Profilo non valido (§4.1, per esempio primario assente dalle capacità) | `Configure` rifiutato `SCHEMA` |
| CAP-19 | Primario con ordinamento `UNVERIFIED` | Classe `RESEARCH_ONLY` |
| CAP-20 | `GattLink` dopo la caduta del collegamento | `read` e `write` → `Failed(LINK_LOST)`; `notifications()` completa |
| CAP-21 | `DEVICE_SEQUENCE` senza `deviceSequence` | Rifiutata `SCHEMA` |
| CAP-22 | `isOperational()` per ogni `MaturityLevel` | Vero solo per L3 e L4; falso per `SIMULATED` |

## 13. Moduli

```text
opennest-core/
  core-api/            tipi di questa RFC, di RFC-003, RFC-004 e RFC-007 condivisi;
                       unica logica: monitoringClass, isOperational, elapsedSince
  core-safety/         RFC-003
  core-alarm/          RFC-004
  core-engine/         RFC-007
  adapters/simulator/  profili SIMULATED per cuscino e clip
  adapters/<famiglia>/ un modulo per famiglia di protocollo (es. chicco-bebecare)
  test-fixtures/       clock, scheduler, GattLink finti, generatori
nido-android/
  android-runtime/ble-transport/   implementazione Android di GattLink (RFC-005 §7)
```

Un modulo adattatore copre una **famiglia di protocollo**, che può comprendere più modelli; ogni modello ha la sua scheda in `docs/devices/` e il suo `DeviceProfile`. `core-api` dipende da `kotlinx-coroutines-core` per `Flow`; Kotlin ≥ 1.9.

## 14. Questioni aperte

1. Semantica del collegamento per sensori solo advertising (`BLE_ADVERTISING`): chi fissa il timeout di ricezione e come si distingue da un `TIMEOUT` GATT.
2. Stima di presenza derivata da più segnali senza attribuirla falsamente all'hardware.
3. Più telefoni per lo stesso dispositivo: fuori ambito nella serie 0.x (un telefono per dispositivo, RFC-004 §12).
4. Conferma dei tipi di supporto di `GattLink` con un ADR al primo adattatore reale.

## 15. Decisione richiesta

Adottare:

- un'API basata sulle capacità e tipizzata;
- il segnale derivato dal valore;
- l'istante di ricezione e la connessione assegnati dal Core;
- due fonti di eventi distinte e la causa di collegamento solo informativa;
- un profilo statico validato, con semantica di aggiornamento e freschezza del campione alla connessione;
- l'idoneità condizionata a DEV-008 e all'ordinamento verificato;
- la maturità solo L0…L4, con il predicato `isOperational()`.

Iniziare con i profili simulati di cuscino e clip prima di integrare hardware reale.

## Riferimenti

- [Chicco BebèCare Easy-Tech](https://www.chicco.it/prodotti/in-auto-e-a-passeggio/in-auto/accessori-viaggio/chicco-beb%C3%A8care-easy-tech-8058664124817-00079463100000.html)
- [Qshino](https://qshino.it/)
- [Android: permessi Bluetooth](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
- [Android: BLE in background](https://developer.android.com/develop/connectivity/bluetooth/ble/background)

## Cronologia

| Versione | Data | Modifiche |
|---|---|---|
| 0.1 | 2026-12-19 | Bozza iniziale. |
| 0.2 | 2026-12-21 | Requisiti con ID `DEV-`; `CapabilityAccess` senza `UNAVAILABLE`; `DeviceProfile` con semantica di aggiornamento, stato dopo la connessione, ordinamento e requisiti di trasporto; segnale derivato dal valore; l'istante di ricezione esce da `DeviceObservation`; eventi separati tra adattatore e piattaforma; porta `GattLink`; classe `RESEARCH_ONLY` derivata; maturità unificata su L0…L4; test CAP-13…17. Include i rilievi della revisione indipendente: enum di tassonomia; `DEV-012` (`connectSampleFresh`) e `DEV-013` (`connectionId`); validazione del profilo; capacità come mappa per segnale; `adapterVersion`; `dedupKey` unica per emissione; `LinkChanged` con `connectionId` e causa facoltativa e solo informativa; `ConditionsChanged` con insieme completo; `Identification` sealed e identificazione a ogni connessione; contratto delle coroutine; tipi di supporto di `GattLink` provvisori; classe condizionata all'ordinamento; `isOperational()`; CAP-08 spostato su AND-T05; CAP-01, 04, 09, 10, 12 precisati; test CAP-18…22. Seconda verifica: `DeviceId` mai riusato; rimando a RFC-003 §8.3 corretto. Analisi: `scaffolding/analyses/2026-12-21-revisione-specifiche/`. |
| 0.2 | 2026-12-22 | Decisioni del curatore confermate; D-01 modificata: `PlatformEvent.MotionChanged` e `PhoneMotion`, contesto di viaggio del telefono. Stato `Accepted`. |
| 0.3 (proposta) | 2026-12-24 | §4: `livenessProbe` in `TransportRequirements`. **Da approvare dal curatore.** |
