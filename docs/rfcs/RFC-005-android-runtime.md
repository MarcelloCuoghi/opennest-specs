# OpenNest RFC-005: Android Monitoring Runtime

**Stato:** Draft 0.5
**Progetto:** Nido / OpenNest
**Data:** 2026-12-21
**Dipende da:** RFC-001, RFC-002, RFC-003, RFC-004, RFC-007
**Ambito:** app Android in Kotlin. Copre associazione, attivazione automatica, servizio in foreground, trasporto BLE, scadenze, consegna degli allarmi, persistenza, ripristino, prontezza e matrice di prova.

> **Confine di sicurezza.** Questa RFC è una proposta ingegneristica: non prova né un monitoraggio continuo né la conformità. Android può terminare processi, bloccare l'avvio dei servizi, sospendere la CPU e sopprimere notifiche e audio. Nido non deve dichiarare una consegna garantita né sostituire il sistema del produttore. Progetto sperimentale: non usarlo come protezione antiabbandono, né da solo né in aggiunta al dispositivo del produttore, e mai con un bambino a bordo (RFC-006 §6).

I fatti di piattaforma sono verificati sulla documentazione ufficiale il 2026-12-21; dove questa tace, sul codice AOSP. Un comportamento ricavato da AOSP descrive l'implementazione, non un contratto: i produttori possono cambiarlo e va misurato. Quando un comportamento AOSP non è documentato, il runtime non ci fa affidamento.

## 1. Obiettivo

Il runtime traduce capacità e limiti della piattaforma in input espliciti per il Core, che resta indipendente da Android. Ospita l'engine (RFC-007) e ne implementa le porte, insieme alla porta `GattLink` (RFC-002 §7.2). Funziona senza cloud e **non equipara mai un servizio in esecuzione a una protezione garantita**.

```text
UI / Configurazione guidata / Diagnostica
          |
MonitoringCoordinator (proprietario del ciclo di vita; ospita OpenNestEngine)
   |-- ReadinessMonitor            (permessi, radio, canali, allarmi esatti, restrizioni)
   |-- DeviceAssociationManager    (CompanionDeviceManager)
   |-- BleTransportManager         (GATT, coda operazioni, implementa GattLink)
   |-- MonitoringService           (FGS connectedDevice)
   |-- RecoveryCoordinator         (presenza, boot, aggiornamento, cronologia di uscita)
   |-- PlatformAlarmDelivery       (notifiche, audio, vibrazione: porta AlertDelivery)
   |-- RoomStateStore              (porta StateStore)
   |-- WakeDeadlineScheduler       (porta DeadlineScheduler)
          |
AdapterEvent / PlatformEvent -> OpenNestEngine -> AlarmIntent -> PlatformAlarmDelivery
```

## 2. Requisiti

| ID | Requisito |
|---|---|
| AND-001 | Un solo `MonitoringCoordinator` possiede il ciclo di vita del monitoraggio, ospita l'engine e serializza i cambi di stato del runtime. |
| AND-002 | Scoperta e attivazione in background usano l'associazione `CompanionDeviceManager` (CDM). La scansione filtrata con `PendingIntent` **non** consente di avviare un servizio in foreground dal background ed è solo un segnale ausiliario. |
| AND-003 | Il servizio in foreground (FGS) di tipo `connectedDevice` serve per l'interazione continuativa con il sensore. Non rende il processo immortale. |
| AND-004 | Nessun uso di `WorkManager` o `JobScheduler` per tempi critici: da Android 16 i job consumano la quota anche con un FGS attivo. |
| AND-005 | Il runtime monitora separatamente: permessi, stato dell'adattatore Bluetooth, servizi di localizzazione, canali di notifica, idoneità FGS, permesso di allarme esatto, restrizioni in background, ibernazione, collegamento, freschezza del sensore e vitalità del runtime. |
| AND-006 | Al ripristino l'hardware si rivalida prima di dichiarare il monitoraggio. `EMPTY_OBSERVED` non si ripristina mai dalla persistenza. |
| AND-007 | Se la consegna di una notifica è bloccata, si registra `BLOCKED` e si dichiara il monitoraggio compromesso. Mai una presa visione implicita. |
| AND-008 | I protocolli dei dispositivi stanno negli adattatori: nessun ramo specifico di produttore nel runtime. |
| AND-009 | L'interfaccia espone una `ProtectionReadiness` onesta, calcolata con la tabella normativa di §6, con limiti e azioni correttive. |
| AND-010 | Dispositivi, firmware, versioni Android e politiche energetiche OEM si provano prima di promuovere un adattatore. |
| AND-011 | Un wake lock parziale si tiene **solo** nelle finestre critiche (§8.1) e sempre con un timeout esplicito. Le scadenze lunghe usano allarmi esatti, se concessi. |
| AND-012 | L'allarme acustico `CRITICAL` usa `AudioAttributes.USAGE_ALARM` dal servizio in foreground `connectedDevice`. I prerequisiti dell'audio in background dipendono dal target SDK (§9.3) e fanno parte della prontezza. L'intensità è il guadagno del player entro il volume dello stream, mai `setStreamVolume`. Nessuna promessa di superare Non disturbare o il volume. |
| AND-013 | Nido non si connette a un dispositivo che svolge la funzione antiabbandono reale. Unica eccezione: un adattatore di livello L3 o superiore, nell'ambito validato, con la coesistenza con l'app originale provata nel profilo (§4.4). Sotto L3 non ci sono eccezioni. |
| AND-014 | Il runtime implementa `GattLink` e serializza le operazioni GATT per dispositivo. A ogni connessione l'ordine è fisso: `submit(LinkChanged(CONNECTED))` e attesa della sua accettazione, poi `identify` con lettura del firmware, poi raccolta di `attach` (§7). |
| AND-015 | Il monitoraggio si abilita una volta in configurazione; nessuna azione è richiesta a ogni viaggio (Allegato A 1(b)). |
| AND-016 | Una terminazione voluta dall'utente («Stop» dal Task Manager, arresto forzato, rimozione dai recenti) non cambia lo stato desiderato del monitoraggio. Alla ripartenza del processo, per qualunque trigger ammesso, il runtime riprende il monitoraggio, passa la causa all'engine (`RecoveryGap`) e mostra un avviso su `nido.warning` con la causa. Il monitoraggio si disattiva solo con `disableMonitoring` (§11). |
| AND-017 | In sessione, per i profili il cui segnale primario è `ON_CHANGE`, il runtime prova la vitalità del collegamento leggendo la caratteristica indicata dal profilo (`livenessProbe`, RFC-002 §4) almeno ogni `linkLivenessMs`, con la cadenza a schermo spento di AND-025. La lettura dell'RSSI non basta: il valore lo fornisce il controller del telefono e non prova che la periferica risponda. Se la prova fallisce o non si completa entro il timeout, il runtime chiude il `BluetoothGatt` e invia `LinkChanged(DISCONNECTED, TIMEOUT)`. `linkLivenessMs` è un valore di simulazione finché non è misurato (H-25). |
| AND-018 | Il runtime osserva `BluetoothAdapter.ACTION_STATE_CHANGED` e non aspetta i callback GATT per sapere che la radio è spenta. Su `STATE_TURNING_OFF` o `STATE_OFF` invia `ConditionsChanged` con `RADIO_OFF`, poi `LinkChanged(DISCONNECTED, RADIO_OFF)` per ogni dispositivo non già disconnesso. Chiude ogni `BluetoothGatt` e svuota le code. Con `STATE_ON` rimuove la condizione e riconnette con un nuovo `connectionId`. Il monitoraggio riprende solo con un nuovo record dopo la connessione (DEV-008). |
| AND-019 | Finché il dispositivo è associato e il monitoraggio abilitato, mentre il processo è attivo il runtime mantiene una richiesta di connessione persistente (`connectGatt` con `autoConnect = true` e `TRANSPORT_LE`, con bond se il profilo lo richiede). Le connessioni dirette hanno retry limitati con jitter; esauriti i retry si torna alla richiesta persistente, senza mai smettere di cercare il dispositivo. In sessione il runtime non chiude volontariamente un collegamento attivo (§7.3). |
| AND-020 | Nessun elemento del percorso d'allarme dipende dal binding del `CompanionDeviceService` o dall'allowlist energetica legata alla presenza CDM. Il percorso comprende servizio, scadenze, audio, vibrazione, notifiche e riconnessione. La scomparsa del dispositivo coincide spesso con `POSSIBLE_SEPARATION`: in quel momento il servizio deve restare in foreground per conto proprio. |
| AND-021 | Due limiti sono dichiarati e verificati in M5. **Riavvio senza sblocco (Direct Boot):** Nido non gira finché l'utente non sblocca il telefono. **Ibernazione:** un'app non usata per mesi perde i permessi di runtime e non può eseguire allarmi in background. La configurazione chiede all'utente di disattivare l'ibernazione e la diagnostica ne controlla lo stato a ogni avvio (§8.3). |
| AND-022 | Sotto L3 lo stato massimo mostrato è `EXPERIMENTAL_ACTIVE`: mai verde, mai «monitoraggio attivo» senza la dicitura «sperimentale: non usare come protezione». `MONITORING_READY` e `MONITORING_ACTIVE` richiedono un adattatore L3 o superiore nell'ambito validato. `SIMULATED` non è un livello pari o superiore a L3 (INV-007, RFC-006 §6). |
| AND-023 | Il contesto di viaggio (§6.3; evento `MotionChanged` di RFC-002 §6) è facoltativo e si deriva sul telefono. Al Core arriva solo la categoria: coordinate, velocità e attività grezze non escono mai dalla memoria del processo, né nei log, né nella persistenza, né nell'esportazione diagnostica, che non contiene nemmeno la sequenza delle categorie. Con sorgente assente, permesso negato, servizi di localizzazione spenti o dati inaffidabili il runtime invia `UNKNOWN`. |
| AND-024 | Un dispositivo appena associato si abilita al monitoraggio solo dopo un cambio di stato di prova (carico posato e tolto, clip chiusa e aperta) osservato **da quel dispositivo** durante la configurazione guidata. Senza conferma resta `SETUP_REQUIRED` (§6.2, H-22). |
| AND-025 | La prova di vitalità non dipende dai soli timer del processo, che si fermano con la CPU sospesa. In sessione la prova successiva è coperta anche da un allarme di sistema, con cadenza `linkLivenessIdleMs`. A ogni risveglio del processo per qualunque causa, una prova scaduta si esegue subito. Il ritardo effettivo si misura e si dichiara nel profilo (§7.4, H-20, H-25). |
| AND-026 | In sessione, per i profili il cui segnale primario è `HEARTBEAT`, il runtime chiude il collegamento se dal dispositivo non arriva nulla (né notifiche né risposte GATT riuscite) per `heartbeatSilenceMs`: chiude il `BluetoothGatt`, invia `LinkChanged(DISCONNECTED, TIMEOUT)` e riconnette (AND-019). `heartbeatSilenceMs` è compreso tra `maxObservationAgeMs` del segnale primario e `maxObservationAgeMs + syncTimeoutMs` (RFC-003 §4.3), ed è minore di `coTravelMinMs`: una configurazione fuori da questi limiti non è valida. Il conteggio riparte a ogni `LinkChanged(CONNECTED)`. Se allo scadere non è attiva alcuna sottoscrizione confermata dalla periferica, prima di chiudere il runtime ripete l'ultima lettura riuscita del collegamento: se riesce, il conteggio riparte (§7.4). A schermo spento la scadenza usa anche un allarme di sistema, e a ogni risveglio del processo un silenzio già scaduto si tratta subito (AND-025). È un valore di simulazione finché non è misurato (H-25). |
| AND-027 | Il test d'avviso (§9.5) si esegue solo senza dispositivi abilitati, sessioni o incidenti aperti. È superato solo se la consegna è partita da un servizio avviato dal background a schermo spento, la piattaforma ha accettato suono, vibrazione e notifica senza guasti successivi e l'utente conferma di averli percepiti tutti e tre. L'avvio di un test cancella l'esito precedente e riattiva `ALERT_TEST_NOT_PASSED` finché il nuovo test non è superato, anche se risulta poi non valido o annullato. Un test non avviabile non cambia l'esito precedente (H-33). |

## 3. Piattaforma

### 3.1 Matrice

