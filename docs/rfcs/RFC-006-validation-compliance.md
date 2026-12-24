# OpenNest RFC-006: Validation & Compliance

**Stato:** Draft 0.2
**Progetto:** Nido / OpenNest
**Data:** 2026-12-21
**Dipende da:** RFC-001, RFC-002, RFC-003, RFC-004, RFC-005, RFC-007
**Ambito:** quadro normativo, analisi dei rischi, livelli di maturità, gate di rilascio, piano di prova, evidenze, comunicazione pubblica.

> **Confine di sicurezza.** Nido è un progetto sperimentale. Una suite di test superata non equivale a conformità legale né a idoneità all'uso reale. Nido non è un dispositivo antiabbandono rispondente al D.M. 122/2019 e non deve sostituire, né disturbare, il sistema del produttore. Non si usa come protezione antiabbandono, né da sola né in aggiunta al dispositivo del produttore, e mai con un bambino a bordo (§6).

## 1. Scopo

Definire un processo ripetibile e verificabile per:

1. Identificare pericoli e condizioni di guasto.
2. Collegare ogni rischio a mitigazioni e test.
3. Verificare la compatibilità *per modello, revisione hardware, firmware, versione Android e telefono*.
4. Distinguere un adattatore che decodifica dati da un sistema di allarme validato.
5. Stabilire gate di rilascio e procedure per regressioni, incidenti e ritiro del supporto.
6. Tracciare i requisiti normativi senza attribuire a Nido qualifiche non dimostrate.

**Non-obiettivi:** attribuire un marchio o una dichiarazione di conformità; stabilire che una soglia di 3, 10, 30 o 60 secondi sia adeguata; garantire il funzionamento con telefono spento, app arrestata o notifiche bloccate.

## 2. Quadro normativo

Testi verificati il 2026-12-21 sulle fonti ufficiali. Non è un parere legale.

### 2.1 Italia: obbligo d'uso e D.M. 2 ottobre 2019, n. 122

- **Obbligo.** L'art. 172, comma 1-bis, del Codice della strada (introdotto dalla L. 117/2018) obbliga il conducente che trasporta un bambino di età inferiore a quattro anni, assicurato con il sistema di ritenuta, a usare un dispositivo di allarme antiabbandono rispondente al decreto ministeriale. Obbligo dal 7 novembre 2019 secondo il MIT, sanzioni dal 6 marzo 2020 (comma 10: da 83 a 332 euro; sospensione della patente in caso di recidiva).
- **Definizione (art. 1).** Il decreto si applica ai veicoli M1, N1, N2, N3. Il dispositivo è un dispositivo di allarme, «costituito da uno o piu' elementi interconnessi», che «si attiva nel caso di allontanamento del conducente dal veicolo».
- **Tipologie (art. 3).** a) integrato all'origine nel sistema di ritenuta; b) dotazione di base o accessorio del veicolo, compresi nel fascicolo di omologazione del veicolo; c) indipendente sia dal sistema di ritenuta sia dal veicolo.
- **Prescrizioni (art. 4).** Le tipologie a) e b) rispettano l'Allegato A punto 1; la tipologia c) i punti 1 e 2.
- **Obblighi del fabbricante (art. 5).** Documentazione tecnica, che per i dispositivi indipendenti comprende una valutazione delle interazioni con veicolo o sistema di ritenuta; dichiarazione di conformità secondo il modello dell'Allegato B, resa disponibile su richiesta, con cui il fabbricante si assume la responsabilità; istruzioni di installazione, uso e manutenzione alla vendita. Il decreto non prevede marcatura propria e rinvia alla normativa UE di armonizzazione applicabile (art. 2). Testo vigente dal 7-11-2019, mai modificato.
- **Terminologia.** Il MIT precisa che per questi dispositivi non è prevista l'omologazione: sono a norma quelli venduti con la dichiarazione di conformità del fabbricante. Non chiamare Nido «omologata» o «certificata».

**Allegato A, punto 1** (caratteristiche funzionali essenziali):

| Lettera | Prescrizione (sintesi fedele) |
|---|---|
| a) | Segnalare l'abbandono del bambino da parte del conducente mediante uno dei segnali della lettera d) |
| b) | Attivarsi automaticamente a ogni utilizzo, senza ulteriori azioni del conducente |
| c) | Dare un segnale di conferma al conducente all'avvenuta attivazione |
| d) | Allarme in grado di attirare tempestivamente l'attenzione del conducente con segnali visivi e acustici o visivi e aptici, percepibili all'interno o all'esterno del veicolo |
| e) | Essere in grado di attivare il sistema di comunicazione della lettera g) |
| f) | Se alimentato a batteria, segnalare al conducente livelli bassi di carica |
| g) | Facoltativo: sistema di comunicazione automatico per inviare messaggi o chiamate tramite reti mobili |

