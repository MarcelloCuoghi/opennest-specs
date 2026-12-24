# <Produttore> <Modello>

- **Livello:** L0 (`L0_RESEARCH`)
- **Tipologia:** pad | clip | integrato | autonomo
- **Produttore:** ragione sociale del fabbricante, con fonte
- **Adattatore:** `opennest-core/adapters/<slug>` (se esiste)
- **Ultimo aggiornamento:** AAAA-MM-GG

## Hardware documentato dal produttore

Una voce per fatto, ciascuna con la sua fonte tra parentesi quadre (es. [Libretto, §1.2]). Le fonti secondarie si marcano [SEC]; un fatto senza fonte si scrive «da verificare».

## Capacità (RFC-002)

| PhysicalSignal | Access | Note / evidenza |
|---|---|---|
| | DECLARED | |

## Semantica e trasporto (RFC-002 §4)

Valori provati al gate G0 (RFC-006 §7). `?` = non verificato, non «assente». Un indizio dalla documentazione del produttore resta `?` finché un test non lo conferma.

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
| `maxConcurrentCentrals` | ? | | |
| `requiresContinuousConnection` | ? | | |
| Compatibilità con l'associazione CDM | ? | | |
| Identificazione del firmware a ogni connessione | ? | | |
| Parametri di connessione e supervision timeout (H-21) | ? | | |
| Latenza di `NO_LOAD` alla rimozione del carico | ? | | |
| Durata dei `NO_LOAD` transitori (H-29) | ? | | |

## Trasporto e protocollo

Advertising, servizi e caratteristiche, pairing, autenticazione, cifratura, comportamento con più centrali. Solo conclusioni, niente payload grezzi.

## Versioni testate

| HW rev | Firmware | Android / telefono | Adattatore | Esito |
|---|---|---|---|---|

## Limiti noti

## Fonti

Link puntuali con la data di consultazione.
