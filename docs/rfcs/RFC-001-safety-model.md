# OpenNest RFC-001: Safety Model

**Stato:** Accepted 0.2 (2026-12-22)
**Progetto:** Nido / OpenNest
**Data:** 2026-12-21
**Dipende da:** —
**Ambito:** principi, dimensioni del modello, invarianti e ripartizione delle responsabilità tra le RFC.

> Le soglie temporali citate nelle RFC sono ipotesi per test e simulazione, non parametri di sicurezza validati. Progetto sperimentale: non usarlo come protezione antiabbandono, né da solo né in aggiunta al dispositivo del produttore, e mai con un bambino a bordo (RFC-006 §6).

## 1. Principi

| ID | Principio | Descrizione |
|---|---|---|
| SAF-001 | Fail-safe | In caso di incertezza non si dichiara una situazione rassicurante senza prove. |
| SAF-002 | Indipendenza dall'hardware | Nessuna logica di sicurezza specifica di un produttore nel Core; i protocolli stanno negli adattatori. |
| SAF-003 | Guidato da input | Ogni cambiamento di stato è causato da un input identificabile e serializzato: evento di dispositivo, condizione di piattaforma, scadenza temporale, azione utente o ricevuta di consegna. |
| SAF-004 | Deterministico | Stesso stato iniziale, stessa sequenza di input e stessi istanti = stesso risultato. Le tabelle decisionali non contengono alternative («A o B»). |
| SAF-005 | Osservabile | Ogni decisione è spiegabile con motivi e riferimenti alle evidenze, e verificabile a posteriori. |
| SAF-006 | Offline-first | Valutazione e allarme locale non dipendono da Internet, server o account. |
| SAF-007 | Ambiguità pericolosa | Se **tutte** le interpretazioni plausibili di un'evidenza sono pericolose, la risposta si dimensiona sull'interpretazione più grave. Se almeno un'interpretazione plausibile è innocua, la risposta resta proporzionata e l'incertezza è dichiarata. |

SAF-007 è la regola che governa la perdita del collegamento durante una sessione con presenza: o il telefono si è allontanato dal seggiolino (possibile abbandono) o il monitoraggio si è interrotto con il bambino a bordo. Entrambe le letture sono pericolose, quindi la risposta è un allarme urgente (RFC-004 §4), pur senza affermare che l'abbandono sia certo.

Quando la perdita ha una causa locale al telefono (Bluetooth spento, permesso revocato) esiste anche una lettura innocua: l'adulto ha spento il Bluetooth accanto al bambino. Questa lettura resta plausibile solo per un tempo limitato (`localLossEscalationMs`) e solo finché la condizione è presente. Poi valgono di nuovo le due letture pericolose e la risposta diventa critica (RFC-003 §8.2, R4).

Quando la perdita avviene **in viaggio**, cioè con telefono e seggiolino nello stesso veicolo in movimento (il collegamento era connesso per tutto il viaggio, durato almeno un tempo minimo), la prima lettura non è plausibile: l'adulto con il telefono sta viaggiando con il seggiolino. Resta la seconda, il monitoraggio interrotto con il bambino forse a bordo, e la risposta è un avviso (`WARNING`). Alla prima interruzione (l'adulto si allontana a piedi, il contesto diventa sconosciuto o non è confermato, la sosta supera un limite, il processo riparte) tornano entrambe le letture pericolose e la risposta diventa critica senza altra attesa. Una perdita durante una sosta, o un viaggio iniziato dopo la perdita, non la rinviano. Senza una sorgente del contesto di viaggio la risposta è sempre critica (RFC-003 §5.5, R5b; RFC-004 §4; D-01).

## 2. Dimensioni indipendenti

Il modello separa fatti diversi che non vanno mai fusi in un unico stato:

| Dimensione | Domanda | Tipo normativo | Definito in |
|---|---|---|---|
| Seduta | Il sensore rileva un carico? | `LoadState` | RFC-002 §5 |
| Ritenuta | La clip è chiusa? | `ClosureState` | RFC-002 §5 |
| Collegamento | Il dispositivo è raggiungibile? | `LinkState`, `LinkCause` | RFC-002 §6 |
| Sessione | C'è un monitoraggio in corso per questo seggiolino? | `MonitoringSession` | RFC-003 §7 |
| Valutazione | Che cosa giustificano le evidenze? | `SafetyStatus`, `ReasonCode` | RFC-003 §8 |
| Allarme | Quale risposta è richiesta e a che punto è? | `AlarmLevel`, `IncidentLifecycle` | RFC-004 §3, §5 |
| Consegna | L'avviso è stato accettato dalla piattaforma? | `DeliveryStatus` | RFC-004 §9 |
| Prontezza | Il telefono ha i prerequisiti per monitorare? | `ProtectionReadiness` | RFC-005 §6 |