La lettera e) usa «deve», la g) «possono»: il testo non chiarisce se la e) valga solo quando il sistema g) è presente. È un'ambiguità aperta (REG-10).

**Allegato A, punto 2** (caratteristiche tecnico-costruttive essenziali): sistemi elettronici con logiche di utilizzo o sensori; nell'interazione con veicolo o sistema di ritenuta, nessuna alterazione delle caratteristiche di omologazione.

Fonti: [D.M. 122/2019 su Normattiva](https://www.normattiva.it/uri-res/N2Ls?urn:nir:ministero.infrastrutture.trasporti:decreto:2019-10-02;122), [Gazzetta Ufficiale, decreto](https://www.gazzettaufficiale.it/atto/serie_generale/caricaDettaglioAtto/originario?atto.dataPubblicazioneGazzetta=2019-10-23&atto.codiceRedazionale=19G00130), [Gazzetta Ufficiale, Allegato A](https://www.gazzettaufficiale.it/atto/serie_generale/caricaArticolo?art.versione=1&art.idGruppo=0&art.flagTipoArticolo=1&art.codiceRedazionale=19G00130&art.idArticolo=1&art.idSottoArticolo=1&art.idSottoArticolo1=10&art.dataPubblicazioneGazzetta=2019-10-23&art.progressivo=0), [art. 172 CdS](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:1992-04-30;285~art172), [FAQ MIT](https://mit.gov.it/comunicazione/news/faq-sui-seggiolini-antiabbandono).

### 2.2 Combinazione hardware + app

- La dichiarazione del produttore riguarda il suo sistema (hardware, app ed eventuali servizi) e **non si trasferisce** a un'app alternativa.
- Nido, da sola o con un sensore di terzi, **non soddisfa l'obbligo d'uso** dell'art. 172 c. 1-bis. Chi la prova deve continuare a usare un dispositivo conforme.
- Molte periferiche BLE accettano una sola connessione: Nido connessa al dispositivo può impedire al sistema conforme di dare l'allarme (H-13). Per questo Nido non si usa mai su un dispositivo che svolge la funzione antiabbandono reale. L'unica eccezione vale da L3, nell'ambito validato e con la coesistenza provata al G0 (AND-013, RFC-005 §4.4); sotto L3 non ci sono eccezioni.
- Per ogni integrazione documentare quali componenti realizzano l'allarme, da che cosa dipende il sistema originale (app, server, ricevitore indipendente) e che cosa cambierebbe sostituendo l'app. La valutazione di responsabilità spetta a professionisti competenti.

### 2.3 Unione europea

- **Regolamento (UE) 2023/988 (GPSR)**, applicabile dal 13 dicembre 2024. Il testo non qualifica un'app stand-alone come «prodotto». Per la combinazione con un prodotto è pertinente l'art. 6 par. 1 lett. c): nella valutazione di sicurezza conta l'effetto di elementi non integrati che determinano o completano il funzionamento del prodotto. La messa a disposizione presuppone un'attività commerciale.
- **Regolamento (UE) 2024/2847 (Cyber Resilience Act).** Applicazione generale dall'11 dicembre 2027; obblighi di segnalazione dei fabbricanti (art. 14) dall'11 settembre 2026. Il software libero e open source fornito senza attività commerciale, cioè non monetizzato, è fuori ambito (art. 2 par. 1, art. 3 punto 22, considerando 15, 17, 18).
- **Direttiva (UE) 2024/2853 sulla responsabilità per danno da prodotti difettosi**, recepita con il **D.Lgs. 6 novembre 2026, n. 211** (nuovo art. 115 del Codice del consumo). Il software è un prodotto, salvo il software libero e open source «sviluppato o fornito nel corso di un'attività non commerciale». Si applica ai prodotti immessi o messi in servizio dal 9 dicembre 2026.
- **Direttive RED 2014/53/UE ed EMC 2014/30/UE:** riguardano l'hardware radio dei sensori e del telefono, non l'app in quanto tale.
- **GDPR:** l'uso personale e domestico è esente (art. 2 par. 2 lett. c), ma il regolamento si applica a chi fornisce i mezzi del trattamento (considerando 18). Diventa rilevante per il progetto se introduce server, telemetria o intermediari per messaggi.

**Vincolo di progetto:** la distribuzione resta gratuita e senza monetizzazione. Prezzi, servizi a pagamento, donazioni oltre i costi o dati personali come contropartita possono far rientrare il progetto in CRA e nella disciplina della responsabilità da prodotto. Ogni cambiamento del modello di distribuzione richiede prima una verifica legale.

