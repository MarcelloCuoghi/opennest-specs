# OpenNest RFC-006: Validation & Compliance

**Progetto:** Nido / OpenNest  
**Stato:** Draft 0.1, non approvata  
**Data:** 19 dicembre 2026  
**Dipendenze:** RFC-001 Safety Model, RFC-002 Device Capability Model, RFC-003 Observation Lifecycle, RFC-004 Alarm Policy & Escalation, RFC-005 Android Monitoring Runtime

> **Confine di sicurezza:** Nido è attualmente un progetto sperimentale. Una suite di test superata non equivale a certificazione, conformità legale o affidabilità clinica. Fino a validazione indipendente dell'insieme hardware-software non deve sostituire le soluzioni antiabbandono del produttore nell'uso reale.

## 1. Scopo

Definire un processo ripetibile e verificabile per:

1. Identificare i pericoli e le condizioni di guasto.
2. Collegare ogni rischio a mitigazioni e test.
3. Verificare la compatibilità *per modello, revisione hardware, firmware, versione Android e telefono*.
4. Distinguere un adattatore che decodifica dati da un sistema di allarme validato.
5. Stabilire gate di rilascio e procedure per regressioni, incidenti e ritiri del supporto.
6. Tracciare i requisiti normativi italiani e UE senza attribuire a Nido qualifiche non dimostrate.

**Non-obiettivi:** attribuire un marchio di conformità; stabilire che una soglia di 3, 10, 30 o 40 secondi sia sicura; garantire funzionamento quando il telefono è spento, l'app è forzatamente arrestata o le notifiche sono bloccate.

## 2. Ambito normativo e interpretazione

### 2.1 Italia: D.M. 2 ottobre 2019, n. 122

Il regolamento disciplina dispositivi antiabbandono per bambini di età inferiore a quattro anni. L'articolo 3 distingue dispositivi integrati nel seggiolino, nel veicolo o indipendenti; l'articolo 4 richiama le prescrizioni dell'Allegato A. **Per dispositivi indipendenti** si applicano i punti 1 e 2 dell'Allegato A; per i casi dell'art. 3, lettere a) e b), il punto 1. Fonte ufficiale: [Gazzetta Ufficiale, decreto e art. 4](https://www.gazzettaufficiale.it/atto/serie_generale/caricaDettaglioAtto/originario?atto.dataPubblicazioneGazzetta=2019-10-23&atto.codiceRedazionale=19G00130).

L'Allegato A, punto 1, prevede tra l'altro:

- Segnalazione dell'abbandono da parte del conducente.
- Attivazione automatica a ogni utilizzo senza azioni ulteriori del conducente.
- Conferma di avvenuta attivazione.
- Allarme tempestivo con segnali **visivi e acustici oppure visivi e aptici**, percepibili all'interno o all'esterno del veicolo.
- Segnalazione della batteria scarica quando alimentato a batteria.
- Possibilità di comunicazione automatica via rete mobile; la formulazione del punto 1(g) è facoltativa per i messaggi/chiamate, non una prescrizione universale di SMS.