| Versione | Vincolo rilevante | Risposta del runtime |
|---|---|---|
| Android 12 / API 31 | `BLUETOOTH_SCAN` e `BLUETOOTH_CONNECT` sono permessi di runtime. Vale il divieto di avviare un FGS dal background (`ForegroundServiceStartNotAllowedException`), salvo esenzioni. Arrivano le API di presenza CDM, `CompanionDeviceService` e `SCHEDULE_EXACT_ALARM`. | Permessi chiesti nel contesto d'uso; FGS avviato solo da uno stato visibile o da un'esenzione documentata (§5) |
| Android 13 / API 33 | `POST_NOTIFICATIONS` è un permesso di runtime e le notifiche sono disattivate di default sulle nuove installazioni. L'utente può chiudere la notifica dell'FGS. Lo «Stop» dal Task Manager termina processo e servizio senza callback; job e allarmi restano. | Verifica di `areNotificationsEnabled()` e dell'importanza dei canali; causa dell'arresto letta al riavvio; ripresa secondo AND-016 |
| Android 14 / API 34 | Tipo FGS obbligatorio: `connectedDevice` richiede `FOREGROUND_SERVICE_CONNECTED_DEVICE` e, per esempio, `BLUETOOTH_CONNECT` concesso. `USE_FULL_SCREEN_INTENT` è concesso automaticamente solo alle app di chiamata e sveglia. `SCHEDULE_EXACT_ALARM` è negato di default alle nuove installazioni. Diventano chiudibili anche le notifiche `setOngoing(true)`. | Dichiarazione del tipo; FSI solo se l'utente lo concede; allarme esatto chiesto all'utente |
| Android 15 / API 35 | `BOOT_COMPLETED` non può avviare FGS `dataSync`, `camera`, `mediaPlayback`, `phoneCall`, `mediaProjection`, `microphone`; `connectedDevice` resta ammesso. Limite di 6 h su 24 per `dataSync`. L'arresto forzato annulla tutti i `PendingIntent` dell'app; `ApplicationStartInfo.wasForceStopped()` lo distingue alla ripartenza. | Mai `dataSync`; ripristino al boot con `connectedDevice`; allarmi ripianificati a ogni avvio |
| Android 16 / API 36 | I job consumano la quota anche con un FGS attivo. Alle app con target 36 o superiore la perdita del bond arriva come `ACTION_KEY_MISSING`, con comportamento variabile per OEM. Nuova API di presenza CDM (`ObservingDevicePresenceRequest`, `onDevicePresenceEvent`). | Nessun job per tempi critici; perdita del bond trattata come fault, mai come assenza |
| Android 17 / API 37 | Hardening dell'audio in background (§9.3). Alla perdita del bond il sistema propone un nuovo pairing, con il consenso dell'utente; `ACTION_KEY_MISSING` arriva solo se questo fallisce. Nuova variante di `setExactAndAllowWhileIdle` con listener. | Prerequisiti audio nella prontezza; test in tre configurazioni (AND-T26); variante con listener vietata per le scadenze critiche (§8.1) |

Le regole dipendono da **versione del dispositivo, target SDK, permessi concessi, associazione e stato di esecuzione corrente**. Niente booleano unico del tipo `backgroundAllowed`.

### 3.2 Livelli di SDK

- **`minSdk` 31 (proposta).** Motivi:
  - la matrice di prova (§13) parte da Android 12;
  - le API di presenza CDM necessarie all'attivazione automatica esistono da API 31;
  - si elimina il ramo dei permessi di localizzazione per BLE (Android 11 e precedenti).

  Il costo: resta escluso circa il 22% dei dispositivi Android attivi (feed di distribuzione di Android Studio, ottobre 2026). Per un prototipo di ricerca il compromesso è accettabile; la decisione spetta al curatore.
- **`targetSdk` 36.** È il requisito di Google Play per nuove app e aggiornamenti dal 31 agosto 2026. Il passaggio a 37 cambia i prerequisiti dell'audio in background (§9.3): va pianificato. I comportamenti di Android 17 che valgono per tutte le app si provano già ora.
- Google Play richiede una dichiarazione per ogni tipo di FGS usato, con descrizione, impatto per l'utente se il servizio si interrompe e video dimostrativo.

## 4. Associazione, scoperta e attivazione

### 4.1 CompanionDeviceManager

- L'associazione usa il flusso CDM visibile all'utente. Si memorizzano l'identificativo di associazione e un `DeviceId` di Nido, mai solo il MAC. Il `DeviceId` è casuale, nuovo a ogni associazione, e non si riusa nemmeno se si riassocia lo stesso dispositivo fisico (RFC-003 §7.1).
- Il CDM **non** crea connessioni GATT e non scansiona in continuo per conto dell'app. La scoperta di prossimità usa scansioni a basso consumo: la *scomparsa* del dispositivo arriva in ritardo e non è mai una fonte di «assenza».
- Per i dispositivi BLE con indirizzi privati risolvibili la documentazione raccomanda il bond.
- L'associazione richiede i servizi di localizzazione attivi, ma non il permesso di localizzazione. Dopo l'associazione i servizi di localizzazione non servono più.
- `REQUEST_COMPANION_START_FOREGROUND_SERVICES_FROM_BACKGROUND` basta per avviare l'FGS dal background. `REQUEST_COMPANION_RUN_IN_BACKGROUND` lo implica e concede di più: si usa solo se le misure di M2 lo giustificano. `REQUEST_OBSERVE_COMPANION_DEVICE_PRESENCE` consente di ricevere gli eventi di presenza.
- In AOSP l'esclusione dall'ottimizzazione della batteria legata all'associazione vale solo mentre il dispositivo è presente, e alla scomparsa il sistema scioglie il binding del `CompanionDeviceService`. Non è un contratto documentato: il runtime non ci conta (AND-020).
- Alcuni dispositivi proprietari non sono compatibili con i filtri o con l'associazione CDM: lo si dichiara nel profilo.

### 4.2 Scansione filtrata con PendingIntent

- `BluetoothLeScanner.startScan(filters, settings, pendingIntent)` può consegnare risultati anche a processo non attivo, ma **non** è un'esenzione per avviare un FGS. Serve solo ad aggiornare la diagnostica o a notificare l'utente.
- Le scansioni non filtrate si fermano a schermo spento. AOSP limita gli avvii (5 ogni 30 s) e declassa le scansioni lunghe: mai scansioni continue o periodiche a timer.
- Un risultato di scansione indica una presenza radio, non una lettura del sensore.

### 4.3 Requisiti di trasporto per profilo

`TransportRequirements` (RFC-002 §4) è un metadato **provato** al gate G0. Il runtime ne ricava la strategia:

```kotlin
enum class DiscoveryStrategy { COMPANION_PRESENCE, CONTINUOUS_SERVICE, MANUAL_ONLY }
```

- `COMPANION_PRESENCE`: associazione CDM compatibile e dispositivo rilevabile quando è occupato.
- `CONTINUOUS_SERVICE`: FGS attivo per tutto il tempo in cui il monitoraggio è abilitato (§4.5).
- `MANUAL_ONLY`: nessuna attivazione automatica possibile, quindi il profilo non soddisfa l'Allegato A 1(b). L'interfaccia scrive «attivazione automatica non disponibile», senza riferimenti normativi.

### 4.4 Coesistenza con l'app originale

Molte periferiche BLE accettano una sola connessione centrale. Se Nido è connessa, l'app del produttore può non ricevere i dati e **il sistema conforme può non dare l'allarme** (H-13).

- Il profilo dichiara `maxConcurrentCentrals` solo dopo una prova (gate G0).
- Sotto L3 il dispositivo collegato a Nido non deve mai essere usato come protezione reale (AND-013). La configurazione lo fa confermare all'utente e ricorda che l'obbligo di legge richiede il sistema del produttore (RFC-006 §2.2).
- Da L3, nell'ambito validato, l'uso accanto all'app originale è ammesso solo se la coesistenza è provata nel profilo.
- Se la connessione fallisce perché un'altra centrale è connessa, il runtime registra un fault diagnostico e non riprova in modo aggressivo.

### 4.5 Attivazione automatica

Per l'Allegato A 1(b) il monitoraggio deve partire a ogni viaggio senza azioni dell'utente. Ci sono due strategie, da confrontare con misure nella milestone M2:

| Strategia | Come funziona | Pro | Contro |
|---|---|---|---|
| A. Presenza CDM | Il dispositivo compare (API 31+; `onDevicePresenceEvent` da 36), l'FGS `connectedDevice` parte dal background grazie all'esenzione CDM, poi si apre la connessione GATT | Servizio attivo solo vicino al seggiolino; consumi bassi | Il sensore deve rendersi rilevabile; latenza di presenza non documentata; nessun evento se il dispositivo era già presente all'inizio del viaggio (AND-T36); alla scomparsa binding e allowlist cadono (AND-020); FGS senza capability while-in-use (§9.3) |
| B. Servizio continuo | FGS `connectedDevice` sempre attivo mentre il monitoraggio è abilitato, con la richiesta di connessione persistente (AND-019) | Non dipende dalla presenza CDM; più semplice da verificare | Notifica permanente; consumo; la durata va motivata nella dichiarazione Play, che chiede un servizio percepibile e giustificato anche quando nessun dispositivo è connesso; dopo un riavvio il servizio riparte dal background (stessi limiti audio) |

Se la dichiarazione Play della strategia B non è sostenibile, la strategia B resta **solo per la ricerca** e non si distribuisce. Entrambe le strategie richiedono la regola di AND-016 e la verifica della prontezza a ogni avvio di sessione. Fino alla decisione, il trasporto finto della milestone M1 avvia il servizio da un'azione visibile.

## 5. Servizio in foreground

Un solo `MonitoringService` con `foregroundServiceType="connectedDevice"`.

**Esenzioni pertinenti all'avvio dal background:**
- associazione CDM con `REQUEST_COMPANION_START_FOREGROUND_SERVICES_FROM_BACKGROUND` (o `REQUEST_COMPANION_RUN_IN_BACKGROUND`);
- `BOOT_COMPLETED` e `MY_PACKAGE_REPLACED`, senza limiti per `connectedDevice`;
- allarme esatto;
- interazione con una notifica.

Gli eventi Bluetooth **non** sono un'esenzione documentata. In AOSP alcuni broadcast Bluetooth concedono un'allowlist temporanea di 20 s, ma è un comportamento non documentato e non si usa.

**Tipo `systemExempted` (opzione, non predefinita).** La pagina sui tipi di FGS lo ammette per le app che detengono `SCHEDULE_EXACT_ALARM`. Ridurrebbe la dipendenza dalle esenzioni CDM, ma è esposto al rischio di revisione su Play. Si valuta in M2 e la decisione si registra in §16.

**Manifest illustrativo** (con `minSdk` 31):

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-feature android:name="android.hardware.bluetooth_le" android:required="true" />
    <uses-feature android:name="android.software.companion_device_setup" android:required="false" />

    <uses-permission android:name="android.permission.BLUETOOTH_SCAN"
                     android:usesPermissionFlags="neverForLocation" />
    <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_CONNECTED_DEVICE" />
    <uses-permission android:name="android.permission.WAKE_LOCK" />
    <uses-permission android:name="android.permission.VIBRATE" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM" />
    <uses-permission android:name="android.permission.USE_FULL_SCREEN_INTENT" />   <!-- dichiarazione Play -->
    <uses-permission android:name="android.permission.REQUEST_COMPANION_START_FOREGROUND_SERVICES_FROM_BACKGROUND" />
    <uses-permission android:name="android.permission.REQUEST_OBSERVE_COMPANION_DEVICE_PRESENCE" />

    <application
        android:allowBackup="false"
        android:dataExtractionRules="@xml/data_extraction_rules">

        <service
            android:name=".runtime.MonitoringService"
            android:exported="false"
            android:foregroundServiceType="connectedDevice" />

        <service
            android:name=".runtime.NidoCompanionService"
            android:exported="true"
            android:permission="android.permission.BIND_COMPANION_DEVICE_SERVICE">
            <intent-filter>
                <action android:name="android.companion.CompanionDeviceService" />
            </intent-filter>
        </service>

        <receiver android:name=".runtime.RestartReceiver" android:exported="false">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
            </intent-filter>
        </receiver>
    </application>
</manifest>
```

Note al manifest:
- `neverForLocation` è corretto solo se Nido non ricava mai la posizione dai risultati di scansione; con questo flag alcuni beacon vengono filtrati.
- **Backup.** Con target 31 o superiore, su alcuni telefoni `allowBackup="false"` disattiva il backup nel cloud ma non il trasferimento diretto tra dispositivi. Le `data_extraction_rules` escludono quindi il database e i file dello stato da `<cloud-backup>`, `<device-transfer>` e `<cross-platform-transfer>`. Uno stato di sicurezza, un incidente o un'associazione ripristinati su un altro telefono sarebbero falsi (AND-T39).
- Il `CompanionDeviceService` serve solo alla strategia A e non porta nessun elemento del percorso d'allarme (AND-020).
- Il frammento non è un manifest di produzione.

### Ciclo di vita

1. Il monitoraggio si abilita in configurazione dopo i controlli di prontezza e il consenso dell'utente (AND-015).
2. Il `MonitoringCoordinator` persiste lo stato desiderato (configurazione del runtime, §10).
3. Il servizio si avvia da un contesto ammesso e chiama subito `startForeground()`, con notifica e tipo validi.
4. All'avvio del processo il runtime invia all'engine un `Configure` per ogni dispositivo e, dopo l'ultimo, un `ConfigurationCompleted` (RFC-007 §5), ammessi anche prima di `start`, poi chiama `engine.start(previous)` con il `RecoveryGap` ricavato dalla cronologia di uscita (§10).
5. Connessione GATT tramite `BleTransportManager` nell'ordine di AND-014; inoltro all'engine.
6. Il servizio mostra lo stato del monitoraggio, con il numero di dispositivi e i motivi di degrado.
7. Arresto del servizio, secondo la strategia:
   - **strategia A:** si ferma solo se il dispositivo non è presente, non c'è una sessione aperta e nessun incidente è irrisolto;
   - **strategia B:** resta attivo finché il monitoraggio è abilitato.

   Senza dispositivi abilitati il servizio si ferma, se l'engine è in esecuzione, la configurazione è stata letta, non c'è una sessione aperta e nessun incidente di un dispositivo è irrisolto. Uno stato sconosciuto o una configurazione illeggibile non lo fermano. In questo caso `ALERT_PATH_COMPROMISED`, che riguarda il telefono (RFC-004 §4), da solo non tiene attivo il servizio: non c'è nulla da seguire. L'incidente resta aperto e visibile nell'app. Fa eccezione il servizio avviato per il test d'avviso (§9.5), che resta attivo solo per la durata del test.

   In entrambi i casi, con una sessione aperta o un incidente irrisolto il servizio non si ferma per scelta del runtime. L'arresto del servizio non significa che il bambino sia stato tolto.

Quando il processo viene ucciso non arriva nessun callback: l'intervallo non osservato non si scrive all'arresto. Lo ricava l'engine dall'ultimo commit; il runtime fornisce solo la causa (§10).

`SecurityException`, `ForegroundServiceStartNotAllowedException`, errori GATT e morte del processo si gestiscono esplicitamente. `START_STICKY` non garantisce il ripristino.

## 6. Prontezza

```kotlin
enum class ProtectionReadiness {
    NOT_CONFIGURED, SETUP_REQUIRED, UNAVAILABLE, DEGRADED,
    EXPERIMENTAL_ACTIVE,                   // tutti i controlli superati, adattatore sotto L3 (AND-022)
    MONITORING_READY,                      // tutti i controlli superati, nessuna sessione aperta, adattatore ≥ L3
    MONITORING_ACTIVE                      // sessione aperta e valutazione MONITORING, adattatore ≥ L3
}