**Registro normativo:** per ogni requisito conservare fonte, versione, ambito, owner, prova e data della revisione. Ricontrollare il testo vigente prima di ogni rilascio pubblico.

Fonti UE: [EUR-Lex 2023/988](https://eur-lex.europa.eu/legal-content/IT/ALL/?uri=CELEX:32023R0988), [EUR-Lex 2024/2847](https://eur-lex.europa.eu/legal-content/IT/ALL/?uri=CELEX:32024R2847), [EUR-Lex 2024/2853](https://eur-lex.europa.eu/legal-content/IT/ALL/?uri=CELEX:32024L2853), [D.Lgs. 211/2026](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2026-11-06;211).

## 3. Matrice di tracciabilità normativa

| ID | Fonte | Obbligo / aspetto | Evidenza richiesta | Riferimenti di progetto | Gate |
|---|---|---|---|---|---|
| REG-01 | All. A 1(a), art. 1 lett. b) | Segnalare l'abbandono all'allontanamento del conducente | Test end-to-end su scenari reali | RFC-004 (`POSSIBLE_SEPARATION`), ALM-T02, ALM-T37, ALM-T61, VAL-03, VAL-21, VAL-25, VAL-35, VAL-42 | G3 |
| REG-02 | All. A 1(b) | Attivazione automatica a ogni utilizzo | Test di avvio viaggio ripetuto senza azioni dell'utente | RFC-003 §7.2, OBS-T21, RFC-005 §4.5, AND-T24, AND-T28, AND-T36 | G3 |
| REG-03 | All. A 1(c) | Conferma dell'avvenuta attivazione | Verifica di un segnale percepibile, anche con il servizio avviato dal background | RFC-004 (`SESSION_CONFIRMATION`), ALM-T25; prova Android in background: AND-T28, AND-T21 (RFC-005 §13) | G3 |
| REG-04 | All. A 1(d) | Segnale tempestivo visivo + acustico o visivo + aptico | Misure di latenza e percepibilità | ALM-014, ALM-T02, ENG-T19, RFC-005 §9, AND-T08, AND-T21, AND-T26, VAL-20, VAL-21, VAL-31…VAL-33, VAL-41 | G3 |
| REG-05 | All. A 1(f) | Segnalazione della batteria scarica del sensore e, come elemento del sistema, del telefono | Test con batteria scarica o guasta | Sensore: RFC-004 `DEVICE_BATTERY_LOW`, ALM-T20, ALM-T46, VAL-06. Telefono: AND-T20, AND-T41, VAL-14; avviso di batteria del telefono bassa in sessione su `nido.warning` (RFC-005 §8, H-14) | G3 |
| REG-06 | All. A 1(g) | Comunicazione automatica (facoltativa) | Se implementata: test di provider e consenso | RFC-004 §9 (fuori dalla 0.x) | Feature gate |
| REG-07 | All. A 2 | Nessuna alterazione di veicolo o sistema di ritenuta | Documentazione del produttore e valutazione tecnica | H-17, VAL-17 | G4 |
| REG-08 | Art. 5 c. 4, All. B | Dichiarazione di conformità e responsabilità del fabbricante | Analisi legale dell'insieme hardware + software | §2.2 | G4 |
| REG-09 | Reg. (UE) 2023/988 | Sicurezza generale del prodotto, se applicabile | Valutazione dell'ambito (art. 6 par. 1 lett. c) | §2.3 | G4 |
| REG-10 | All. A 1(e) | Capacità di attivare il sistema di comunicazione della lettera g) | Interpretazione della lettera e) rispetto alla g) | §2.1, RFC-004 §9 | G4 |
| REG-11 | Art. 5 cc. 1–3 | Documentazione tecnica; per i dispositivi indipendenti valutazione delle interazioni | Dossier tecnico | RFC-002 §11, schede dispositivo | G4 |
| REG-12 | Art. 5 c. 5 | Istruzioni di installazione, uso e manutenzione | Guida utente con limiti | RFC-005 §12, `nido-android/docs` | G4 |
| REG-13 | Reg. (UE) 2024/2847; D.Lgs. 211/2026 | Qualificazione come software libero non commerciale | Verifica legale a ogni cambio del modello di distribuzione | §2.3 | G4 |

Checklist iniziale, non valutazione giuridica conclusiva.

## 4. Metodo di analisi dei rischi

Usare un processo strutturato ispirato a **ISO 14971** per la tracciabilità del rischio, senza presumere che Nido sia un dispositivo medico, e a **IEC 60812** per FMEA/FMECA. Sono riferimenti metodologici, non attestazioni di conformità.

Per ogni hazard il registro (§5) contiene:

| Contenuto | Campo del registro |
|---|---|
| Identificativo, scenario operativo e condizioni di innesco | `id`, `scenario`, `trigger` |
| Catena causale: hardware → BLE → Android → Core → notifica → percezione umana | `causal_chain` |
| Conseguenza, gravità, rilevabilità e incertezza | `consequence`, `severity`, `detectability`, `uncertainty` |
| Mitigazioni preventive, diagnostiche e di recupero | `mitigation` |
| Requisiti e test che verificano le mitigazioni | `requirements`, `verification_tests`, `validation` |
| Rischio residuo e decisione firmata dal revisore di sicurezza | `residual_risk`, `decision`, `reviewer`, `status` |

La gravità registrata è una proposta iniziale; la conferma il revisore di sicurezza al G3. Un collegamento che non esiste ancora si scrive «da definire», senza inventare ID.

**Non usare soltanto un punteggio RPN per accettare un rischio grave:** una combinazione a bassa frequenza e alta severità richiede comunque una valutazione esplicita. Le probabilità non si inventano.

## 5. Registro degli hazard

Il registro versionato [`docs/safety/hazard-register.yaml`](../safety/hazard-register.yaml) è l'**unica fonte** del testo degli hazard (H-01…H-34): le RFC e gli altri documenti ne citano solo gli ID, senza riscriverne scenario o mitigazioni.

Indice per area, solo per orientarsi:

| Area | Hazard |
|---|---|
| Sensore e semantica delle osservazioni | H-01, H-02, H-06, H-12, H-18, H-19, H-29 |
| Collegamento BLE | H-03, H-21, H-25, H-26, H-28, H-34 |
| Ordinamento, persistenza e ripristino | H-07, H-08, H-09, H-24, H-30 |
| Piattaforma Android | H-04, H-20, H-31, H-32 |
| Consegna e percezione dell'allarme | H-05, H-27, H-33 |
| Uso, configurazione e limiti strutturali | H-11, H-13, H-14, H-15, H-17, H-22, H-23 |
| Funzioni fuori dalla 0.x | H-10, H-16 |

Ogni hazard resta **OPEN** finché mitigazione e test non sono verificati; l'assenza di bug osservati non chiude un rischio.

## 6. Livelli di maturità degli adattatori

| Livello | Valore di `MaturityLevel` (RFC-002 §4) | Requisiti minimi | Uso consentito |
|---|---|---|---|
| L0 | `L0_RESEARCH` | Produttore e modello censiti, protocollo non verificato | Documentazione |
| L1 | `L1_PROTOCOL_EXPERIMENTAL` | Gate G0: identificazione BLE, semantica e trasporto provati, prove manuali | Banco di prova, senza bambini |
| L2 | `L2_FUNCTIONAL_LAB` | Gate G1: test automatici, casi negativi, firmware identificato | Banco di prova, senza bambini |
| L3 | `L3_SYSTEM_VALIDATED` | Gate G2 e G3: test end-to-end, matrice Android/OEM, hazard mitigati, revisione indipendente | Solo nell'ambito validato |
| L4 | `L4_RELEASE_APPROVED` | Gate G4: valutazione legale e normativa, documentazione approvata | Distribuzione nei limiti dichiarati |

- **Nessuna prova con bambini** a nessun livello del progetto. Si usano carichi rappresentativi e manichini; i test di percepibilità coinvolgono adulti consenzienti.
- **L3 non significa conformità legale.** L4 non può essere assegnato da CI. L'uso reale come sistema antiabbandono richiede la decisione documentata di responsabili competenti e, per legge, un dispositivo con la dichiarazione del suo fabbricante (§2.2).
- Il simulatore ha maturità `SIMULATED` (RFC-002 §4), che non è un livello di questa scala e non vale mai come L3 o superiore.
- Sotto L3, e sempre con `SIMULATED`, l'interfaccia non presenta il monitoraggio come protezione: mostra lo stato sperimentale e «sperimentale: non usare come protezione» (AND-022, §11).
- La coesistenza con l'app originale su un dispositivo in uso reale è ammessa solo da L3 e nell'ambito validato (§2.2, AND-013).

## 7. Gate di rilascio

Gli esiti di ogni gate si registrano in [`docs/safety/release-gates.md`](../safety/release-gates.md).

### G0: evidenza di protocollo

Ogni voce ha valore, evidenza e test nella sezione «Semantica e trasporto» della scheda del dispositivo ([modello](../devices/_template.md)). Un campo non provato resta `?` e vale come il caso più sfavorevole (per esempio una sola centrale ammessa, nessuna compatibilità CDM); `UpdateMode`, `StateOnConnect`, `OrderingGuarantee` e `connectSampleFresh` del segnale primario e le letture ripetibili vanno sempre provati.