Regole di base:

- `UNKNOWN` non equivale a `NO_LOAD` (seduta vuota).
- La disconnessione non dimostra che il bambino sia stato rimosso.
- La clip chiusa (`RESTRAINT_CLOSURE`) non dimostra la presenza fisica (`SEAT_OCCUPANCY`), e la clip aperta non ne dimostra l'assenza.
- Una valutazione rassicurante non è mai una garanzia: lo stato `EMPTY_OBSERVED` significa «seduta rilevata vuota da quel sensore, con dato fresco», non «bambino al sicuro».

## 3. Glossario

| Termine | Significato |
|---|---|
| Osservazione | Valore decodificato da un adattatore (`DeviceObservation`), senza interpretazione di rischio. |
| Record d'ingresso | Osservazione o evento accettato dal Core, con identificativo, sequenza e istante di ricezione assegnati dal Core (RFC-003 §5). |
| Evidenza | Interpretazione di un'osservazione al momento della valutazione, con la sua validità (`CURRENT`, `STALE`, `HISTORICAL`). |
| Sessione di monitoraggio | Periodo, per un seggiolino, che inizia automaticamente con un'evidenza positiva e termina con un'evidenza di fine sessione confermata, con un'attestazione dell'utente o con la disattivazione o la rimozione dopo la revisione del rischio (RFC-003 §7, INV-010). |
| Viaggio | Intervallo in cui il telefono risulta in un veicolo in movimento, comprese soste brevi (RFC-003 §5.5). Descrive il telefono, non il seggiolino: non prova la presenza né l'assenza del bambino. |
| Valutazione (assessment) | Stato e motivi per un dispositivo, prodotti dal reducer di sicurezza. |
| Incidente | Episodio di allarme identificabile, con livello, ciclo di vita e cronologia (RFC-004). |
| Presa visione (acknowledgement) | L'utente dichiara di aver visto l'avviso. Non è una risoluzione. |
| Attestazione | L'utente dichiara di aver verificato fisicamente il veicolo. È un'azione distinta dalla presa visione, registrata come evidenza umana con i suoi limiti (RFC-004 §7). |
| Prontezza (readiness) | Stato dei prerequisiti di piattaforma: permessi, radio, canali di notifica, associazione. |

## 4. Pipeline e ripartizione delle responsabilità

```text
Dispositivo ─► Adattatore (protocollo) ─► DeviceObservation / AdapterEvent
Piattaforma (radio, permessi, link) ──────► PlatformEvent
                       │
                       ▼
               Engine del Core (RFC-007): coda serializzata, clock, persistenza
                       │
     ┌─────────────────┴──────────────────┐
     ▼                                    ▼
Reducer di sicurezza (RFC-003)      Reducer di allarme (RFC-004)
SafetyAssessment per dispositivo ─► incidenti, livelli, AlarmIntent
                                          │
                                          ▼
                              Consegna di piattaforma (RFC-005)
```

- Gli adattatori producono **solo osservazioni ed eventi di protocollo**, mai valutazioni.
- Il runtime di piattaforma produce **solo** eventi di collegamento e condizioni di piattaforma, mai osservazioni di occupazione.
- I reducer sono funzioni pure; gli effetti (persistenza, timer, notifiche) li esegue l'engine dopo il commit (RFC-007).

## 5. Livelli di allarme

| Livello | Risposta | Esempio |
|---|---|---|
| `INFO` | Interfaccia e log, nessun disturbo | Sessione avviata, seduta rilevata vuota |
| `WARNING` | Notifica persistente con azione correttiva | Bluetooth spento durante una sessione (se persiste oltre `localLossEscalationMs` segue un allarme `CRITICAL` di possibile separazione); collegamento perso in viaggio (alla fine del viaggio segue un allarme `CRITICAL`); batteria del sensore scarica |
| `CRITICAL` | Allarme locale urgente, visivo più acustico o aptico, continuo finché serve | Collegamento perso durante una sessione con presenza, fuori da un viaggio |
| `EMERGENCY` | Escalation aggiuntiva configurata, se disponibile | Allarme critico non risolto e senza presa visione oltre la soglia |

La classificazione completa è in RFC-004 §4. Le soglie (grazia sul collegamento, ripetizioni, escalation) sono parametri di policy con valori solo di simulazione.

## 6. Guasti e limiti dichiarati

