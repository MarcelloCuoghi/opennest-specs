# Chicco BebèCare Easy-Tech

- **Livello:** L0 (`L0_RESEARCH`), protocollo non verificato
- **Tipologia:** clip sulle cinture
- **Produttore:** Artsana S.p.A., marchio Chicco [Manuale [SEC]]
- **Adattatore:** `opennest-core/adapters/chicco-bebecare` (vuoto)
- **Ultimo aggiornamento:** 2026-12-21

## Hardware documentato dal produttore

- Clip Bluetooth con app [App Store]; batteria CR2032 sostituibile [Manuale [SEC]]; livello della batteria visibile nell'app [Manuale [SEC]].
- Massimo 3 dispositivi BebèCare per account famiglia [Manuale [SEC]]; il valore 4 riportato in precedenza è da verificare.
- Più smartphone sullo stesso account, **uno solo connesso** al dispositivo [Manuale [SEC]].
- Con la clip chiusa l'app originale mostra «connesso – bambino seduto» [Manuale [SEC]]: OpenNest non fa questa equivalenza.
- Livelli d'allarme dell'app originale secondo la descrizione della versione 1.7.2 [App Store]; le edizioni precedenti del manuale ne descrivono 2 [Manuale [SEC]]. Dettagli in MR-001 §3.

[SEC] = copia secondaria di un documento del produttore, probabilmente un'edizione del 2019–2020.

## Capacità (RFC-002)

| PhysicalSignal | Access | Note / evidenza |
|---|---|---|
| `RESTRAINT_CLOSURE` | DECLARED | Clip chiusa **non** è presenza fisica (CAP-01) |
| `DEVICE_BATTERY` | DECLARED | Livello mostrato dall'app originale [Manuale [SEC]] |

## Semantica e trasporto (RFC-002 §4)

Nessun valore provato: gate G0 non eseguito.

| Campo | Valore | Evidenza | Test |
|---|---|---|---|
| `updateMode` (e `heartbeatIntervalMs`) | ? | | |
| `stateOnConnect` | ? | | |
| `ordering` (`OrderingGuarantee`) | ? | | |
| `connectSampleFresh` | ? | | |
| Letture ripetibili senza effetti (`livenessProbe`, letture `HEARTBEAT` e `READ_ON_DEMAND`) | ? | | |
| `requiresBonding` | ? | | |
| `addressRotation` | ? | | |
| `advertisesWhenIdle` | ? | | |
| `maxConcurrentCentrals` | ? | Il produttore dichiara un solo smartphone connesso [Manuale [SEC]] | |
| `requiresContinuousConnection` | ? | | |
| Compatibilità con l'associazione CDM | ? | | |
| Identificazione del firmware a ogni connessione | ? | | |
| Parametri di connessione e supervision timeout (H-21) | ? | | |
| Latenza di `NO_LOAD` alla rimozione del carico | n/a | Profilo clip: nessun segnale di carico | |
| Durata dei `NO_LOAD` transitori (H-29) | n/a | Profilo clip | |

## Trasporto e protocollo

Da verificare in `opennest-research` (gate G0): advertising, servizi, sicurezza, coesistenza con l'app originale (connessione singola dichiarata, H-13).

## Versioni testate

| HW rev | Firmware | Android / telefono | Adattatore | Esito |
|---|---|---|---|---|

Nessuna.

## Limiti noti

- Connessione singola dichiarata dal produttore: con Nido connessa l'app originale potrebbe non funzionare (H-13). Prove solo su un dispositivo di prova.
- Profilo clip: la clip aperta chiude la sessione anche con il bambino ancora seduto (H-19).
- Il comportamento degli allarmi dell'app originale dipende dalla sua versione.

## Fonti

- [App Store] [Chicco BebèCare](https://apps.apple.com/it/app/chicco-beb%C3%A8care/id1424256979): descrizione della versione 1.7.2 del 2026-05-12, consultata il 2026-12-21.
- [Manuale [SEC]] [Manuale d'istruzioni](https://www.cercaseggiolini.it/public/data/files/chicco-bebecare-easy-tech-manuale-istruzioni-cercaseggiolini.pdf), copia ripubblicata da cercaseggiolini.it, consultata il 2026-12-21.
- [Chicco, pagina prodotto](https://www.chicco.it/prodotti/in-auto-e-a-passeggio/in-auto/accessori-viaggio/chicco-beb%C3%A8care-easy-tech-8058664124817-00079463100000.html): non consultabile da client automatico il 2026-12-21; da verificare a mano.