- [ ] Modello, revisione hardware e firmware identificati; metodo di identificazione del firmware a ogni connessione documentato.
- [ ] Autenticazione, pairing e bonding (`requiresBonding`) e rotazione degli indirizzi (`addressRotation`) documentati.
- [ ] Capacità realmente leggibili, non solo dichiarate dal produttore (`CapabilityAccess`).
- [ ] `UpdateMode`, intervallo di heartbeat, `StateOnConnect` e `OrderingGuarantee` provati (RFC-002 §4).
- [ ] Freschezza della lettura alla connessione provata (`connectSampleFresh`): un valore in cache non conta come lettura fresca.
- [ ] Letture ripetibili: la lettura di `livenessProbe` (`ON_CHANGE`) e tutte quelle dell'adattatore (`HEARTBEAT`, `READ_ON_DEMAND`) non cambiano lo stato del dispositivo, ripetute almeno per la durata di una sessione di prova, con numero e intervallo registrati (RFC-002 §4, RFC-005 §7.4).
- [ ] Rilevabilità a seduta vuota (`advertisesWhenIdle`) e necessità di connessione continua (`requiresContinuousConnection`) provate.
- [ ] Compatibilità con l'associazione `CompanionDeviceManager` provata (RFC-005 §4).
- [ ] Parametri di connessione e supervision timeout misurati (H-21).
- [ ] Latenza di `NO_LOAD` alla rimozione del carico misurata e confrontata con supervision timeout più grazia *G*: se nei casi tipici è maggiore, il profilo non è idoneo al monitoraggio.
- [ ] Durata dei `NO_LOAD` transitori con il carico spostato misurata (H-29).
- [ ] Coesistenza con l'app originale misurata (`maxConcurrentCentrals`) su un dispositivo di prova, mai su un dispositivo in uso reale (H-13).
- [ ] Dati e sequenze acquisiti in modo riproducibile; catture grezze solo nel repository privato di ricerca.

### G1: correttezza del Core

- [ ] Invarianti INV-001…012 verificati con test property-based.
- [ ] Test CAP, OBS-T, ALM-T ed ENG-T superati, inclusi eventi casuali e duplicati.
- [ ] Nessun passaggio da sessione attiva a stato rassicurante senza evidenza o attestazione.
- [ ] Persistenza e ripristino degli incidenti testati.

### G2: runtime Android

- [ ] Matrice RFC-005 §13 eseguita sui telefoni e sulle versioni dichiarate.
- [ ] Prove con schermo spento, Non disturbare, risparmio energetico, arresto forzato, «Stop» dal Task Manager, rimozione dai recenti, riavvio con e senza sblocco.
- [ ] Prove con Bluetooth spento senza callback GATT e con la revoca dei permessi (VAL-25, VAL-26, VAL-34).
- [ ] Nessuna falsa dichiarazione di consegna degli allarmi.
- [ ] Limitazioni non mitigabili riportate nell'app.

### G3: verifica di sicurezza

- [ ] Registro degli hazard aggiornato e revisionato: gravità, rischio residuo e decisione firmati per ogni hazard.
- [ ] Scenari critici e casi negativi superati.
- [ ] Tempi di rilevamento e consegna **misurati**, con distribuzioni e peggiori casi osservati.
- [ ] Soglie di accettazione definite **prima** della campagna di prova da revisori competenti.
- [ ] Percepibilità e attivazione automatica verificate (REG-02…04).

### G4: conformità e rilascio

- [ ] Verifica legale dell'insieme Nido + dispositivo + eventuali servizi (REG-07…13).
- [ ] Requisiti del D.M. 122/2019 mappati con evidenze e responsabilità.
- [ ] Dichiarazioni e avvertenze non fuorvianti.
- [ ] Piano di incident response, supporto e regressione firmware.
- [ ] Approvazione umana documentata; nessun rilascio safety automatico.

Se un gate fallisce, **non si promuove** il supporto. Il progetto può restare open source e sperimentale senza dichiararsi un sostituto.

## 8. Piano di prova e misure

### 8.1 Test funzionali

- Inserimento e rimozione del carico, chiusura e apertura della clip, assenza di sensore.
- Fine viaggio normale: nessun avviso dopo `EMPTY_OBSERVED` o clip aperta.
- Allontanamento del telefono durante una sessione, ritorno, presa visione, riarmo, attestazione.
- Sensore non associato, collegamento perso, ripristino senza nuova osservazione.
- Bluetooth spento e riacceso, permesso revocato, collegamento intermittente al limite della portata.
- Rilettura invariata dopo la riconnessione; `NO_LOAD` transitorio con il carico spostato.
- Eventi vecchi, duplicati, corrotti, firmware sconosciuto, più seggiolini.
- Crash durante l'outbox, commit fallito, stato persistito illeggibile.

### 8.2 Test hardware e ambientali