enum class RuntimeBlocker {
    BLUETOOTH_OFF,
    BLUETOOTH_PERMISSION_MISSING,
    LOCATION_SERVICES_OFF,                 // conta solo durante l'associazione
    NOTIFICATION_PERMISSION_MISSING,
    CRITICAL_CHANNEL_BLOCKED,              // nido.critical
    SECONDARY_CHANNEL_BLOCKED,             // nido.session o nido.warning
    EXACT_ALARM_PERMISSION_MISSING,
    BACKGROUND_RESTRICTED,                 // ActivityManager.isBackgroundRestricted()
    BATTERY_OPTIMIZATION_ACTIVE,
    UNUSED_APP_RESTRICTIONS_ACTIVE,        // ibernazione non disattivata (AND-021)
    ALERT_TEST_NOT_PASSED,                 // test d'avviso in background non superato (§9.5)
    ALARM_VOLUME_MUTED,                    // volume dello stream allarme a zero
    PHONE_BATTERY_LOW,
    DEVICE_NOT_ASSOCIATED,
    SENSOR_STATE_STALE,
    FIRMWARE_UNSUPPORTED,
    FULL_SCREEN_INTENT_UNAVAILABLE,        // informativo
    TRAVEL_CONTEXT_UNAVAILABLE,            // informativo: la perdita in viaggio dà subito l'allarme critico (§6.3)
    APP_PROCESS_NOT_RUNNING_UNOBSERVABLE   // diagnostica dedotta dopo il riavvio
}