L'Allegato A, punto 2, richiede sistemi elettronici/logiche o sensori e che l'interazione non alteri le caratteristiche di omologazione del veicolo o del sistema di ritenuta. Fonte: [testo ufficiale dell'Allegato A](https://www.gazzettaufficiale.it/atto/serie_generale/caricaArticolo?art.versione=1&art.idGruppo=0&art.flagTipoArticolo=1&art.codiceRedazionale=19G00130&art.idArticolo=1&art.idSottoArticolo=1&art.idSottoArticolo1=10&art.dataPubblicazioneGazzetta=2019-10-23&art.progressivo=0).

**Terminologia corretta:** il Ministero delle infrastrutture e dei trasporti precisa che non è prevista una procedura di *omologazione* per questi dispositivi; il fabbricante rilascia una **dichiarazione di conformità** e se ne assume la responsabilità. Non chiamare Nido «omologata» o «certificata» senza fondamento. Fonte: [FAQ MIT](https://mit.gov.it/comunicazione/news/faq-sui-seggiolini-antiabbandono).

### 2.2 Combinazione hardware + app

La dichiarazione del produttore per l'hardware e la sua app originale **non trasferisce automaticamente** la conformità a un'app alternativa. Per ogni integrazione documentare:

- Quali componenti realizzano effettivamente l'allarme previsto.
- Se il sistema originario dipende dall'app, da server o da un ricevitore indipendente.
- Se sostituire l'app modifica attivazione, conferma, percepibilità, comportamento in guasto e manutenzione.
- Chi assume le responsabilità e quali verifiche tecniche/legali servono prima della distribuzione come soluzione antiabbandono.

Il modello di conformità e la responsabilità di chi distribuisce una combinazione alternativa devono essere valutati da professionisti competenti; il progetto non può autoattribuirsi la dichiarazione di un altro fabbricante.

### 2.3 Unione europea

Il **Regolamento (UE) 2023/988** sulla sicurezza generale dei prodotti si applica dal **13 dicembre 2024**, secondo il proprio ambito di applicazione e in relazione alle altre normative settoriali. La distribuzione gratuita/open source non basta, da sola, a escludere obblighi. Valutare l'applicabilità concreta a Nido, ai servizi digitali e alla combinazione con hardware con consulenza specialistica. Fonte: [EUR-Lex, regolamento 2023/988](https://eur-lex.europa.eu/legal-content/IT/ALL/?uri=CELEX:32023R0988).

**Registro normativo:** mantenere per ogni requisito fonte, versione, ambito, owner, prova e risultato della revisione. Ricontrollare il testo vigente prima di un rilascio pubblico.

## 3. Matrice di tracciabilità normativa

| ID | Fonte | Obbligo / aspetto | Evidenza richiesta | Gate |
|---|---|---|---|---|
| REG-01 | Allegato A 1(a) | Rilevare e segnalare abbandono | Test end-to-end su scenari reali | Release safety |
| REG-02 | Allegato A 1(b) | Attivazione automatica | Test avvio viaggio/uso ripetuto | Release safety |
| REG-03 | Allegato A 1(c) | Conferma attivazione | Verifica segnale percepibile | Release safety |
| REG-04 | Allegato A 1(d) | Segnale tempestivo visivo+acustico o visivo+aptico | Misure di latenza e percepibilità | Release safety |
| REG-05 | Allegato A 1(f) | Batteria scarica, se applicabile | Test scarica/batteria guasta | Release safety |
| REG-06 | Allegato A 1(g) | Comunicazione automatica eventuale | Se implementata, test provider/consenso | Feature gate |
| REG-07 | Allegato A 2 | Nessuna alterazione del sistema di ritenuta/veicolo | Documentazione del produttore e valutazione tecnica | Release safety |
| REG-08 | Dichiarazione di conformità | Responsabilità e ambito del fabbricante | Analisi legale dell'insieme hardware-software | Release safety |
| REG-09 | GPSR UE, se applicabile | Sicurezza generale del prodotto | Valutazione ambito e dossier | Release safety |

Questa è una **checklist iniziale**, non una valutazione giuridica conclusiva né la trascrizione integrale delle norme.

## 4. Metodo di analisi dei rischi

Usare un processo strutturato ispirato a **ISO 14971** per la tracciabilità del rischio (senza presumere che Nido sia un dispositivo medico) e a **IEC 60812** per FMEA/FMECA. Questi sono riferimenti metodologici da valutare, non attestazioni di conformità.

Per ogni hazard registrare:

- `HazardId`, scenario operativo e condizioni di innesco.
- Conseguenza, gravità, possibilità di rilevamento e incertezza.
- Catena causale: hardware → BLE → Android → Core → notifica → percezione umana.
- Mitigazioni preventive, diagnostiche e di recupero.
- Test collegati, esito, rischio residuo e decisione firmata dal responsabile della sicurezza.

**Non usare soltanto un punteggio RPN per accettare un rischio grave:** una combinazione a bassa frequenza e alta severità richiede comunque valutazione esplicita. Le probabilità non devono essere inventate.

## 5. Hazard register iniziale

| ID | Guasto / scenario | Conseguenza | Mitigazione progettuale | Test |
|---|---|---|---|---|
| H-01 | Bambino presente ma sensore comunica `EMPTY` | Mancato allarme | Qualità evidenza, test carichi/posizionamento, fault detection | VAL-01 |
| H-02 | Clip chiusa interpretata come presenza certa | Stato fuorviante | Distinzione `RESTRAINT_CLOSURE`/`SEAT_OCCUPANCY` | VAL-02 |
| H-03 | BLE perso durante presenza | Mancata sorveglianza | Stato degradato, ultima presenza storica, warning | VAL-03 |
| H-04 | Android termina app o FGS | Nessun allarme | Recovery best-effort, diagnostica, limiti espliciti | VAL-04 |
| H-05 | Notifiche/DND/volume impediscono percezione | Allarme non percepito | Readiness e test avviso, tracciamento `BLOCKED` | VAL-05 |
| H-06 | Batteria dispositivo esaurita | Dati assenti o falsi | Warning, health monitor, impossibilità dichiarata | VAL-06 |
| H-07 | Eventi duplicati/fuori ordine | Risoluzione impropria | Sequenze, deduplica, timestamp monotono | VAL-07 |
| H-08 | Reboot ripristina vecchio `SAFE` | Falsa rassicurazione | Dati storici, nuova lettura obbligatoria | VAL-08 |
| H-09 | Riconnessione chiude allarme critico | Rischio nascosto | `ACKNOWLEDGED` ≠ `RESOLVED` | VAL-09 |
| H-10 | Escalation remota fallita o duplicata | Nessun aiuto o confusione | Outbox idempotente, ricevute, retry prudente | VAL-10 |
| H-11 | Due seggiolini, evento attribuito al dispositivo sbagliato | Mancato allarme mirato | Isolamento per `DeviceId` e sessione | VAL-11 |
| H-12 | Firmware aggiornato cambia protocollo | Interpretazione errata | Version pinning e fail-closed adapter | VAL-12 |
| H-13 | App originale e Nido competono per BLE | Monitoraggio intermittente | Test multi-client e avviso incompatibilità | VAL-13 |
| H-14 | Telefono lasciato in auto o scarico | Conducente non riceve allarme | Documentare limite, considerare ricevitore indipendente | VAL-14 |
| H-15 | Allarmi frequenti inducono disattivazione | Riduzione uso del sistema | Deduplica senza soppressione rischi, usability test | VAL-15 |
| H-16 | Messaggio remoto con posizione errata | Intervento nel luogo sbagliato | Qualità/freschezza posizione, indicazione incertezza | VAL-16 |
| H-17 | Modifica involontaria seggiolino con accessorio | Compromissione ritenuta | Solo installazioni approvate e documentate | VAL-17 |
| H-18 | Sensore event-driven senza heartbeat | Presenza erroneamente considerata fresca | Semantica per adapter e test timeout | VAL-18 |

Ogni hazard resta **OPEN** finché mitigazione e test non sono verificati; l'assenza di bug osservati non chiude un rischio.

## 6. Livelli di maturità degli adattatori

| Livello | Etichetta pubblica | Requisiti minimi | Uso consentito |
|---|---|---|---|
| L0 | `RESEARCH` | Produttore/modello censito, protocollo non verificato | Documentazione |
| L1 | `PROTOCOL_EXPERIMENTAL` | Identificazione BLE, mapping preliminare, test manuali | Laboratorio senza bambino |
| L2 | `FUNCTIONAL_LAB` | Test automatici, casi negativi, firmware identificato | Laboratorio controllato |
| L3 | `SYSTEM_VALIDATED` | Test end-to-end, matrice Android/OEM, hazard mitigati, review indipendente | Solo nell'ambito validato |
| L4 | `RELEASE_APPROVED` | Gate tecnici + valutazione legale/normativa + documentazione approvate | Distribuzione nei limiti dichiarati |

**L3 non significa conformità legale.** L4 non può essere assegnato automaticamente da CI. L'uso reale come sistema antiabbandono richiede la decisione documentata di responsabili competenti.

## 7. Gate di rilascio

### G0: Protocol evidence

- [ ] Modello/revisione/firmware identificati.
- [ ] Autenticazione e pairing documentati.
- [ ] Capacità realmente leggibili, non solo dichiarate dal produttore.
- [ ] Dati e sequenze acquisiti in modo riproducibile.

### G1: Core correctness

- [ ] Tutti gli invarianti RFC-001 verificati.
- [ ] Test RFC-002/003/004 superati, inclusi eventi casuali e duplicati.
- [ ] Nessun passaggio silenzioso da `UNKNOWN` a `SAFE`.
- [ ] Persistenza e recupero degli incidenti testati.

### G2: Android runtime

- [ ] Matrice RFC-005 eseguita sui telefoni e OS dichiarati.
- [ ] Prove con schermo spento, DND, battery saver, force-stop, reboot.
- [ ] Nessuna falsa dichiarazione di consegna degli allarmi.
- [ ] Limitazioni non mitigabili riportate nell'app.

### G3: Safety verification

- [ ] Hazard register aggiornato e revisionato.
- [ ] Scenari critici e casi negativi superati.
- [ ] Tempi di rilevamento e consegna **misurati**, con distribuzioni e peggiori casi osservati.
- [ ] Soglie di accettazione definite **prima** della campagna di test da revisori competenti.
- [ ] Test di percepibilità e attivazione automatica verificati.

### G4: Compliance and release

- [ ] Verifica legale dell'insieme Nido + dispositivo + eventuali servizi.
- [ ] Requisiti del D.M. 122/2019 mappati con evidenze e responsabilità.
- [ ] Dichiarazioni e avvertenze non fuorvianti.
- [ ] Piano incident response, supporto e regressione firmware.
- [ ] Approvazione umana documentata; nessun rilascio safety automatico.

Se un gate fallisce, **non promuovere** il supporto. Il progetto può restare open source e sperimentale senza dichiararsi un sostituto sicuro.

## 8. Piano di test e misure

### 8.1 Test funzionali

- Inserimento/rimozione del carico su pad, chiusura/apertura clip, assenza di sensore.
- Sensore non associato, connessione persa, ripristino senza nuova osservazione.
- Eventi vecchi, duplicati, corrotti, firmware sconosciuto, più seggiolini.
- Alarm acknowledgement, richiesta verifica, escalation condizionata, crash durante outbox.

### 8.2 Test hardware e ambientali

- Sensibilità al posizionamento e carichi rappresentativi **senza usare bambini nei test preliminari**.
- Batterie nuove, scariche e sostituite; riavvio sensore e radio intermittente.
- Temperature e condizioni ambientali nei limiti dichiarati dal fabbricante.
- Coesistenza Bluetooth auto, cuffie, altri dispositivi BLE e più smartphone.
- Nessuna modifica fisica al seggiolino senza approvazione e verifica di sicurezza.

### 8.3 Test Android

Usare la matrice RFC-005: Pixel, Samsung, Xiaomi/Redmi, OPPO/OnePlus e Motorola, con versioni Android disponibili. Registrare modello, build fingerprint, versione OS, target SDK, modalità batteria, firmware e versione adattatore. La copertura va definita prima del rilascio, non generalizzata a tutti gli smartphone.

### 8.4 Metriche

| Metrica | Definizione | Nota |
|---|---|---|
| `DetectionLatency` | Evento fisico → assessment di rischio | Misurare p50, p95, p99, massimo osservato |
| `AlarmIntentLatency` | Assessment → intenzione persistita | Distinta da consegna |
| `PlatformAcceptanceLatency` | Intent → accettazione API Android | Non equivale a percezione |
| `PerceptionRate` | Avvisi effettivamente notati nei test controllati | Con campione e condizioni |
| `MissedHazardRate` | Scenari di rischio senza allarme richiesto | Non inventare probabilità |
| `FalseAlarmRate` | Avvisi senza condizione di rischio definita | Definizione per profilo |
| `RecoveryLatency` | Ripristino del runtime → prima osservazione valida | Include gap non osservabili |
| `BatteryImpact` | Consumo rispetto a baseline su telefono/sensore | Misure ripetibili |

Non fissare arbitrariamente percentuali di affidabilità o tempi massimi per uso reale. Per i simulatori si possono fissare soglie tecniche di CI, chiaramente separate dai criteri di sicurezza.

## 9. Matrice di test minima

| ID | Scenario | Esito richiesto |
|---|---|---|
| VAL-01 | Pad comunica assenza erronea | Hazard identificato, non trattato come prova assoluta |
| VAL-02 | Clip chiusa | Non trasformata in presenza fisica certa |
| VAL-03 | Perdita BLE con ultima presenza positiva | Attenzione, mai `SAFE` |
| VAL-04 | App force-stop | Nessuna garanzia falsa; gap registrato al recupero |
| VAL-05 | Notifiche bloccate | `BLOCKED`, readiness degradata |
| VAL-06 | Batteria scarica | Warning se dato disponibile; fault esplicito |
| VAL-07 | Eventi duplicati/fuori ordine | Nessuna risoluzione impropria |
| VAL-08 | Reboot | Stato persistito non corrente |
| VAL-09 | Riconnessione | Nessuna chiusura automatica del rischio |
| VAL-10 | Provider remoto fallisce | Receipt corretto, niente duplicati ciechi |
| VAL-11 | Due seggiolini | Identità e allarmi isolati |
| VAL-12 | Firmware non riconosciuto | Adattatore degradato/unsupported |
| VAL-13 | App proprietaria concorrente | Limiti documentati e comportamento misurato |
| VAL-14 | Telefono scarico o dimenticato | Limite non mitigabile documentato |
| VAL-15 | Connessioni intermittenti ripetute | Deduplica senza perdita di rischio |
| VAL-16 | Geolocalizzazione assente/vecchia | Nessuna posizione spacciata per certa |
| VAL-17 | Installazione accessorio | Compatibilità fisica documentata |
| VAL-18 | Sensore solo event-driven | TTL coerente con protocollo validato |

## 10. Test automation e evidenze

- **JUnit 5 / Kotest** per reducer, invarianti e property-based tests; clock virtuale.
- **Android instrumented tests** per permessi, notification channels, Room e lifecycle.
- **ADB** per scenari riproducibili (app standby, process kill, permessi); prove manuali separate per force-stop e restrizioni OEM.
- **Wireshark / HCI snoop logs / nRF Connect** per verificare protocolli di dispositivi posseduti/autorizzati.
- **CI**: esegue test statici, unitari, strumentali e controlli di regressione, ma non approva la conformità.

Ogni test produce un record versionato:

```yaml
test_id: VAL-03
adapter: qshino
model: TO_BE_VERIFIED
hardware_revision: TO_BE_VERIFIED
firmware: TO_BE_VERIFIED
android_device: TO_BE_VERIFIED
android_version: TO_BE_VERIFIED
app_commit: TO_BE_VERIFIED
scenario: disconnect_after_positive_occupancy
expected: ATTENTION_REQUIRED
actual: NOT_RUN
result: NOT_RUN
evidence: []
reviewer: UNASSIGNED
```

Non simulare risultati di prove reali: `NOT_RUN` resta tale finché il test non viene eseguito e documentato.

## 11. Regole di comunicazione pubblica

**Consentito durante sviluppo:**

- «OpenNest è un framework sperimentale open source per studiare l'interoperabilità dei dispositivi antiabbandono».
- «Adattatore Chicco Easy-Tech: protocollo in ricerca».
- «Compatibilità BLE verificata in laboratorio sul firmware X, senza validazione del sistema di sicurezza».

**Da evitare senza prove:**

- «Nido è omologata».
- «Funziona sempre in background».
- «Sostituisce in sicurezza tutte le app proprietarie».
- «Allarme garantito anche con telefono spento o notifiche disabilitate».

L'interfaccia non deve mostrare un generico «Tutto sotto controllo» quando manca una capacità essenziale o non sono disponibili evidenze aggiornate.

## 12. Incident response e manutenzione

1. Aprire un ticket riservato per possibili falsi negativi e problemi di sicurezza.
2. Classificare impatto, dispositivi/firmware interessati e possibilità di riproduzione.
3. Se il rischio non è mitigabile, ritirare lo stato di supporto e mostrare un avviso agli utenti interessati quando possibile.
4. Pubblicare un advisory con workaround sicuri, versioni coinvolte e stato della correzione.
5. Aggiungere test di regressione prima di ripromuovere l'adattatore.
6. Versionare policy, adapter e matrice di validazione; ogni aggiornamento firmware significativo può invalidare la validazione precedente.

L'assenza di telemetria cloud (privacy-first) impone canali chiari per segnalazioni volontarie e diagnosi esportabili con dati minimizzati.

## 13. Ruoli e approvazioni

| Ruolo | Responsabilità |
|---|---|
| Maintainer OpenNest | Qualità codice, test, versioni e review |
| Adapter maintainer | Protocollo, firmware e test del dispositivo |
| Safety reviewer indipendente | Hazard analysis e verifica delle mitigazioni |
| Android test lead | Matrice OEM, delivery e recovery |
| Consulente conformità | Applicabilità normativa e responsabilità della distribuzione |
| Release approver | Decisione documentata su scope e limitazioni |

Una persona può coprire più ruoli durante la prototipazione, ma la review indipendente è un gate prima di qualunque dichiarazione di idoneità all'uso reale.

## 14. Definition of Done per il prototipo 0.1

- [ ] Simulator di pad e clip, senza hardware reale.
- [ ] Core deterministico e test degli invarianti RFC-001/003.
- [ ] AlarmPolicyEngine con outbox e ricevute simulate.
- [ ] UI Android con stato di monitoraggio e avvisi chiaramente sperimentali.
- [ ] Test negativi e crash/reboot simulati.
- [ ] Catalogo dispositivi con livello `RESEARCH` di default.
- [ ] Nessuna promessa di conformità o di sostituzione delle app originali.

**Questo gate autorizza un prototipo tecnico, non un rilascio safety.**

## 15. Decisioni proposte

1. **Adottare un modello a cinque livelli L0-L4** per la maturità degli adattatori.
2. **Bloccare il rilascio come dispositivo antiabbandono** fino a evidenze end-to-end e verifica normativa dell'insieme.
3. **Usare hazard register e traceability matrix** come artefatti versionati nel repository.
4. **Separare metriche misurate e soglie da validare**; niente numeri di affidabilità inventati.
5. **Prevedere il ritiro del supporto** quando firmware, Android o risultati di test invalidano la validazione.

## 16. Struttura repository suggerita

```text
docs/
  rfcs/
    RFC-001-safety-model.md
    RFC-002-device-capability-model.md
    RFC-003-observation-lifecycle.md
    RFC-004-alarm-policy.md
    RFC-005-android-runtime.md
    RFC-006-validation-compliance.md
  safety/
    hazard-register.yaml
    requirements-traceability.csv
    release-gates.md
    incident-response.md
  validation/
    test-matrix.yaml
    results/
  devices/
    chicco-easy-tech.md
    qshino.md
```

## 17. Fonti normative e tecniche

- [Gazzetta Ufficiale, D.M. 122/2019](https://www.gazzettaufficiale.it/atto/serie_generale/caricaDettaglioAtto/originario?atto.dataPubblicazioneGazzetta=2019-10-23&atto.codiceRedazionale=19G00130)
- [Gazzetta Ufficiale, Allegato A](https://www.gazzettaufficiale.it/atto/serie_generale/caricaArticolo?art.versione=1&art.idGruppo=0&art.flagTipoArticolo=1&art.codiceRedazionale=19G00130&art.idArticolo=1&art.idSottoArticolo=1&art.idSottoArticolo1=10&art.dataPubblicazioneGazzetta=2019-10-23&art.progressivo=0)
- [MIT, FAQ sui dispositivi antiabbandono](https://mit.gov.it/comunicazione/news/faq-sui-seggiolini-antiabbandono)
- [EUR-Lex, Regolamento (UE) 2023/988](https://eur-lex.europa.eu/legal-content/IT/ALL/?uri=CELEX:32023R0988)
- [Android BLE background](https://developer.android.com/develop/connectivity/bluetooth/ble/background)
- [Android foreground service types](https://developer.android.com/develop/background-work/services/fgs/service-types)
- [Android Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