- Sensibilità al posizionamento con carichi rappresentativi, **mai con bambini**.
- Batterie nuove, scariche e sostituite; riavvio del sensore e radio intermittente.
- Temperature e condizioni ambientali nei limiti dichiarati dal fabbricante.
- Coesistenza con il Bluetooth dell'auto, cuffie, altri dispositivi BLE e l'app originale, solo su dispositivi di prova.
- Nessuna modifica fisica al seggiolino.

### 8.3 Test Android

Matrice di RFC-005 §13. Ogni esecuzione registra i campi del formato di §10 (telefono, build fingerprint, versione di Android, target SDK, politica energetica dell'OEM, firmware, versione dell'adattatore, strategia di attivazione). La copertura si definisce prima del rilascio e non si generalizza a tutti gli smartphone.

### 8.4 Metriche

| Metrica | Definizione | Nota |
|---|---|---|
| `LinkLossDetectionLatency` | Allontanamento fisico → `LinkChanged(DISCONNECTED)` | Dipende dal supervision timeout (H-21) |
| `NoLoadRemovalLatency` | Rimozione del carico → `NO_LOAD` ricevuto | Gate G0; confronto con supervision timeout più *G* |
| `DetectionLatency` | Evento fisico → valutazione di rischio | p50, p95, p99, massimo osservato |
| `AlarmIntentLatency` | Valutazione → intento persistito | Distinta dalla consegna |
| `PlatformAcceptanceLatency` | Intento → accettazione dell'API Android | Non equivale a percezione |
| `DeadlineLateness` | Scadenza pianificata → `Tick` elaborato, a schermo spento | H-20 |
| `PerceptionRate` | Avvisi effettivamente notati in prove controllate | Con campione e condizioni |
| `MissedHazardRate` | Scenari di rischio senza allarme richiesto | Probabilità mai inventate |
| `FalseAlarmRate` | Avvisi senza condizione di rischio definita | Per profilo; include le fini viaggio |
| `RecoveryLatency` | Ripristino del runtime → prima osservazione valida | Include gli intervalli non osservabili |
| `BatteryImpact` | Consumo su telefono e sensore rispetto al riferimento senza Nido | Misure ripetibili |

Non si fissano percentuali di affidabilità o tempi massimi per l'uso reale senza i criteri di G3. Per i simulatori si possono fissare soglie tecniche di CI, separate dai criteri di sicurezza.

## 9. Matrice di test di validazione

Il registro versionato è [`docs/validation/test-matrix.yaml`](../validation/test-matrix.yaml) (VAL-01…42, almeno uno per hazard). Ogni VAL è una prova sul sistema integrato o sull'hardware; i test unitari e di integrazione delle altre RFC (`related_tests`) ne sono il prerequisito, non il sostituto.

Ogni voce ha precondizioni, passi, esito atteso con stati e motivi di RFC-003 e RFC-004, criterio di accettazione e test collegati. Un criterio `TBD-G3` è una soglia che i revisori fissano prima della campagna di prova (§7, G3). VAL-03, VAL-04 e VAL-05 coprono più cause diverse e sono stati divisi senza rinumerare: i nuovi scenari sono VAL-25…VAL-33.

## 10. Automazione ed evidenze

- **JUnit 5 / Kotest** per reducer, invarianti e test property-based, con clock virtuale.
- **Test strumentali Android** per permessi, canali di notifica, Room e ciclo di vita del servizio.
- **ADB** per scenari riproducibili (standby, terminazione del processo, permessi); prove manuali separate per arresto forzato e restrizioni OEM.
- **HCI snoop log, Wireshark, nRF Connect** solo su dispositivi posseduti; catture grezze esclusivamente nel repository privato di ricerca.
- **CI**: test statici, unitari, strumentali e di regressione; non approva mai la conformità.

Ogni esecuzione, di un VAL o di un AND-T, produce un record versionato in `docs/validation/results/`, con lo stesso formato:

```yaml
test_id: VAL-03                    # VAL-NN oppure AND-TNN
run_date: AAAA-MM-GG
adapter: qshino
adapter_version: TO_BE_VERIFIED
profile: TO_BE_VERIFIED
maturity: L0_RESEARCH
model: TO_BE_VERIFIED
hardware_revision: TO_BE_VERIFIED
firmware: TO_BE_VERIFIED
activation_strategy: TO_BE_VERIFIED  # RFC-005 §4.5
android_device: TO_BE_VERIFIED       # produttore e modello, mai il numero di serie
android_build_fingerprint: TO_BE_VERIFIED
android_version: TO_BE_VERIFIED
target_sdk: TO_BE_VERIFIED
oem_power_policy: TO_BE_VERIFIED     # risparmio energetico e ottimizzazioni dell'OEM attivi
app_commit: TO_BE_VERIFIED
policy_parameters: {}                # valori di simulazione usati (G, syncTimeoutMs…)
load: TO_BE_VERIFIED                 # carico rappresentativo o manichino; mai bambini
scenario: disconnect_after_positive_occupancy
expected: POSSIBLE_SEPARATION CRITICAL dopo la grazia
actual: NOT_RUN
result: NOT_RUN                      # PASS | FAIL | INCONCLUSIVE | NOT_RUN
samples: 0
measurements: {}                     # chiavi delle metriche di §8.4; latenze in ms con p50, p95, p99, max
deviations: []
evidence: []                         # file del repository; catture grezze solo nel repository privato
privacy_checked: false
reviewer: UNASSIGNED
```