data class RuntimeHealthSnapshot(
    val readiness: ProtectionReadiness,                    // aggregata su tutti i dispositivi
    val deviceReadiness: Map<DeviceId, ProtectionReadiness>,
    val blockers: Set<RuntimeBlocker>,
    val monitoredDeviceIds: Set<DeviceId>,
    val lastSensorObservationAt: MonotonicInstant?,
    val lastRecoveryAt: MonotonicInstant?
)
```

### 6.1 Tabella normativa

Ogni blocco ha un effetto fisso sulla prontezza. Alcuni hanno anche una `PlatformCondition` verso il Core (RFC-002 §6).

| Blocco | Prontezza massima | `PlatformCondition` | Note |
|---|---|---|---|
| `BLUETOOTH_OFF` | `UNAVAILABLE` | `RADIO_OFF` | In sessione vale AND-018 |
| `BLUETOOTH_PERMISSION_MISSING` | `UNAVAILABLE` | `TRANSPORT_PERMISSION_MISSING` | Rilevabile solo all'avvio: la revoca termina il processo (§8.2) |
| `LOCATION_SERVICES_OFF` | `SETUP_REQUIRED`, solo durante l'associazione | nessuna | Dopo l'associazione non ha effetto |
| `NOTIFICATION_PERMISSION_MISSING` | `UNAVAILABLE` | `ALERT_PERMISSION_MISSING` | Senza notifiche non esiste un segnale visivo in background (ALM-014). Audio e vibrazione restano richiesti |
| `CRITICAL_CHANNEL_BLOCKED` | `UNAVAILABLE` | `ALERT_CHANNEL_BLOCKED` | |
| `SECONDARY_CHANNEL_BLOCKED` | `DEGRADED` | nessuna | Conferma di sessione o avvisi non visibili |
| `EXACT_ALARM_PERMISSION_MISSING`, target ≤ 36 | `DEGRADED` | nessuna | Le scadenze oltre le finestre critiche possono slittare (§8.1) |
| `EXACT_ALARM_PERMISSION_MISSING`, target ≥ 37 | `UNAVAILABLE` | `ALERT_CHANNEL_BLOCKED` | L'audio critico in background richiede il permesso concesso (§9.3) |
| `BACKGROUND_RESTRICTED` | `UNAVAILABLE` | `BACKGROUND_EXECUTION_RESTRICTED` | Avvio dal background e consegna non affidabili |
| `BATTERY_OPTIMIZATION_ACTIVE` | `DEGRADED` | nessuna | Informativo; nessuna richiesta di esenzione non motivata (§8.4) |
| `UNUSED_APP_RESTRICTIONS_ACTIVE` | `DEGRADED` | nessuna | AND-021 |
| `ALERT_TEST_NOT_PASSED` | `DEGRADED` | nessuna | Un test in primo piano non basta (§9.5) |
| `ALARM_VOLUME_MUTED` | `DEGRADED` | nessuna | Il volume è dell'utente: si informa, non si forza |
| `PHONE_BATTERY_LOW` | `DEGRADED` | nessuna | In sessione si mostra un avviso su `nido.warning` (H-14) |
| `DEVICE_NOT_ASSOCIATED` | `NOT_CONFIGURED` o `SETUP_REQUIRED` | nessuna | Per dispositivo |
| `SENSOR_STATE_STALE` | `DEGRADED` | nessuna | Per dispositivo; il rischio lo decide la valutazione del Core |
| `FIRMWARE_UNSUPPORTED` | `UNAVAILABLE` per il dispositivo | nessuna | Comunicato all'engine con `Configure(firmwareSupported = false)` (§7.2) |
| `FULL_SCREEN_INTENT_UNAVAILABLE` | nessun limite | nessuna | Informativo |
| `TRAVEL_CONTEXT_UNAVAILABLE` | nessun limite | nessuna; il runtime invia `MotionChanged(UNKNOWN)` | Informativo. Senza contesto la perdita del collegamento in viaggio dà l'allarme critico dopo *G*, anche al volante (§6.3) |
| `APP_PROCESS_NOT_RUNNING_UNOBSERVABLE` | nessun limite | nessuna | Diagnostica dopo il riavvio |

Regole di calcolo:
- La prontezza è il caso peggiore tra i blocchi attivi, in quest'ordine: `NOT_CONFIGURED`, `SETUP_REQUIRED`, `UNAVAILABLE`, `DEGRADED`.
- **Stato dell'engine e della configurazione.** Limita la prontezza come un blocco, ma non ha un `RuntimeBlocker`: l'interfaccia ricava il motivo dallo snapshot dell'engine o, per la configurazione, dalla diagnostica del runtime.

  | Caso | Prontezza massima |
  |---|---|
  | Engine non in esecuzione, dispositivo abilitato non ancora valutato, disattivato nell'engine o di classe `RESEARCH_ONLY` | `UNAVAILABLE` per il dispositivo |
  | Salvataggio dello stato degradato (`persistenceDegraded`) o stato perso (`stateLost`) | `DEGRADED` |
  | Sessione aperta con valutazione diversa da `MONITORING` | `DEGRADED` per il dispositivo |
  | Dispositivo associato ma non abilitato | `SETUP_REQUIRED` per il dispositivo |
  | Configurazione del runtime non leggibile | `UNAVAILABLE` |
  | Configurazione del runtime persa, senza dispositivi abilitati | `SETUP_REQUIRED` |

- Senza blocchi e senza i limiti del punto precedente, la prontezza è `MONITORING_READY` se non c'è una sessione aperta e `MONITORING_ACTIVE` se c'è. Sotto L3 entrambi diventano `EXPERIMENTAL_ACTIVE` (AND-022).
- I blocchi del telefono valgono per tutti i dispositivi; quelli segnati «per dispositivo» valgono solo per il dispositivo interessato. La prontezza aggregata è il caso peggiore tra i dispositivi abilitati.
- Un dispositivo non connesso fuori sessione **non** è un blocco: è lo stato normale dell'auto parcheggiata.
- Ogni cambio di radio o di permesso produce un `ConditionsChanged` con l'**insieme completo** delle condizioni presenti. Il Core decide la causa locale dalle condizioni, non dalla causa dell'evento di collegamento.
- La prontezza non sostituisce la valutazione: un rischio irrisolto si mostra sempre in evidenza, sopra la prontezza.

### 6.2 Configurazione guidata

- Spiegare perché serve l'accesso ai dispositivi vicini e chiedere i permessi Bluetooth nel contesto d'uso.
- Chiedere `POST_NOTIFICATIONS` e il permesso di allarme esatto nel contesto d'uso, poi verificare i canali.
- Associare il dispositivo e verificarne il firmware. Chiedere all'utente un **cambio di stato di prova** (caricare il cuscino, chiudere la clip) per confermare di aver associato il dispositivo giusto (AND-024, H-22).
- Far confermare la dichiarazione sulla coesistenza con l'app originale (§4.4).
- Chiedere di disattivare l'ibernazione per Nido (AND-021). La documentazione Android cita l'associazione a dispositivi companion tra i casi che giustificano la richiesta.
- Eseguire il **test d'avviso** di §9.5, etichettato «solo prova».
- Spiegare Non disturbare, volume degli allarmi, risparmio energetico, arresto forzato, riavvio senza sblocco e il limite del telefono lasciato in auto, senza promettere esenzioni.
- Non dichiarare pronto il sistema se il sensore non è osservabile o se il percorso d'avviso è bloccato.
- Proporre il contesto di viaggio (§6.3) come scelta facoltativa, spiegando che cosa cambia: con il permesso, una perdita del collegamento mentre si guida dà un avviso e l'allarme parte quando si scende dall'auto; senza, l'allarme è subito critico.

### 6.3 Contesto di viaggio

Serve a D-01: con il telefono in un veicolo in movimento la perdita del collegamento dà un avviso, e l'allarme critico parte alla fine del viaggio (RFC-003 §5.5, RFC-004 §4). Il runtime traduce le sorgenti di piattaforma in `PhoneMotion` e invia `MotionChanged` a ogni cambio di categoria e, per riconfermare la categoria corrente, almeno ogni `motionRefreshMs`, minore di `motionMaxAgeMs` del Core (RFC-003 §5.5): senza conferme il Core tratta il contesto come `UNKNOWN`. All'avvio del servizio e dopo ogni ripristino invia `UNKNOWN`, finché una sorgente non fornisce un dato corrente: mai un valore in cache. Una sorgente che riporta solo transizioni non basta da sola a riconfermare `VEHICLE_MOVING`: serve una lettura periodica, per esempio della velocità. La riconferma parte solo se dopo l'ultimo invio è arrivata una lettura nuova: ripetere un dato vecchio ne allungherebbe la validità nel Core.

Sorgenti candidate, da scegliere con le misure di M2:

- riconoscimento delle transizioni di attività di Google Play services (`IN_VEHICLE`, `WALKING`/`RUNNING`/`ON_FOOT`, `STILL`), con il permesso `ACTIVITY_RECOGNITION`. Non richiede la posizione, ma dipende da Google Play services;
- velocità dalla posizione (GPS), con il permesso di localizzazione. In background può richiedere un tipo di servizio in foreground aggiuntivo o il permesso di localizzazione in background: da verificare in M2 insieme alla dichiarazione Play (§5).

Regole di traduzione, prudenti:

- `VEHICLE_MOVING` solo con un'indicazione di veicolo **e** di movimento: transizione `IN_VEHICLE` confermata, oppure velocità sostenuta oltre una soglia sopra la corsa a piedi. Con sorgenti in disaccordo non si invia `VEHICLE_MOVING`;
- `ON_FOOT` appena una sorgente lo riconosce: l'uscita a piedi deve arrivare al Core il prima possibile;
- `STATIONARY` per un veicolo fermo riconosciuto (`STILL`) e per `IN_VEHICLE` con una velocità corrente non sostenuta oltre la soglia, anche nulla: può essere una coda, oppure l'adulto che si allontana a piedi con il riconoscimento in ritardo. Non è mai `VEHICLE_MOVING`, così il rinvio dell'allarme resta limitato (H-34); il limite della sosta è `vehicleStopToleranceMs` nel Core, non nel runtime. Con la sola velocità della posizione, un movimento sotto la soglia del veicolo è `UNKNOWN`, mai `STATIONARY`: a piedi non si distingue da una coda;
- `UNKNOWN` con sorgente assente o disattivata, permesso negato o revocato, servizi di localizzazione spenti, dati più vecchi di un'età massima, Google Play services non disponibile.

Il contesto non è un blocco: senza contesto Nido funziona come prima di D-01, con un allarme critico più frequente al volante. Lo stesso vale dopo un ripristino del processo con il collegamento già perso, e per una perdita nei primi `coTravelMinMs` di un viaggio.

**Privacy.** Anche la sola sequenza delle categorie con i loro istanti descrive gli spostamenti di una persona. Nello stato persistito resta solo il `MotionStatus` corrente; l'audit registra la categoria solo quando decide una regola (R5b, interruzione); l'esportazione diagnostica non contiene la sequenza delle categorie (AND-023). La latenza del riconoscimento del passaggio a piedi, i falsi `VEHICLE_MOVING` (per esempio su un mezzo pubblico) e il consumo di batteria si misurano in M2 (AND-T43…T46, H-34). Nessuna coordinata viene registrata (AND-023, AND-T40).

## 7. Trasporto BLE

```text
UNASSOCIATED -> CONNECTING -> DISCOVERING_SERVICES -> IDENTIFYING -> SYNCHRONIZING -> ACTIVE
ACTIVE -> LINK_LOST -> RECOVERY_PENDING -> CONNECTING
ANY -> BLOCKED / UNSUPPORTED / FAULT
```

### 7.1 Regole generali

- `BleTransportManager` implementa `GattLink` (RFC-002 §7.2). Le operazioni GATT sono serializzate per dispositivo, con timeout, cancellazione e `BluetoothGatt.close()` pulito.
- **Identificativo di connessione.** Ogni `LinkChanged(deviceId, state, cause, connectionId)` porta un `connectionId` crescente per dispositivo (RFC-002 §6). L'istante di ricezione lo assegna l'engine.
  - Il runtime assegna un nuovo `connectionId` a ogni tentativo di connessione. Per lo stesso id gli stati avanzano soltanto, da `CONNECTING` a `CONNECTED`, e poi a `DISCONNECTED` o `UNAVAILABLE`.
  - Il contatore è persistito prima dell'uso nella configurazione del runtime e non riparte mai da un valore più basso, nemmeno dopo un riavvio.
  - Dopo `close()` il runtime scarta i callback ritardati della vecchia connessione. Se arrivassero comunque all'engine, il Core li rifiuterebbe come obsoleti.
- **Causa.** `cause` è obbligatoria per `DISCONNECTED` e `UNAVAILABLE` ed è solo informativa: il Core decide la causa locale dalle `PlatformCondition` presenti. La corrispondenza con `LinkCause` (RFC-002 §6) è questa:
  - stato `0x08` nel callback di disconnessione → `TIMEOUT`. Il valore si confronta come numero grezzo, perché la costante pubblica `8` è `GATT_INSUFFICIENT_AUTHORIZATION` (API 33) e `GATT_CONNECTION_TIMEOUT` vale `147` (API 35);
  - radio spenta (AND-018) → `RADIO_OFF`;
  - disconnessione chiesta da Nido → `REQUESTED`;
  - perdita del bond o errori del dispositivo → `DEVICE_ERROR`;
  - prova di vitalità fallita (AND-017) o silenzio di un sensore `HEARTBEAT` (AND-026) → `TIMEOUT`, anche se è Nido a chiudere il `BluetoothGatt`;
  - qualunque altro valore → `UNKNOWN`. Lo stato grezzo si registra sempre in diagnostica.
- **Revoca di un permesso.** Su Android la revoca di un permesso di runtime termina il processo, quindi il runtime non può emettere un evento di revoca (§8.2). `PERMISSION_DENIED` si usa solo quando il permesso manca già all'avvio, insieme alla condizione `TRANSPORT_PERMISSION_MISSING`.
- **Latenza di rilevamento.** La disconnessione arriva circa un supervision timeout dopo l'ultimo pacchetto ricevuto. In AOSP il valore predefinito è 5 s, e `requestConnectionPriority` lo riporta a 5 s; OEM e periferiche possono però cambiarlo. Si misura per profilo e telefono (H-21, AND-T29). La grazia di RFC-003 si somma a questo ritardo.
- Le UUID di servizi e caratteristiche e i requisiti di sicurezza si verificano contro il profilo. L'MTU negoziato può differire da quello richiesto: il protocollo non deve dipendere da un MTU piccolo.
- `onConnectionStateChange(CONNECTED)` non implica sottoscrizioni attive né uno stato corrente.
- Più dispositivi: identificativi, code, osservazioni e incidenti restano isolati.
- Scansione, GATT e callback di presenza non sostituiscono lo stato reale della seduta.

### 7.2 Sequenza a ogni connessione (AND-014)

1. `connectGatt` con un nuovo `connectionId`; l'evento `LinkChanged(CONNECTING)` è facoltativo.
2. Connessione stabilita: `submit(LinkChanged(CONNECTED))`. Il runtime attende che l'engine abbia accettato l'evento prima di proseguire.
3. Scoperta dei servizi, poi `identify`, **a ogni connessione e non solo alla prima**: il firmware può cambiare con un aggiornamento fatto dall'app del produttore. Se `Identification` è `Unsupported`, oppure se il firmware non è tra le `firmwareVersions` del profilo, il runtime non raccoglie `attach`. Comunica l'esito con `Configure(firmwareSupported = false)` e mostra `FIRMWARE_UNSUPPORTED`. In sessione il Core continua a valutare il dispositivo (RFC-003).
4. Raccolta di `attach`. Gli eventi dell'adattatore vanno all'engine in ordine.
5. Alla caduta: `LinkChanged(DISCONNECTED, causa)` con lo stesso `connectionId`, poi `close()`.

### 7.3 Riconnessione (AND-019)

- La richiesta persistente (`autoConnect = true`, `TRANSPORT_LE`) resta attiva mentre il processo è attivo, il dispositivo è associato e il monitoraggio è abilitato. È ciò che permette, quando il genitore torna all'auto, il passaggio dell'incidente a `RESOLUTION_PENDING` con una lettura fresca e poi la chiusura per evidenza con `SESSION_ENDED_EMPTY` (RFC-004 §6).
- Le connessioni dirette (`autoConnect = false`) servono solo per un avvio rapido. Hanno retry limitati con jitter, poi si torna alla richiesta persistente.
- Errore `133` o altri fallimenti di connessione: `close()` e nuovo tentativo con backoff. Non sono mai un'assenza; un retry non sospende mai la valutazione.
- Se il profilo dichiara `requiresBonding` o indirizzi privati risolvibili, si usa il bond.
- In sessione il runtime non chiude volontariamente un collegamento attivo. Un collegamento che non risponde (AND-017) o tace (AND-026) non è attivo. Se deve chiuderne uno attivo, per esempio per una coda GATT bloccata, l'evento è `LinkChanged(DISCONNECTED, REQUESTED)`. Per il Core è una perdita non locale, compatibile con un allontanamento (RFC-002 §6): la riconnessione deve completarsi entro la grazia, altrimenti si apre un incidente.

### 7.4 Vitalità e stato dell'adattatore

- **AND-017, vitalità.** Senza traffico un sensore `ON_CHANGE` è indistinguibile da un collegamento morto che non ha notificato la caduta. La prova periodica di vitalità chiude questo vuoto (H-25). Per `READ_ON_DEMAND` fa da prova la lettura periodica stessa; per `HEARTBEAT` vale AND-026.
- **AND-026, silenzio di un sensore `HEARTBEAT`.** L'età massima del record rende il dato `STALE`, ma non chiude il collegamento: se lo stack si blocca senza callback resterebbe solo un avviso (`OBSERVATION_STALE`), mai critico e senza riconnessione. Un profilo solo a notifiche non ha operazioni GATT che possano fallire al suo posto.
  - Il silenzio si misura su **tutto** il traffico ricevuto. Se il primario tace ma arrivano altre notifiche, il collegamento funziona: resta l'avviso del Core.
  - Senza sottoscrizioni attive il dispositivo non ha modo di mandare dati, e il silenzio da solo non prova nulla. Accade con un firmware non supportato (§7.2, passo 3): chiudere comunque farebbe cadere di continuo un collegamento che funziona e, in sessione, produrrebbe un allarme critico causato da Nido. Per questo il runtime ripete prima l'ultima lettura riuscita, di norma quella del firmware. Se riesce, il collegamento è vivo e resta l'avviso del Core (R7), per esempio `FIRMWARE_UNSUPPORTED`. Se fallisce, non si completa in tempo o nessuna lettura è mai riuscita, il collegamento si chiude con `TIMEOUT`: Nido non può distinguere una periferica viva da una bloccata e risponde al caso più grave, anche a costo di un falso allarme. In questa situazione `primaryGap` di solito è già scaduto, quindi l'allarme critico può essere immediato, senza grazia. Le letture di un adattatore `HEARTBEAT` non devono cambiare lo stato del dispositivo, perché il runtime può ripeterle: si verifica al gate G0. A schermo spento questa prova ha la cadenza `linkLivenessIdleMs` (AND-025).
  - `heartbeatSilenceMs` non precede mai l'età massima: qualche notifica persa produce prima il dato `STALE`, poi la chiusura. Non supera l'età massima più `syncTimeoutMs`: oltre, `primaryGap` scade prima della fine della grazia, e una riconnessione rapida non eviterebbe l'allarme critico (RFC-003 R5). Resta sotto `coTravelMinMs` perché un collegamento già morto non risulti connesso per tutto un viaggio (RFC-003 §5.5).
  - A schermo spento la chiusura può arrivare in ritardo. La grazia può allora essere già trascorsa, e l'allarme critico è immediato. Un ritardo oltre `coTravelMinMs` può far classificare la perdita come «in viaggio», con un solo avviso: il ritardo si misura (H-25, H-34).
  - Per il Core è una perdita non locale. Con il seggiolino occupato, se la riconnessione non si completa entro la grazia, si apre l'allarme critico; in viaggio valgono le regole della perdita in viaggio (RFC-003 §5.5).
  - Se il dispositivo si riconnette ma continua a tacere, il collegamento torna `CONNECTED` ma `primaryGap` resta aperto (RFC-003 §7.1, OBS-015). Finché è connesso vale un avviso (R7). Alla prima chiusura dopo `primaryGap.transientUntil` vale subito R6, cioè l'allarme critico, senza altra grazia. Le riconnessioni mute non risolvono l'incidente.
  - Una perdita dopo una riconnessione avvenuta durante il viaggio non è «in viaggio» (RFC-003 §5.5, condizione 2): un dispositivo che si riconnette e tace può quindi dare l'allarme critico anche al volante. È la risposta di SAF-007 a un dubbio non risolto; il limite si dichiara (H-25).
- **AND-025, schermo spento.** Le due cadute si scoprono in modo diverso:
  - *collegamento perso* (telefono lontano): il controller Bluetooth lo rileva dopo il supervision timeout e il callback sveglia il processo. Non serve la prova di vitalità. Da confermare per telefono a schermo spento (AND-T29);
  - *periferica bloccata che tiene vivo il collegamento radio*: la scopre solo la prova. Con i soli timer sono state misurate pause di circa 30 minuti a schermo spento (Pixel 9a, una notte).

  Per il secondo caso la prova usa un allarme di sistema con cadenza `linkLivenessIdleMs`, più larga di `linkLivenessMs`. La cadenza reale è limitata dalla quota di Doze, condivisa con le scadenze dell'engine (§8.1): le scadenze hanno la precedenza e la prova si accoda al loro allarme quando sono vicine. Un wake lock per tutta la sessione è escluso (AND-011).
- **AND-018, radio.** In AOSP, allo spegnimento dell'adattatore `GattService.cleanup()` svuota i client GATT senza notificarli. Se il runtime aspettasse `onConnectionStateChange`, il collegamento resterebbe `CONNECTED` e alla riaccensione lo stato si congelerebbe come corrente (H-25). Per questo valgono le regole di AND-018.
- **Riavvio dello stack Bluetooth.** Se il sistema lo segnala con `ACTION_STATE_CHANGED`, vale AND-018. Altrimenti lo rilevano la prova di vitalità o il fallimento delle operazioni GATT, con causa `TIMEOUT`, cioè compatibile con un allontanamento. Il comportamento si misura (AND-T31).

## 8. Scadenze, sospensione della CPU e ripristino

### 8.1 Scadenze

Un FGS **non** impedisce la sospensione della CPU. `Handler`, `Thread.sleep` e i delay delle coroutine si basano su orologi che si fermano nel deep sleep. A schermo spento, quindi, una grazia di pochi secondi o uno step di escalation possono slittare di molto (H-20).

`WakeDeadlineScheduler` implementa la porta `DeadlineScheduler` (RFC-007): `scheduleAt(at, urgency, onDeadline)` sostituisce la scadenza precedente e `cancel()` la annulla. Alla scadenza il runtime chiama `onDeadline`, fornito dall'engine, che invia un `Tick` (RFC-007 §4.1).

- Gli istanti sono sempre in `SystemClock.elapsedRealtime()`.
- **`urgency = CRITICAL_WINDOW`.** Wake lock parziale con timeout fino alla scadenza più un margine, timer nel servizio e, se concesso, un allarme esatto come rete di sicurezza. Il wake lock si rilascia appena la finestra si chiude. Le finestre critiche attese sono:
  - collegamento interrotto entro la grazia (`linkLossGraceMs` o `recoveryGraceMs`);
  - sincronizzazione in corso durante una sessione (`syncTimeoutMs`);
  - conferma della fine della sessione (`sessionEndConfirmMs`);
  - causa locale in sessione fino a `localLossEscalationMs`;
  - perdita in viaggio: fine della sosta (`vehicleStopToleranceMs`) ed età massima del contesto (`motionMaxAgeMs`), RFC-003 §11;
  - incidenti `CRITICAL` o `EMERGENCY` attivi;
  - consegna in corso.

  Quali scadenze sono critiche lo decide l'engine (RFC-007).
- **`urgency = NORMAL`.** `AlarmManager.setExactAndAllowWhileIdle` con `PendingIntent`, se il permesso è concesso. Senza permesso si usa un allarme non esatto, si registra il blocco e si misura la latenza.
- **Doze.** In Doze gli allarmi `…AllowWhileIdle` hanno una frequenza limitata per app. Le fonti non concordano: la pagina su Doze parla di circa 9 minuti, il reference di `AlarmManager` di valori da circa 1 a 15 minuti, e il codice AOSP usa quote orarie che dipendono dal permesso e dal target. Il limite si misura per telefono (AND-T25) e non sostituisce il wake lock nelle finestre critiche.
- La variante di `setExactAndAllowWhileIdle` con `OnAlarmListener` (API 37) ha una quota più bassa e può essere annullata se il processo non ha componenti attivi: è **vietata** per le scadenze critiche.
- `setAlarmClock` non è soggetto ai limiti di Doze, ma l'utente lo vede come sveglia programmata. Si valuta in M4 per l'escalation.
- I wake lock prolungati pesano sulle metriche di Play: 2 h o più in 24 h, anche con un FGS attivo. La strategia si misura (AND-T25) e non si estende a tutta la sessione.
- Mai `WorkManager`, `JobScheduler` o `scheduleAtFixedRate` per tempi critici.

### 8.2 Terminazione e ripartenza

| Evento | Effetto sulla piattaforma | Ripartenza e limite |
|---|---|---|
| Dispositivo in portata | Evento di presenza CDM | Solo associazioni compatibili; latenza non documentata; nessun evento se il dispositivo era già presente (AND-T36) |
| Utente apre Nido | Riconciliazione completa | Solo quando l'app è in primo piano |
| `BOOT_COMPLETED` | Ripristino dello stato desiderato, avvio di `connectedDevice` | Arriva solo dopo il primo sblocco (AND-021). Nessun avvio immediato garantito. FGS senza while-in-use (§9.3) |
| Riavvio senza sblocco | Nessun componente gira: lo storage predefinito, che contiene Room, è cifrato con le credenziali | Nido non gira finché l'utente non sblocca il telefono (AND-021, H-32). In M5 si valuta `LOCKED_BOOT_COMPLETED` (§8.3) |
| `MY_PACKAGE_REPLACED` | Riconciliazione dopo l'aggiornamento | Nessuna continuità garantita; causa `APP_UPDATED` |
| Bluetooth spento o riacceso | AND-018 | La consegna dei broadcast può variare: si misura (AND-T31) |
| Revoca di un permesso di runtime | Il sistema termina il processo (`REASON_PERMISSION_CHANGE`) | **Nessun avviso possibile finché l'app non riparte.** Senza `BLUETOOTH_CONNECT` la ripartenza utile richiede l'apertura dell'app (H-31) |
| Revoca di `SCHEDULE_EXACT_ALARM` | L'app viene fermata e tutti gli allarmi esatti futuri sono annullati; il broadcast di stato arriva solo alla concessione | Causa registrata alla ripartenza; prontezza ricalcolata (§6.1) |
| «Stop» dal Task Manager (Android 13+) | Processo e servizio terminati senza callback; job e allarmi restano | Ripartenza al successivo trigger ammesso, con l'avviso di AND-016. Che presenza CDM e boot la riattivino è dedotto da AOSP, non documentato: si misura (AND-T03) |
| Arresto forzato | App nello stato stopped: nessun broadcast né allarme finché l'utente non la riapre. Da Android 15 tutti i `PendingIntent` sono annullati | Ripartenza solo all'apertura (o con `BOOT_COMPLETED` all'uscita dallo stato stopped), con l'avviso di AND-016 (AND-T34) |
| Rimozione dai recenti | Con un FGS attivo AOSP non termina il servizio; alcuni OEM sì | Se il processo termina, si riparte come nelle righe precedenti, con l'avviso di AND-016 (AND-T02) |
| Terminazione da parte del sistema o del gestore energetico dell'OEM | Nessun ripristino autonomo garantito | Intervallo registrato al successivo avvio (AND-T35) |
| Ibernazione | Permessi di runtime revocati; niente job né allarmi in background | AND-021 (AND-T33) |

**Mai** overlay nascosti, servizi di accessibilità, esenzioni dalla batteria non motivate, né allarmi esatti usati per aggiramenti non documentati. Le esenzioni richieste devono essere motivate, sotto il controllo dell'utente e conformi alle policy dello store.

### 8.3 Direct Boot e ibernazione (AND-021)

- **Direct Boot.** `BOOT_COMPLETED` arriva solo dopo il primo sblocco, e fino ad allora lo storage cifrato con le credenziali non è accessibile. Se il telefono si riavvia durante un viaggio e nessuno lo sblocca, Nido non gira.
  - In M5 si valuta un componente `directBootAware` che, a `LOCKED_BOOT_COMPLETED`, legga uno stato minimo nello storage cifrato del dispositivo: sessione aperta sì/no e numero di dispositivi associati. Con una sessione aperta mostrerebbe un avviso: «riavvio durante il monitoraggio: sblocca il telefono e verifica il seggiolino».
  - Lo stato minimo non contiene nomi, identificativi Bluetooth né dati personali. La documentazione Android raccomanda di usare lo storage del dispositivo solo per ciò che serve prima dello sblocco.
- **Ibernazione.** Allarmi e job non contano come uso dell'app; un servizio legato da un'altra app o dal sistema sì. Che questo valga per il `CompanionDeviceService` è una deduzione da verificare, e che un FGS in esecuzione conti come uso non è documentato: si misura.
  - La diagnostica controlla `PackageManagerCompat.getUnusedAppRestrictionsStatus` a ogni avvio.
  - La configurazione guidata porta l'utente all'impostazione con `IntentCompat.createManageUnusedAppRestrictionsIntent`.
  - In AOSP l'associazione CDM esenta dal reset automatico dei permessi, ma non è documentato e non si usa.

### 8.4 Batteria

- L'ottimizzazione della batteria attiva è un blocco informativo (§6.1). Nido non chiede l'esenzione senza una motivazione misurata e conforme alle policy di Play.
- La batteria del telefono è un elemento del sistema che emette l'allarme (H-14). Sotto una soglia, da fissare in M5, in sessione il runtime mostra un avviso su `nido.warning`. Il risparmio energetico automatico si misura (AND-T41).

## 9. Consegna degli allarmi

### 9.1 Canali di notifica

- `nido.monitoring`: stato continuo e notifica del servizio, bassa interruzione.
- `nido.session`: conferma di avvio della sessione (`SESSION_CONFIRMATION`, Allegato A 1(c)).
- `nido.warning`: monitoraggio degradato, batteria, permessi, ripresa dopo un arresto (AND-016).
- `nido.critical`: incidenti `CRITICAL` ed `EMERGENCY`, alta importanza, `CATEGORY_ALARM`.

Regole sui canali:
- Importanza, suono e bypass di Non disturbare di un canale li controlla l'utente dopo la creazione. Il codice non li forza e non crea canali nuovi per aggirare le sue scelte.
- Su Android 13 e successivi, senza `POST_NOTIFICATIONS` **nessuna** notifica è visibile, nemmeno quelle di allarme. Lo stato si verifica a ogni avvio di sessione.
- L'utente può chiudere la notifica del servizio (Android 13+, anche `setOngoing(true)` da Android 14). Il servizio continua: l'app ripristina lo stato visibile alla riapertura e la diagnostica registra la chiusura (AND-T42).
- Un `ALERT_UPDATE` pubblica la notifica dell'incidente con lo stesso identificativo, anche se è stata rimossa: al ripristino ricrea quelle cancellate con il processo, per esempio da un arresto forzato (RFC-004 §10).
- Il full-screen intent non è concesso automaticamente a Nido: si usa solo se l'utente lo concede, altrimenti si invia una notifica heads-up ad alta priorità.
- Se il sistema attenua le notifiche ripetute della stessa app («notification cooldown», da verificare), questo vale anche per gli aggiornamenti degli allarmi. Si misura in AND-T26.

### 9.2 Audio e vibrazione

`PlatformAlarmDelivery` implementa la porta `AlertDelivery` (RFC-007): `execute(intent)` restituisce un `DeliveryOutcome(status, failureCode)` appena la piattaforma accetta o rifiuta la richiesta, e per un allarme continuo appena il suono o la vibrazione partono. Gli esiti successivi passano dal flusso `updates`. La ricevuta la costruisce l'engine.

- L'allarme `CRITICAL` riproduce un suono con `USAGE_ALARM` dal servizio, con una vibrazione in parallelo alla notifica. Audio e vibrazione non dipendono dal permesso notifiche (ALM-014).
- **Allarme continuo.** Un `AlarmIntent` con `continuous = true` suona o vibra in loop fino all'`ALERT_STOP` dello stesso incidente o a un nuovo `ALERT` che lo sostituisce. Se il loop termina da solo, per esempio per la perdita dell'audio focus o per un errore del player, `PlatformAlarmDelivery` lo riporta con un `DeliveryUpdate` `FAILED` e l'engine pianifica una nuova richiesta (RFC-004 §8, ALM-020).
- **Audio condiviso.** Più incidenti possono chiedere audio e vibrazione insieme. `PlatformAlarmDelivery` tiene un conteggio dei contributi per incidente e ferma suono o vibrazione solo quando nessun incidente ha più un `ALERT` continuo attivo. Un `ALERT_STOP` ferma soltanto il contributo del proprio incidente.
- **Ordine.** Per ogni incidente e canale `PlatformAlarmDelivery` ricorda l'ultimo `intentSeq` ricevuto e ignora gli intenti precedenti (RFC-007 §4.2, ENG-018). `execute` rispetta la cancellazione: se è annullata prima dell'avvio, il suono non parte.
- **Intensità.** `AlertIntensity` (`NORMAL`, `HIGH`, `MAX`) è il guadagno del player entro il volume dello stream allarme. Il runtime non chiama mai `setStreamVolume`: il volume è dell'utente.
- Lo stream allarme non è ammutolito dalla modalità silenziosa o vibrazione, ma con il volume dell'allarme a zero non si sente (`ALARM_VOLUME_MUTED`). In Non disturbare gli allarmi passano con la policy predefinita e in modalità priorità; in «silenzio totale» sono ammutoliti. Si misura (AND-T08, AND-T26), non si promette.
- Come secondo percorso acustico si valuta in M4 il suono del canale `nido.critical`, riprodotto dal sistema con `USAGE_ALARM` e `FLAG_INSISTENT`. È da misurare.

### 9.3 Audio in background (Android 17)

Le regole della pagina di Android 17 sull'audio in background:
- **Per tutte le app, qualunque sia il target:** per riprodurre audio o chiedere l'audio focus serve un'activity visibile oppure un FGS diverso da `shortService`. Il `MonitoringService` di tipo `connectedDevice` soddisfa la regola.
- **Con target 36 o inferiore:** basta l'FGS `connectedDevice`.
- **Con target 37 o superiore:** in background serve in più la capability while-in-use. Non serve solo se il permesso di allarme esatto è **concesso** e l'audio usa `USAGE_ALARM`. Un FGS avviato dal background, per esempio da presenza CDM o dal boot, di norma non ha la capability while-in-use: con target 37 il permesso concesso è quindi un prerequisito (§6.1).
- Il comando `adb shell cmd audio set-enable-hardening enable` impone la capability while-in-use anche con il permesso di allarme esatto: è il caso peggiore.

Il fallimento è **silenzioso**: l'audio viene soppresso e `requestAudioFocus` restituisce `AUDIOFOCUS_REQUEST_FAILED`. Per questo:

- `PlatformAlarmDelivery` controlla l'esito della richiesta di audio focus e, se fallisce, riporta `CHANNEL_BLOCKED`. La ricevuta `BLOCKED` apre `ALERT_PATH_COMPROMISED` e fa ritentare la richiesta dopo `localAlertRetryMs` (RFC-004 §8).
- La concessione si verifica sullo stato effettivo del permesso; il metodo si definisce in M4. `canScheduleExactAlarms()` da solo non basta, perché può risultare vero anche senza una concessione esplicita (da verificare).
- I test coprono tre configurazioni (AND-T26).

### 9.4 Esito della consegna

```kotlin
enum class PlatformDeliveryResult {
    REQUEST_ACCEPTED, PERMISSION_BLOCKED, CHANNEL_BLOCKED, PLATFORM_REJECTED, UNKNOWN
}
```

`REQUEST_ACCEPTED` **non** prova visualizzazione, riproduzione o percezione umana, e un `notify()` senza eccezioni non è una consegna. La corrispondenza con `DeliveryStatus` è in RFC-004 §9; un loop continuo che termina da solo si riporta con un `DeliveryUpdate` `FAILED` (§9.2).

### 9.5 Test d'avviso

Un test eseguito da un'activity visibile soddisfa le regole su audio, FGS e Doze, mentre l'allarme reale parte da un servizio avviato dal background a schermo spento. Un test superato in primo piano non prova quindi il percorso reale (H-33).

**Quando si può fare (AND-027).** Solo senza dispositivi abilitati, sessioni o incidenti aperti. Con il monitoraggio attivo il servizio è già in esecuzione, forse avviato dall'app visibile: il test riuscirebbe anche dove un allarme vero non partirebbe. Serve anche il permesso di allarme esatto, che consente l'avvio di un servizio in foreground dal background. Se manca, il percorso non è riproducibile.

**Procedura.**
1. L'utente avvia il test dall'app, che spiega che cosa succederà e chiede di spegnere lo schermo. L'esito precedente si cancella subito, in modo durevole. Finché l'allarme non scatta l'app mostra il test in attesa e permette di annullarlo.
2. Nido programma l'allarme esatto, con `setExactAndAllowWhileIdle` e un `PendingIntent` proprio, distinto da quello delle scadenze dell'engine (§8.1), solo quando nessuna activity è più visibile. L'intervallo è più lungo del periodo in cui Android considera l'app ancora visibile e le permette di avviare un servizio: altrimenti il test proverebbe quell'esenzione, non quella dell'allarme esatto. Il valore si misura in M4. Se l'app torna visibile prima dell'allarme, la programmazione si annulla e riparte da capo. Nel frattempo non è attivo alcun servizio in foreground.
3. Quando l'allarme scatta, Nido controlla lo schermo spento, nessuna activity visibile e nessun servizio già in foreground. Se una condizione manca il test **non è valido**: non suona e si può ripetere; l'esito precedente resta cancellato (passo 1).
4. Il receiver avvia il servizio in foreground. L'avviso parte dal servizio con la stessa `PlatformAlarmDelivery` dell'allarme reale: suono, vibrazione continua e notifica su `nido.critical`, con testo «solo prova». Non passa dal Core: non crea incidenti e non entra nell'audit.
5. L'avviso dura almeno qualche secondo, perché emergano anche i guasti successivi all'avvio. Se un'activity di Nido diventa visibile prima di questa durata, l'avviso si ferma e il test non è superato: con l'app visibile le restrizioni sull'audio cadono, e l'utente potrebbe percepire un suono che in background non c'era. Dopo la durata minima si ferma appena un'activity diventa visibile, o dopo un tempo massimo. L'app chiede poi, separatamente, se **prima di aprirla** l'utente ha sentito il suono, sentito la vibrazione e visto la notifica.

**Esito.** Si registrano l'esito di ogni canale, compresi l'audio focus e i guasti successivi all'avvio, e, a parte, le tre risposte dell'utente. Il test è superato solo con tutti gli esiti accettati **e** tre risposte positive. Su un telefono senza vibratore il test non si supera: il limite si dichiara.

Valgono come test **non superato** anche: l'allarme che non scatta entro una tolleranza, l'avvio del servizio negato, il processo terminato durante l'avviso e le domande rimaste senza risposta. Per questo l'esito precedente si cancella all'avvio del test: nessun caso richiede che il processo sia ancora attivo per registrare il fallimento.

- Se durante il test si abilita un dispositivo, il test si annulla: non deve confondersi con un allarme reale.
- Se il percorso in background non è riproducibile sul telefono, il test in primo piano vale solo come prova di percezione. La prontezza resta `DEGRADED` (`ALERT_TEST_NOT_PASSED`) e il limite si dichiara.
- Il test si ripete dopo ogni aggiornamento di Android o dell'app e dopo un cambio del target SDK. L'esito si salva con la versione del sistema, quella dell'app e il target SDK: se una di queste cambia, l'esito non vale più. Per ripeterlo bisogna disattivare il monitoraggio. Nido non lo disattiva da sola: segnala il blocco.
- Il test prova l'avvio da allarme esatto. Non prova l'avvio dalla presenza CDM o dopo un riavvio (AND-T16, AND-T28), né il comportamento in Doze prolungato (AND-T25).
- Un test superato prova quel percorso, su quel telefono e in quel momento. Non garantisce un allarme futuro.

## 10. Persistenza e ripristino

- **Stato di sicurezza.** `RoomStateStore` implementa `StateStore` (RFC-007):
  - `load()` restituisce un `LoadResult` (`Empty`, `Loaded` o `Unreadable`);
  - `commit(StateCommit)` salva in un'unica transazione lo snapshot completo `PersistedState`, cioè stato di sicurezza, incidenti, outbox, ricevute e audit. Lo serializza `core-engine` e Room lo conserva come blob versionato.
- **Configurazione del runtime.** Associazioni, stato desiderato del monitoraggio, profili, versioni degli adattatori e contatore `connectionId` stanno in tabelle separate gestite dal runtime. A ogni avvio il runtime invia all'engine un `Configure` per dispositivo, poi `ConfigurationCompleted`. Se la configurazione non si riesce a leggere, `ConfigurationCompleted` non si invia. Dopo un `Configure` rifiutato e corretto si invia di nuovo.
- **Esito del test d'avviso.** Si conserva con le versioni per cui vale (§9.5), fuori dallo stato di sicurezza. Se non si riesce a leggere, il test non è superato.
- **Stato illeggibile.** Se lo stato è `Unreadable`, il runtime lo segnala in diagnostica e invia comunque la configurazione dei dispositivi abilitati. Il Core apre una sessione presunta (RFC-003): possono arrivare falsi allarmi. Lo store segna la perdita in modo durevole prima di spostare o cancellare i dati illeggibili: `load()` restituisce `Unreadable`, mai `Empty`, finché un commit non riesce (RFC-007 §3). Vale anche quando è il gestore di corruzione del database a cancellare il file.
- **Identità del boot.** `BootSessionId` combina `Settings.Global.BOOT_COUNT` (API 24, leggibile senza permessi) con un identificativo generato dall'app al primo avvio dopo il boot. Se `BOOT_COUNT` non è disponibile, ogni avvio del processo genera un identificativo nuovo, che è la via conservativa di RFC-003 §2.
- **Causa della terminazione.** Al riavvio il runtime legge `ActivityManager.getHistoricalProcessExitReasons()` (API 30) e chiama `engine.start(previous)` con `RecoveryGap(cause, detail)`; `previous = null` al primo avvio assoluto. L'intervallo non osservato lo ricava l'engine dall'ultimo commit.

  | Fonte | `TerminationCause` |
  |---|---|
  | `BOOT_COUNT` cambiato | `DEVICE_REBOOT` |
  | `MY_PACKAGE_REPLACED` | `APP_UPDATED` |
  | `REASON_USER_REQUESTED` (Task Manager, arresto forzato, rimozione dai recenti su alcuni telefoni) | `USER_REQUESTED`; da API 35 `detail` indica se `wasForceStopped()` |
  | `REASON_PERMISSION_CHANGE` | `PERMISSION_CHANGE` |
  | `REASON_CRASH`, `REASON_CRASH_NATIVE` | `CRASH` |
  | `REASON_ANR` | `ANR` |
  | `REASON_LOW_MEMORY` | `LOW_MEMORY` |
  | Altri motivi di terminazione da parte del sistema | `SYSTEM_KILLED` |
  | Nessuna informazione | `UNKNOWN` |

  `detail` contiene solo il nome grezzo del motivo e dati tecnici, mai dati personali.
- **Backup:** escluso (§5, AND-T39).
- **Privacy.** Nei log predefiniti e nelle esportazioni nessun nome di bambino, coordinata, MAC, nome Bluetooth, numero di serie o identificativo di associazione: questi valori si redigono o si sostituiscono con il `DeviceId` di Nido (AND-T40).

## 11. Interfacce Kotlin del runtime

```kotlin
interface AndroidMonitoringRuntime {
    val health: kotlinx.coroutines.flow.StateFlow<RuntimeHealthSnapshot>
    suspend fun enableMonitoring(deviceId: DeviceId): EnableResult
    suspend fun disableMonitoring(deviceId: DeviceId, riskReviewConfirmed: Boolean = false): DisableResult
    suspend fun reconcile(reason: RecoveryReason)
}