- Bluetooth disattivato o permessi revocati: il monitoraggio non è possibile; con una sessione attiva l'utente riceve un avviso, che diventa un allarme critico se la condizione persiste.
- Batteria del sensore scarica: avviso; possibile perdita del monitoraggio.
- App terminata, arresto forzato o telefono spento: nessun avviso è possibile finché il codice non torna in esecuzione; al ripristino si registra l'intervallo non osservato.
- Notifiche disabilitate o esecuzione in background limitata: il monitoraggio è compromesso e lo si dichiara.
- Telefono lasciato in auto: la distanza tra telefono e seggiolino non cambia, quindi l'abbandono non è rilevabile. È un limite strutturale dell'architettura basata sul telefono.
- Eventi invalidi, duplicati o fuori ordine: scarto e diagnostica.
- Stato salvato illeggibile: si riparte con una sessione presunta per ogni seggiolino abilitato, accettando possibili falsi allarmi (RFC-003 §10.4).
- Limiti di piattaforma. Su Android la revoca di un permesso di runtime (per esempio `BLUETOOTH_CONNECT`) termina il processo: nessun avviso è possibile finché l'app non riparte, e senza il permesso la ripartenza utile richiede che l'utente apra l'app. Dopo un riavvio del telefono Nido non gira finché l'utente non lo sblocca (Direct Boot). Un arresto forzato la ferma finché l'utente non la riapre. Un'app non aperta per mesi può essere ibernata e perdere i permessi. In tutti questi casi il monitoraggio è interrotto senza allarme (H-04, H-31, H-32; RFC-005 §8.2, §8.3).

## 7. Invarianti

| ID | Invariante | Test di riferimento |
|---|---|---|
| INV-001 | Una disconnessione non produce mai `NO_LOAD` né un'altra evidenza di assenza. | CAP-02, OBS-T04 |
| INV-002 | L'assenza di eventi non è prova di assenza. | OBS-T17 |
| INV-003 | Presa visione ≠ risoluzione: un'`Acknowledge` non porta mai un incidente in `RESOLVED`. | ALM-T04 |
| INV-004 | Un'osservazione più vecchia secondo l'ordinamento del profilo non sovrascrive una più recente; un'osservazione con ordinamento non verificato non riduce mai il rischio. | CAP-05, CAP-15, OBS-T10, OBS-T20 |
| INV-005 | Il monitoraggio non è dichiarato operativo se mancano capacità leggibili, permessi o collegamento. | OBS-T14, AND-T06, AND-T23 |
| INV-006 | Ogni incidente conserva motivi, revisione della valutazione ed evidenze che lo hanno generato. | ALM-T02, ALM-T59 |
| INV-007 | Un dispositivo con dati insufficienti o maturità non operativa (inferiore a L3, `SIMULATED` compreso) non è presentato come protezione operativa. | CAP-07, CAP-22, OBS-T19, OBS-T30, ALM-T53 |
| INV-008 | La perdita del monitoraggio durante una sessione attiva non diventa mai `NOT_MONITORING` o `EMPTY_OBSERVED` senza una nuova evidenza di fine sessione, un'attestazione, oppure la disattivazione o la rimozione decise dall'utente dopo la revisione del rischio. | OBS-T13, OBS-T44, OBS-T49 |
| INV-009 | Riconnessione, riavvio o ripristino del processo non risolvono un incidente `CRITICAL` o `EMERGENCY`. | ALM-T07, ALM-T15, ALM-T28, ALM-T55 |
| INV-010 | Una sessione termina solo con: un'evidenza di fine sessione corrente, di qualità `DIRECT`, con ordinamento verificato e confermata per `sessionEndConfirmMs`; un'attestazione; la disattivazione o la rimozione decise dall'utente dopo la revisione del rischio. Un'attestazione non chiude la sessione mentre un'evidenza positiva è corrente. | OBS-T02, OBS-T28, OBS-T43, OBS-T45 |
| INV-011 | Gli adattatori non producono `SafetyStatus` né eventi di collegamento; il runtime non produce osservazioni di seduta o ritenuta. | Per costruzione dei tipi (RFC-002 §6); test di architettura da definire |
| INV-012 | Ogni incidente `ACTIVE` di livello ≥ `CRITICAL` senza presa visione valida ha un allarme sonoro o aptico richiesto nella revisione d'azione corrente, anche dopo un riarmo o un ripristino (RFC-004, ALM-016). | ALM-T26, ALM-T36, ALM-T41, ALM-T43, ALM-T51, ALM-T52 |

Gli invarianti si verificano con test property-based e model-based (RFC-006 §10) oltre ai test di accettazione delle singole RFC.

## 8. Ripartizione dei test della bozza 0.1

La bozza 0.1 elencava test T01…T12 senza prefisso stabile. Sono **deprecati** e sostituiti da questi ID:

| Ex | Scenario | Sostituito da |
|---|---|---|
| T01 | Presenza rilevata | OBS-T01, OBS-T21 |
| T02 | Rimozione confermata | OBS-T02, ALM-T29 |
| T03 | Disconnessione con presenza | CAP-02, OBS-T04, ALM-T02 |
| T04 | Disconnessione dopo assenza confermata | OBS-T22 |
| T05 | Bluetooth spento | OBS-T26, OBS-T51, ALM-T33, ALM-T37, AND-T04 |
| T06 | Riconnessione | OBS-T07, OBS-T08, ALM-T07 |
| T07 | Batteria esaurita | VAL-06, ALM-T02, ALM-T20, ALM-T46 |
| T08 | Acknowledgement | ALM-T04, ALM-T26 |
| T09 | Evento obsoleto | CAP-05, OBS-T10 |
| T10 | Due seggiolini | CAP-09, OBS-T15, ALM-T17 |
| T11 | Riavvio app | OBS-T13, OBS-T32, ALM-T15 |
| T12 | Notifiche revocate | ALM-T13, AND-T06, AND-T07 |

## 9. Tipi della bozza 0.1 deprecati

I frammenti Kotlin della bozza 0.1 erano illustrativi e in conflitto con RFC-002…004. Restano solo come riferimento storico:

| Tipo 0.1 | Problema | Sostituito da |
|---|---|---|
| `OccupancyState { OCCUPIED, EMPTY, UNKNOWN }` | Confondeva seduta e presenza del bambino | `LoadState` (RFC-002 §5) |
| `ConnectionState` | Duplicato | `LinkState` (RFC-002 §6) |
| `JourneyState` | Nessun evento lo alimentava | `MonitoringSession` (RFC-003 §7) |
| `AlarmState { IDLE, WARNING, CRITICAL, ACKNOWLEDGED, RESOLVED }` | Mescolava severità e ciclo di vita | `AlarmLevel` + `IncidentLifecycle` (RFC-004) |
| `DeviceCapability` | Mescolava segnali fisici e funzioni | `PhysicalSignal` (RFC-002 §3) |
| `OccupancyObservation` | Timestamp non monotono, senza provenienza | `DeviceObservation` + record d'ingresso (RFC-002 §5, RFC-003 §5) |
| `AlarmAction.Resolve` | Permetteva una risoluzione manuale senza evidenza | `ConfirmPhysicalCheck`, attestazione distinta (RFC-004 §7) |
| `DeviceEvent.OccupancyChanged(occupied: Boolean)` | Booleano ambiguo | `SignalValue.SeatLoad` (RFC-002 §5) |
| `SafetyStatus.SAFE` | Nome che suggerisce una garanzia | `SafetyStatus.EMPTY_OBSERVED` (RFC-003 §8) |

## 10. Normativa

Il quadro normativo (D.M. 122/2019, art. 172 del Codice della strada, regolamenti UE) e i suoi limiti sono trattati in RFC-006 §2. In sintesi: la compatibilità software con un sensore non trasferisce a Nido la dichiarazione di conformità del produttore, e Nido non soddisfa da sola l'obbligo di legge.

## 11. Decisione proposta

1. Supportare due famiglie di dispositivi: quelli che forniscono osservazioni (seduta o clip), da cui il Core deriva il rischio, e quelli con un allarme proprio, i cui allarmi il Core inoltra come osservazioni senza adottarne la valutazione.
2. Adottare la separazione delle dimensioni (§2), gli invarianti (§7) e il principio SAF-007 come base vincolante di RFC-002…007.
3. Considerare normativi solo i tipi definiti nelle RFC indicate in §2; quelli di §9 sono deprecati.

## Riferimenti

- RFC-002…RFC-007 di questo repository.
- [Android: BLE in background](https://developer.android.com/develop/connectivity/bluetooth/ble/background)
- [Android: permessi Bluetooth](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
- [Android: permesso notifiche](https://developer.android.com/develop/ui/compose/notifications/notification-permission)

## Cronologia

| Versione | Data | Modifiche |
|---|---|---|
| 0.1 | 2026-12-19 | Bozza iniziale. |
| 0.2 | 2026-12-21 | Principio SAF-007; tabella delle dimensioni con rimandi ai tipi normativi; glossario; invarianti INV-009…011; deprecazione dei tipi e dei test T01…T12 della 0.1; `SAFE` rinominato `EMPTY_OBSERVED`. Include i rilievi della revisione indipendente: avvertenza d'uso riformulata; SAF-007 con il caso della causa locale limitata nel tempo; limiti di piattaforma Android e stato illeggibile in §6; INV-004, INV-007 e INV-010 precisati; INV-012. Seconda verifica: INV-008 comprende la disattivazione dopo la revisione del rischio; test di riferimento per ogni invariante. Analisi: `scaffolding/analyses/2026-12-21-revisione-specifiche/`. |
| 0.2 | 2026-12-22 | Decisioni del curatore (D-01…D-18) confermate, con D-01 modificata: SAF-007 applicato alla perdita del collegamento in viaggio (avviso fino alla fine del viaggio, poi allarme critico). Stato `Accepted`. |