**Privacy.** Nei risultati e nelle evidenze non compaiono indirizzi MAC, nomi Bluetooth, numeri di serie, identificativi di associazione, posizioni, nomi o numeri di telefono. `privacy_checked: true` si imposta solo dopo questa verifica.

Non si simulano risultati di prove reali: `NOT_RUN` resta tale finché il test non è eseguito e documentato.

## 11. Comunicazione pubblica

**Consentito durante lo sviluppo:**

- «OpenNest è un framework sperimentale open source per studiare l'interoperabilità dei dispositivi antiabbandono».
- «Adattatore Chicco Easy-Tech: protocollo in ricerca».
- «Compatibilità BLE verificata in laboratorio sul firmware X, senza validazione del sistema di allarme».

**Vietato senza prove e senza i gate:**

- «Nido è omologata», «certificata», «sicura», «garantita».
- «Funziona sempre in background».
- «Sostituisce l'app del produttore» o «soddisfa l'obbligo di legge».
- «Allarme garantito anche con telefono spento o notifiche disabilitate».
- «Protezione» riferita a un adattatore sotto L3, e qualunque formula che lasci intendere un uso in aggiunta al dispositivo del produttore.
- Dire che un profilo soddisfa, o non soddisfa, una lettera dell'Allegato A: l'interfaccia descrive la funzione («attivazione automatica non disponibile»), non la conformità.

L'interfaccia non mostra mai un generico «Tutto sotto controllo» e indica sempre il livello di maturità dell'adattatore. Con un livello inferiore a L3 mostra «sperimentale: non usare come protezione». Quando un canale di avviso è bloccato parla di «monitoraggio compromesso», non di «protezione compromessa».

## 12. Incident response e manutenzione

1. Segnalazione riservata secondo `SECURITY.md` (segnalazione privata di GitHub) per possibili falsi negativi e problemi di sicurezza.
2. Classificare impatto, dispositivi e firmware interessati e riproducibilità.
3. Se il rischio non è mitigabile, ritirare il livello di supporto e avvisare gli utenti interessati quando possibile.
4. Pubblicare un advisory con workaround, versioni coinvolte e stato della correzione.
5. Aggiungere test di regressione prima di ripromuovere l'adattatore.
6. Versionare policy, adattatori, profili e matrice di validazione; un aggiornamento firmware significativo può invalidare la validazione precedente.

L'assenza di telemetria richiede canali chiari per segnalazioni volontarie e diagnosi esportabili con dati minimizzati, senza payload grezzi (DEV-010).

## 13. Ruoli e approvazioni

| Ruolo | Responsabilità |
|---|---|
| Manutentore di OpenNest | Qualità del codice, test, versioni, revisioni |
| Manutentore dell'adattatore | Protocollo, firmware, profili, prove del dispositivo |
| Revisore di sicurezza indipendente | Analisi dei rischi e verifica delle mitigazioni |
| Responsabile dei test Android | Matrice OEM, consegna, ripristino |
| Consulente di conformità | Applicabilità normativa e responsabilità della distribuzione |
| Approvatore del rilascio | Decisione documentata su ambito e limitazioni |

Durante la prototipazione una persona può coprire più ruoli, ma la revisione indipendente è un gate prima di qualunque dichiarazione di idoneità all'uso reale.

Nella serie 0.x il curatore (`MarcelloCuoghi`) è revisore di sicurezza: firma `decision` e conferma le gravità nel registro degli hazard (decisione del 2026-12-22). Non è indipendente dal progetto, quindi il G4 e ogni dichiarazione di idoneità all'uso reale richiedono comunque un revisore indipendente.

## 14. Criteri di completamento del prototipo 0.x