enum class RecoveryReason {
    USER_OPENED_APP, DEVICE_PRESENCE, BOOT_COMPLETED, PACKAGE_REPLACED,
    BLUETOOTH_CHANGED, PERMISSIONS_CHANGED, EXACT_ALARM_PERMISSION_GRANTED,
    PROCESS_RESTARTED
}

sealed interface EnableResult {
    data object Enabled : EnableResult
    data class Degraded(val blockers: Set<RuntimeBlocker>) : EnableResult
    data class Rejected(val blockers: Set<RuntimeBlocker>) : EnableResult
}

sealed interface DisableResult {
    data object Disabled : DisableResult
    data class RequiresRiskReview(val incidentIds: Set<IncidentId>, val sessionOpen: Boolean) : DisableResult
}
```

- `enableMonitoring` è un'impostazione persistente, non un'azione per viaggio.
- `disableMonitoring` senza conferma, con una sessione aperta o incidenti irrisolti, restituisce `RequiresRiskReview`. L'interfaccia chiede allora di verificare il seggiolino e di confermare in due passi. La chiamata con `riskReviewConfirmed = true` invia `Configure(monitoringEnabled = false, riskReviewConfirmed = true)`, e il Core chiude gli incidenti come `MONITORING_DISABLED` (RFC-004).
- Dopo la disattivazione il runtime chiude i collegamenti con `LinkChanged(DISCONNECTED, REQUESTED)`, solo dopo che l'engine ha elaborato il `Configure` (RFC-007 §4.3). Il Core ha già chiuso la sessione (RFC-003 S1), quindi la disconnessione non apre incidenti. Con il monitoraggio abilitato, invece, `REQUESTED` non è mai una causa locale (RFC-002 §6).
- Una terminazione dell'app non equivale a `disableMonitoring` (AND-016).
- Il runtime invia all'engine solo eventi normalizzati di collegamento, condizioni di piattaforma e configurazione, mai valori di occupazione inventati (INV-011).

## 12. Esperienza utente e diagnostica

La schermata principale mostra tre concetti indipendenti:

1. **Stato del sensore:** «Seduta occupata secondo il sensore», «Clip chiusa», «Stato non disponibile».
2. **Salute del monitoraggio:** collegamento, ultimo aggiornamento, permessi, batteria del sensore e del telefono, modalità di ripristino.
3. **Incidente:** rischio attivo, motivo, tentativi di consegna, che cosa verificare ora.

Sono sempre visibili il livello di maturità dell'adattatore e, sotto L3, «sperimentale: non usare come protezione» (AND-022).

Esempi:

- Verde solo con `MONITORING_READY` o `MONITORING_ACTIVE`, quindi solo con un adattatore L3 o superiore e **tutti** i controlli superati. Il testo non promette sicurezza.
- Sperimentale (sotto L3, mai verde): «Sperimentale: non usare come protezione. Collegamento attivo; seduta occupata secondo il sensore.»
- Ambra: «Connessione persa. Ultima rilevazione: seduta occupata. Verifica subito il seggiolino.» Con una clip: «Ultima rilevazione: clip chiusa».
- Ambra, causa locale: «Bluetooth spento durante il monitoraggio: riaccendilo o verifica il seggiolino.»
- Rosso, cuscino: «Il telefono non rileva più il seggiolino, che risultava occupato. Verifica subito il bambino.»
- Rosso, clip: «Il telefono non rileva più la clip del seggiolino, che risultava chiusa. Verifica subito il bambino.» La clip chiusa non prova la presenza (RFC-004 §4).
- Grigio: «Monitoraggio non operativo: autorizzazione Bluetooth mancante.»
- Ripresa (AND-016): «Nido era stata arrestata durante il monitoraggio. Il monitoraggio è ripreso: verifica il seggiolino.»
- Senza strategia automatica: «Attivazione automatica non disponibile per questo dispositivo.»
- Clip: «La clip aperta chiude il monitoraggio ma non prova che il bambino sia stato tolto.»
- Attestazione: azione distinta dalla presa visione, confermata in due passi.

La schermata diagnostica mostra:
- versioni di Android, dell'app e dell'adattatore, firmware, target SDK, strategia di attivazione e modalità di associazione;
- blocchi attivi, ultima osservazione valida ed esito del test d'avviso;
- stato dell'ibernazione e cause delle ultime terminazioni.

L'esportazione avviene solo su azione dell'utente, è redatta secondo §10 e **non contiene payload grezzi** (DEV-010).

## 13. Matrice OEM e Android

Si provano almeno dispositivi rappresentativi di **Google Pixel, Samsung Galaxy, Xiaomi/Redmi, OPPO/OnePlus e Motorola**, con Android 12, 13, 14, 15, 16 e 17 dove disponibili. Non si generalizza da un solo telefono. Le prove usano solo carichi rappresentativi, mai un bambino, e sotto L3 mai un dispositivo usato come protezione reale (AND-013).

| ID | Condizioni | Comportamento atteso |
|---|---|---|
| AND-T01 | Schermo spento, app in background | Osservazioni BLE continue se supportate, altrimenti degrado esplicito |
| AND-T02 | App rimossa dai recenti durante una sessione | Comportamento del servizio misurato per OEM; se il processo termina, alla ripartenza il monitoraggio riprende con l'avviso e la causa (AND-016); nessuna dichiarazione di monitoraggio continuo |
| AND-T03 | «Stop» dal Task Manager durante una sessione (Android 13+) | Nessun callback; alla ripartenza per presenza CDM, allarme o boot il monitoraggio riprende con l'avviso e `USER_REQUESTED` (AND-016); tempo fino alla ripartenza misurato |
| AND-T04 | Bluetooth spento con sessione attiva | `ConditionsChanged` con `RADIO_OFF` e `LinkChanged(DISCONNECTED, RADIO_OFF)`; `MONITORING_DEGRADED` `WARNING`, poi `POSSIBLE_SEPARATION` `CRITICAL` dopo `localLossEscalationMs` (RFC-003 §8, R4→R6); nessun `NO_LOAD` |
| AND-T05 | Revoca di `BLUETOOTH_CONNECT` durante una sessione | Processo terminato dal sistema; nessun avviso finché l'app non riparte; alla ripartenza `RecoveryGap` con `PERMISSION_CHANGE`, `ConditionsChanged` con `TRANSPORT_PERMISSION_MISSING`, valutazione per causa locale; tempo fino alla ripartenza misurato (H-31) |
| AND-T06 | `POST_NOTIFICATIONS` negato | Prontezza `UNAVAILABLE` per il percorso critico; `BLOCKED` registrato; audio e vibrazione ancora richiesti |
| AND-T07 | Canale critico disattivato | Prontezza `UNAVAILABLE`, consegna bloccata e registrata; nessun aggiramento |
| AND-T08 | Non disturbare, modalità silenziosa, volume dell'allarme a zero | Comportamento acustico e aptico misurato, senza presumere aggiramenti; `ALARM_VOLUME_MUTED` segnalato |
| AND-T09 | Risparmio energetico, standby limitato | Intervalli e latenze registrati; differenze OEM |
| AND-T10 | Riavvio con seduta occupata, telefono sbloccato dopo il riavvio | Record storici; nessun `EMPTY_OBSERVED` ripristinato; `DEVICE_REBOOT` |
| AND-T11 | Aggiornamento dell'app | Associazioni e incidenti riconciliati; `APP_UPDATED` |
| AND-T12 | Disconnessione e riconnessione | Lettura fresca richiesta; nessuna auto-risoluzione |
| AND-T13 | Indirizzo BLE ruotante | Associazione e identità verificate |
| AND-T14 | Due sensori | Nessuna contaminazione di eventi o incidenti |
| AND-T15 | Avvio FGS dal background negato | Eccezione gestita, blocco riportato, nessun ciclo di crash |
| AND-T16 | Evento di presenza CDM | Attivazione verificata sui dispositivi supportati; latenza misurata |
| AND-T17 | Risultato di scansione via PendingIntent | Nessun tentativo di avviare il servizio dal background |
| AND-T18 | Processo terminato durante un allarme | Incidente e outbox ripristinati; nessuna ricevuta falsa |
| AND-T19 | Cambio di firmware del dispositivo dopo l'associazione | Firmware riletto alla connessione successiva; `attach` non raccolto e `FIRMWARE_UNSUPPORTED` fino alla validazione |
| AND-T20 | Telefono scarico | Impossibilità di avviso documentata |
| AND-T21 | Test d'avviso (§9.5): (a) a schermo spento; (b) app di nuovo visibile prima dell'allarme; poi schermo acceso o app visibile quando l'allarme scatta; (c) con un dispositivo abilitato; (d) un canale rifiutato, un guasto dopo l'avvio, una risposta negativa, il servizio negato, l'allarme non scattato, l'app aperta prima della durata minima o il processo terminato durante l'avviso; (e) dopo un aggiornamento; (f) annullato dall'utente durante l'attesa, o dispositivo abilitato a test avviato. Ripetere (b), (c), (d) e (f) con un test già superato | (a) Eseguito dal servizio avviato dal background; esito di ogni canale e dell'audio focus registrati, percezione registrata a parte; (b) programmazione annullata e ripartita da capo; poi test non valido, senza suono, e `ALERT_TEST_NOT_PASSED`; (c) test non avviabile, esito precedente invariato; (d) `ALERT_TEST_NOT_PASSED`, anche se il test precedente era superato; (e) l'esito precedente non vale più; (f) allarme annullato o avviso fermato, `ALERT_TEST_NOT_PASSED` (AND-027, H-33) |
| AND-T22 | Job ritardati dalla quota | Nessun tempo critico dipende da job |
| AND-T23 | Abilitazione senza associazione | `SETUP_REQUIRED` |
| AND-T24 | Dispositivo non rilevabile tramite advertising quando è occupato | Strategia diversa da `COMPANION_PRESENCE`; se nessuna strategia automatica è provata, `MANUAL_ONLY` con «attivazione automatica non disponibile»; nessuna falsa prontezza |
| AND-T25 | Grazia, causa locale ed escalation a schermo spento | `DeadlineLateness` misurato per `CRITICAL_WINDOW` e `NORMAL`; frequenza degli allarmi in Doze misurata; wake lock rilasciato alla chiusura della finestra |
| AND-T26 | Allarme critico con servizio avviato dal background, schermo spento | Tre configurazioni registrate separatamente: (a) target 36; (b) target 37 con permesso di allarme esatto concesso, senza `set-enable-hardening enable`; (c) `set-enable-hardening enable`, caso peggiore. In ognuna: suono riprodotto, oppure `CHANNEL_BLOCKED` registrato; mai un silenzio non dichiarato. Si osserva anche l'attenuazione delle notifiche ripetute |
| AND-T27 | Coesistenza: app originale connessa allo stesso dispositivo; Bluetooth dell'auto (audio, vivavoce) attivo sullo stesso telefono | Comportamento di entrambe le app e del collegamento misurato; avviso di incompatibilità; nessuna prova su un dispositivo in uso reale |
| AND-T28 | Viaggi ripetuti senza aprire l'app | Sessione avviata automaticamente ogni volta (Allegato A 1(b)); `SESSION_CONFIRMATION` consegnata dal servizio avviato dal background (REG-03) |
| AND-T29 | Allontanamento del telefono dal seggiolino | Tempo fino a `LinkChanged(DISCONNECTED)` misurato; stato grezzo del callback registrato e `0x08` mappato su `TIMEOUT` |
| AND-T30 | Revoca del permesso di allarme esatto | App fermata e allarmi esatti annullati; alla ripartenza causa registrata, prontezza ricalcolata (`DEGRADED` con target 36, `UNAVAILABLE` con target 37); comportamento delle scadenze misurato |
| AND-T31 | Collegamento bloccato in `CONNECTED`: (a) Bluetooth spento e riacceso; (b) riavvio dello stack Bluetooth; (c) periferica che smette di rispondere senza disconnessione, con sessione attiva | (a) `ConditionsChanged` e `LinkChanged(DISCONNECTED, RADIO_OFF)` senza attendere callback GATT; (b), (c) caduta rilevata da AND-018 o da AND-017 con `TIMEOUT`. In tutti i casi mai `MONITORING` senza un nuovo record dopo la connessione (H-25; nel Core OBS-T46) |
| AND-T32 | Riavvio del telefono con sessione attiva, senza sblocco | Limite documentato; nessuna dichiarazione di monitoraggio prima dello sblocco; dopo lo sblocco ripartenza con `DEVICE_REBOOT`; con il componente `directBootAware` (se adottato in M5), avviso visibile sulla schermata di blocco (H-32) |
| AND-T33 | App non aperta per mesi con il monitoraggio abilitato (ibernazione simulata con gli strumenti di sviluppo) | Stato dell'ibernazione rilevato; permessi revocati segnalati alla ripartenza; prontezza ricalcolata; avviso all'utente |
| AND-T34 | Arresto forzato durante una sessione (Android 15+) | `PendingIntent` annullati; nessuna ripartenza autonoma fino all'apertura; alla riapertura `USER_REQUESTED` con `wasForceStopped`, monitoraggio ripreso con l'avviso (AND-016) |
| AND-T35 | Processo terminato dal sistema o dal gestore energetico dell'OEM, senza azione dell'utente | Intervallo e causa registrati alla ripartenza; tempo fino alla ripartenza misurato per OEM |
| AND-T36 | Dispositivo già presente all'inizio del viaggio (auto parcheggiata in portata) con la strategia A | Sessione avviata anche senza un nuovo evento di comparsa, oppure limite misurato e dichiarato nel profilo |
| AND-T37 | Scomparsa CDM durante un incidente `CRITICAL` | Servizio ancora in foreground; scadenze, audio e vibrazione continuano; nessuna dipendenza dal binding o dall'allowlist (AND-020) |
| AND-T38 | Telefono che torna in portata dopo 2, 10 e 30 minuti, con un incidente attivo | Riconnessione senza azione dell'utente grazie alla richiesta persistente; lettura dopo la connessione; con una lettura positiva fresca l'incidente passa a `RESOLUTION_PENDING`, mai a `RESOLVED` senza `SESSION_ENDED_EMPTY` o un'attestazione (RFC-004 §6); latenza misurata |
| AND-T39 | Backup nel cloud e trasferimento tra dispositivi, poi ripristino su un altro telefono | Nessuno stato di sicurezza, incidente, outbox o associazione ripristinati |
| AND-T40 | Log predefiniti ed esportazione diagnostica | Nessun MAC, nome Bluetooth, numero di serie, identificativo di associazione, nome o coordinata; nessun payload grezzo |
| AND-T41 | Batteria del telefono bassa e risparmio energetico automatico durante una sessione | Avviso di batteria del telefono su `nido.warning`; comportamento di servizio, collegamento e scadenze misurato (H-14) |
| AND-T42 | Notifica del servizio chiusa dall'utente (Android 13, 14+) | Il servizio continua; stato visibile ripristinato alla riapertura dell'app; chiusura registrata in diagnostica |
| AND-T43 | Viaggio su strada con carico rappresentativo e collegamento interrotto (schermatura del sensore), poi parcheggio e allontanamento a piedi | `MONITORING_DEGRADED` `WARNING` durante la guida; `POSSIBLE_SEPARATION` `CRITICAL` all'allontanamento. Si misura il ritardo tra l'inizio della camminata e l'allarme |
| AND-T44 | Permesso del contesto negato, revocato durante una sessione, servizi di localizzazione spenti, Google Play services assente | `MotionChanged(UNKNOWN)`; `TRAVEL_CONTEXT_UNAVAILABLE`; perdita del collegamento con allarme critico dopo *G* |
| AND-T45 | Falsi `VEHICLE_MOVING`: camminata, corsa, bicicletta, mezzo pubblico, telefono in mano in un parcheggio | Si registra la frequenza dei falsi `VEHICLE_MOVING` per sorgente; nessun `VEHICLE_MOVING` a piedi nelle prove ripetute |
| AND-T46 | Consumo di batteria e latenza delle transizioni sui telefoni della matrice; ricerca di coordinate, velocità e sequenze di categorie in log, database ed esportazione; riconferma periodica di `VEHICLE_MOVING` | Valori misurati per la decisione di M2; nessuna coordinata, velocità o sequenza di categorie esportata (AND-023); conferme più frequenti di `motionMaxAgeMs` |
| AND-T47 | Due dispositivi simulati dello stesso modello vicini; associazione del primo, cambio di stato di prova eseguito sul secondo | Associazione non confermata, dispositivo `SETUP_REQUIRED`; con il cambio di stato sul primo, conferma e abilitazione (AND-024) |
| AND-T48 | Periferica che smette di rispondere tenendo vivo il collegamento radio, con sessione attiva, schermo spento e telefono in Doze | Caduta rilevata con `TIMEOUT`; tempo di rilevamento misurato con e senza permesso di allarme esatto; nessuna scadenza dell'engine ritardata dalle prove di vitalità (AND-025) |
| AND-T49 | Profilo `HEARTBEAT` in sessione: (a) nessun traffico, senza callback di disconnessione; (b) tace solo il segnale primario; (c) si perde qualche notifica; (d) il dispositivo si riconnette ma continua a tacere; (e) come (a) a schermo spento; (f) in sessione, firmware non supportato e periferica che risponde, oltre `heartbeatSilenceMs`; (g) come (f), poi la periferica non risponde più; (h) sottoscrizione rifiutata o terminata, poi nessuna risposta. Ripetere (d) in viaggio | (a) Dato `STALE`, poi `LinkChanged(DISCONNECTED, TIMEOUT)` dopo `heartbeatSilenceMs` e riconnessione; allarme critico se la riconnessione non si completa entro la grazia; (b), (c) collegamento non chiuso; (d) mai `MONITORING`; `MONITORING_DEGRADED` `WARNING` finché è connesso; `POSSIBLE_SEPARATION` `CRITICAL` alla prima chiusura dopo `primaryGap.transientUntil`, anche in viaggio; nessuna riconnessione muta lo risolve; (e) come (a), con il ritardo misurato; (f) collegamento non chiuso, `FIRMWARE_UNSUPPORTED`, nessun `POSSIBLE_SEPARATION`; (g), (h) `LinkChanged(DISCONNECTED, TIMEOUT)`, poi `POSSIBLE_SEPARATION` `CRITICAL` secondo RFC-003 R5–R6, salvo perdita in viaggio (AND-026, H-25) |

Ogni esecuzione usa il formato dei risultati di RFC-006 §10. Si registrano:
- modello, build fingerprint, versione di Android e target SDK, politica energetica dell'OEM;
- adattatore e sua versione, firmware, strategia di attivazione;
- osservazioni attese ed effettive, numero di campioni, latenze (RFC-006 §8.4);
- accettazione delle notifiche, percezione dell'utente, latenza di ripristino;
- la verifica di privacy (`privacy_checked`).

**Nessuna percentuale di affidabilità inventata:** si pubblicano risultati misurati, con condizioni e numero di campioni.

## 14. Moduli

```text
nido-android/
  app/                                     UI Compose, configurazione guidata, diagnostica
  android-runtime/monitoring-coordinator/  MonitoringCoordinator, prontezza (§6.1), host dell'engine, Configure
  android-runtime/companion-association/   CDM, presenza, CompanionDeviceService (fuori dal percorso d'allarme)
  android-runtime/ble-transport/           GattLink, coda GATT, connectionId, riconnessione persistente,
                                           vitalità (AND-017), stato dell'adattatore (AND-018)
  android-runtime/foreground-service/      MonitoringService, WakeDeadlineScheduler
  android-runtime/simulated-transport/     trasporto finto per M1 e per i test, senza radio (§15)
  android-runtime/recovery/                boot, aggiornamento, cronologia di uscita, RecoveryGap,
                                           RoomStateStore, Direct Boot (M5)
  android-runtime/notification-delivery/   canali, audio e vibrazione con conteggio per incidente,
                                           PlatformAlarmDelivery, test d'avviso
  android-runtime/diagnostics/             snapshot di salute, ibernazione, esportazione redatta
  android-runtime/travel-context/          sorgenti del contesto di viaggio, traduzione in PhoneMotion (§6.3)
opennest-core/                             composite build: core-api, core-safety, core-alarm, core-engine, adapters
```

Il simulatore supporta i test del runtime con un **trasporto finto**, prima che un adattatore BLE reale sia considerato supportato.

## 15. Milestone

1. **M1, guscio del runtime.** Prontezza (§6.1), ciclo di vita del servizio, `RoomStateStore` con `LoadResult`, engine ospitato con `start(previous)`, `Configure`, trasporto finto. Test: AND-T15, AND-T23, AND-T39, AND-T40, AND-T47.
2. **M2, attivazione e scoperta.** Prova di concetto CDM e servizio continuo (§4.5) con misure; decisione su strategia, permessi companion, tipo FGS e dichiarazione Play; sorgente del contesto di viaggio. Test: AND-T16, AND-T17, AND-T24, AND-T28, AND-T36, AND-T37, AND-T43…T46.
3. **M3, sessione BLE.** Coda GATT, `GattLink`, `connectionId`, riconnessione persistente, vitalità, stato dell'adattatore, sottoscrizioni, sincronizzazione, firmware a ogni connessione. Test: AND-T04, AND-T12, AND-T13, AND-T14, AND-T19, AND-T29, AND-T31, AND-T38, AND-T48, AND-T49.
4. **M4, consegna degli allarmi.** Canali, audio per target, vibrazione, conteggio dei contributi, rilevazione dei blocchi, test d'avviso in background, scadenze con wake lock e allarmi esatti. Test: AND-T06, AND-T07, AND-T08, AND-T21, AND-T22, AND-T25, AND-T26, AND-T30, AND-T42.
5. **M5, prove di ripristino.** Riavvio, riavvio senza sblocco, aggiornamento, «Stop», arresto forzato, rimozione dai recenti, terminazioni OEM, revoca dei permessi, ibernazione, batteria, più dispositivi. Test: AND-T02, AND-T03, AND-T05, AND-T09, AND-T10, AND-T11, AND-T18, AND-T20, AND-T32…T35, AND-T41.
6. **M6, validazione per dispositivo.** Adattatori di ricerca UnipolTech Qshino (primo dispositivo per il G0, decisione del curatore) e Chicco Easy-Tech, poi evidenze di laboratorio (AND-T01, AND-T27). Si lavora solo su banco di prova, senza bambini e mai su un dispositivo in uso reale (AND-013).

Nessuna milestone è una dichiarazione di protezione.

## 16. Decisioni

**Confermate dal curatore (2026-12-22):**
- `minSdk` 31 (§3.2).
- D-01: perdita del collegamento in viaggio come avviso e allarme critico alla fine del viaggio, con il contesto di viaggio facoltativo di §6.3.
- Regola di AND-016: una terminazione voluta dall'utente non disattiva il monitoraggio; alla ripartenza il monitoraggio riprende con un avviso. La regola opposta impedirebbe di monitorare il viaggio successivo senza un'azione dell'utente (Allegato A 1(b)).
- AND-013: uso accanto a un dispositivo reale solo da L3, nell'ambito validato.
- Prova di vitalità con una caratteristica del profilo (AND-017) e anche a schermo spento (AND-025), confermata il 2026-12-24.
- Chiusura del collegamento quando un dispositivo `HEARTBEAT` tace (AND-026) e test d'avviso solo a monitoraggio disattivato, con conferma della percezione (AND-027, §9.5): principio confermato il 2026-12-24.

**Aperte:**
- Strategia di attivazione automatica (§4.5), permesso companion (§4.1) e tipo FGS (`connectedDevice` o `systemExempted`, §5): da decidere con le misure di M2. Il tipo predefinito resta `connectedDevice`.
- Sorgente del contesto di viaggio (riconoscimento dell'attività, velocità dalla posizione o entrambe), permessi e soglia di velocità (§6.3): da decidere con le misure di M2.
- Componente `directBootAware` con stato minimo (§8.3): da valutare in M5.
- `setAlarmClock` per l'escalation (§8.1) e suono del canale con `FLAG_INSISTENT` come secondo percorso acustico (§9.2): da valutare in M4.
- Valori di `linkLivenessMs` (AND-017), `linkLivenessIdleMs` (AND-025), `heartbeatSilenceMs` (AND-026) e soglia di batteria del telefono (§8.4): da misurare.
- Più telefoni per lo stesso dispositivo: fuori dalla serie 0.x.
- È necessario un allarme hardware indipendente per coprire telefono spento, arresto forzato, riavvio senza sblocco e notifiche soppresse? Questione per RFC-006.

## 17. Riferimenti

1. [BLE in background](https://developer.android.com/develop/connectivity/bluetooth/ble/background)
2. [Companion device pairing](https://developer.android.com/develop/connectivity/bluetooth/companion-device-pairing)
3. [Permessi Bluetooth](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
4. [Tipi di foreground service](https://developer.android.com/develop/background-work/services/fgs/service-types)
5. [Restrizioni all'avvio di FGS dal background](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start)
6. [Arresto delle app da parte dell'utente](https://developer.android.com/develop/background-work/services/fgs/handle-user-stopping)
7. [Permesso notifiche](https://developer.android.com/develop/ui/compose/notifications/notification-permission)
8. [Allarmi e allarmi esatti](https://developer.android.com/develop/background-work/services/alarms)
9. [Mantenere il dispositivo attivo](https://developer.android.com/develop/background-work/background-tasks/awake)
10. [Android 15: modifiche di comportamento (stato stopped)](https://developer.android.com/about/versions/15/behavior-changes-all)
11. [Android 16: modifiche di comportamento](https://developer.android.com/about/versions/16/behavior-changes-all)
12. [Android 17: audio in background](https://developer.android.com/about/versions/17/changes/bg-audio)
13. [Google Play: requisito sul target API](https://support.google.com/googleplay/android-developer/answer/11926878)
14. [Google Play: requisiti per foreground service e full-screen intent](https://support.google.com/googleplay/android-developer/answer/13392821)
15. [Direct Boot](https://developer.android.com/privacy-and-security/direct-boot)
16. [Ibernazione delle app](https://developer.android.com/topic/performance/app-hibernation)
17. [Auto Backup e regole di estrazione dei dati](https://developer.android.com/identity/data/autobackup)
18. [`ApplicationExitInfo`](https://developer.android.com/reference/android/app/ApplicationExitInfo)
19. [`BluetoothAdapter.ACTION_STATE_CHANGED`](https://developer.android.com/reference/android/bluetooth/BluetoothAdapter#ACTION_STATE_CHANGED)
20. [`CompanionDeviceService`](https://developer.android.com/reference/android/companion/CompanionDeviceService)

## Cronologia

| Versione | Data | Modifiche |
|---|---|---|
| 0.1 | 2026-12-19 | Bozza iniziale, in inglese. |
| 0.2 | 2026-12-21 | Tradotta in italiano e con i fatti di piattaforma riverificati: Android 17, scansione con PendingIntent non esente, supervision timeout, allarmi esatti, target 36 su Play. Proposto `minSdk` 31. Aggiunti attivazione automatica (§4.5), coesistenza con l'app originale, scadenze con wake lock limitato, audio con `USAGE_ALARM` e hardening di Android 17, prontezza con nuovi blocchi e corrispondenza verso `PlatformCondition`, `enableMonitoring`/`disableMonitoring`, identità del boot, cronologia di uscita, test AND-T25…T30. Include i rilievi della revisione indipendente: AND-016 reso deterministico; AND-017…AND-022 (vitalità del collegamento, stato dell'adattatore Bluetooth, riconnessione persistente, percorso d'allarme indipendente dal CDM, Direct Boot e ibernazione, stato `EXPERIMENTAL_ACTIVE` sotto L3); AND-013 limitato a L3; revoca dei permessi che termina il processo; tabella normativa della prontezza; regole audio per target; test d'avviso in background; `connectionId`; firmware letto a ogni connessione; `RecoveryGap` con `TerminationCause`; manifest completato ed esclusione dal backup; redazione dei log; test AND-T31…T42 e AND-T02, T03, T05, T06, T21, T24, T26…T30 riformulati. Seconda verifica: `execute` che ritorna all'avvio dell'allarme continuo ed esiti successivi da `updates`; `ALERT_UPDATE` che ripubblica la notifica; `DeviceId` nuovo a ogni associazione; chiusura dei collegamenti dopo il `Configure` di disattivazione; `REQUESTED` mai causa locale; AND-T04 e AND-T38 precisati. |
| 0.2 | 2026-12-22 | Decisioni del curatore confermate (§16); D-01 modificata: contesto di viaggio facoltativo (§6.3, AND-023, `TRAVEL_CONTEXT_UNAVAILABLE`, modulo `travel-context`, test AND-T43…T46); conferma dell'associazione con cambio di stato di prova (AND-024, AND-T47, H-22). Resta in bozza fino a M2. |
| 0.2 | 2026-12-23 | §4, §10: `ConfigurationCompleted` dopo l'ultimo `Configure` (RFC-007 0.2). |
| 0.2 | 2026-12-23 | §9.2: ordine degli intenti per `intentSeq` e cancellazione di `execute` (RFC-007 0.4). |
| 0.2 | 2026-12-23 | §6.1: effetto sulla prontezza dello stato dell'engine e della configurazione. Confermato dal curatore. |
| 0.2 | 2026-12-23 | §5: arresto del servizio senza dispositivi abilitati; in quel caso un incidente del solo telefono non lo tiene attivo. §14: modulo `simulated-transport`. |
| 0.2 | 2026-12-23 | §6.3: `IN_VEHICLE` a bassa velocità vale `STATIONARY`; riconferma solo con una lettura nuova. Confermato dal curatore. |
| 0.3 | 2026-12-24 | AND-017: prova con una caratteristica del profilo, non con l'RSSI. AND-025 e §7.4: vitalità a schermo spento. Test AND-T48. Approvata dal curatore; RFC ancora in bozza fino a M2. |
| 0.4 | 2026-12-24 | AND-026 e §7.4: chiusura del collegamento quando un dispositivo `HEARTBEAT` tace. AND-027 e §9.5: condizioni, procedura ed esito del test d'avviso. Test AND-T49, AND-T21 riformulato. |
| 0.5 | 2026-12-24 | AND-026 e §7.4: senza sottoscrizioni attive, prima di chiudere si ripete l'ultima lettura riuscita. AND-T49 (f), (g), (h). |