- [ ] `core-api`, `core-safety`, `core-alarm`, `core-engine` implementati con i test CAP, OBS-T, ALM-T ed ENG-T verdi.
- [ ] Invarianti INV-001…012 coperti da test property-based.
- [ ] Simulatore di cuscino e clip con collegamento, batteria, fault e riavvio programmabili.
- [ ] App Android con trasporto finto (M1) e consegna locale (M4), con stato e avvisi chiaramente sperimentali.
- [ ] Test negativi e crash/riavvio simulati.
- [ ] Catalogo dispositivi a L0 (`L0_RESEARCH`) di default.
- [ ] Nessuna promessa di conformità o di sostituzione delle app originali.

**Questo gate autorizza un prototipo tecnico, non un rilascio safety.**

## 15. Decisioni proposte

1. Adottare il modello a cinque livelli L0…L4 come **unica** scala di maturità.
2. Bloccare ogni rilascio come dispositivo antiabbandono fino a evidenze end-to-end e verifica normativa dell'insieme.
3. Usare registro degli hazard, matrice di validazione e tracciabilità normativa come artefatti versionati; il registro è l'unica fonte del testo degli hazard.
4. Separare metriche misurate e soglie da validare; niente numeri di affidabilità inventati.
5. Prevedere il ritiro del supporto quando firmware, Android o risultati di prova invalidano la validazione.
6. Mantenere la distribuzione gratuita e non commerciale salvo verifica legale (REG-13).

## 16. Struttura del repository

```text
opennest-specs/docs/
  rfcs/         RFC-001…007
  safety/       hazard-register.yaml, requirements-traceability.csv, release-gates.md, incident-response.md
  validation/   test-matrix.yaml, results/
  devices/      una scheda per modello (produttore-modello.md)
  research/     ricerche di mercato
```

## 17. Fonti normative e tecniche

- [D.M. 122/2019 su Normattiva](https://www.normattiva.it/uri-res/N2Ls?urn:nir:ministero.infrastrutture.trasporti:decreto:2019-10-02;122)
- [Gazzetta Ufficiale, D.M. 122/2019](https://www.gazzettaufficiale.it/atto/serie_generale/caricaDettaglioAtto/originario?atto.dataPubblicazioneGazzetta=2019-10-23&atto.codiceRedazionale=19G00130)
- [Codice della strada, art. 172](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:1992-04-30;285~art172)
- [MIT, FAQ sui dispositivi antiabbandono](https://mit.gov.it/comunicazione/news/faq-sui-seggiolini-antiabbandono)
- [EUR-Lex, Regolamento (UE) 2023/988](https://eur-lex.europa.eu/legal-content/IT/ALL/?uri=CELEX:32023R0988)
- [EUR-Lex, Regolamento (UE) 2024/2847](https://eur-lex.europa.eu/legal-content/IT/ALL/?uri=CELEX:32024R2847)
- [EUR-Lex, Direttiva (UE) 2024/2853](https://eur-lex.europa.eu/legal-content/IT/ALL/?uri=CELEX:32024L2853)
- [D.Lgs. 6 novembre 2026, n. 211](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2026-11-06;211)
- [Android: foreground service types](https://developer.android.com/develop/background-work/services/fgs/service-types)

## Cronologia

| Versione | Data | Modifiche |
|---|---|---|
| 0.1 | 2026-12-19 | Bozza iniziale. |
| 0.2 | 2026-12-21 | Fonti normative riverificate: obbligo d'uso dell'art. 172 CdS, definizione dell'art. 1, art. 3 lett. b) completa, lettera e) dell'Allegato A, obblighi dell'art. 5, CRA e D.Lgs. 211/2026, GPSR senza attribuzioni non sostenute dal testo; link Normattiva sostituito. REG-10…13. H-13 riscritto, H-19…H-24. Livelli L0…L4 legati ai gate, nessuna prova con bambini. Nuove metriche di latenza. DoD del prototipo allineata a RFC-007. Include i rilievi della revisione indipendente: registro degli hazard come unica fonte, con catena causale, gravità, incertezza, requisiti, test e rischio residuo, e nuovi H-25…H-33; matrice VAL con precondizioni, passi, esito, accettazione e test collegati, VAL-03/04/05 divisi in VAL-25…VAL-33 e nuovi VAL-34…VAL-41; formato unico dei risultati per VAL e AND-T, con regole di privacy; checklist G0 con i campi di semantica e trasporto; eccezione di coesistenza solo da L3; etichette di maturità allineate a `MaturityLevel`; REG-05 esteso al telefono; liste di comunicazione completate; ruoli e criteri tradotti. Seconda verifica: rimandi di REG-02 e REG-04 completati. |
| 0.2 | 2026-12-22 | Decisioni del curatore confermate; D-01 modificata: hazard H-34 (contesto di viaggio), VAL-42, REG-01 aggiornato; curatore revisore di sicurezza per la 0.x (§13). Resta in bozza fino a G0. |
| 0.2 | 2026-12-24 | §7, G0: letture ripetibili senza effetti sul dispositivo. |
