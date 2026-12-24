# UnipolTech Qshino

- **Livello:** L0 (`L0_RESEARCH`), protocollo non verificato
- **Tipologia:** cuscino con sensore di peso
- **Produttore:** UnipolTech S.p.A. (Gruppo Unipol); modello ALFAEVO PAD01 [Libretto, §8]
- **Adattatore:** `opennest-core/adapters/qshino` (vuoto)
- **Ultimo aggiornamento:** 2026-12-22
- **Priorità:** primo dispositivo per il gate G0 (decisione del curatore, 2026-12-22). Poiché due smartphone non possono connettersi insieme allo stesso cuscino [FAQ], le prove si fanno solo su un cuscino di ricerca, mai su uno che protegge un bambino (H-13, RFC-005 §4.4).

## Hardware documentato dal produttore

- Bluetooth Low Energy, banda 2400–2483,5 MHz, potenza massima 4 dBm [Libretto, §1.2].
- Batteria CR2450 non ricaricabile, sostituibile dall'utente; livello della batteria visibile nell'app [Libretto, §1.2; FAQ].
- Quando rileva il bambino il cuscino emette un bip; se lo smartphone è vicino, cuscino e smartphone si connettono automaticamente e un secondo bip conferma la connessione [Libretto, §3].
- Per l'associazione automatica il bambino deve essere seduto sul cuscino, con il Bluetooth attivo e lo smartphone vicino [FAQ]. È un indizio, non una prova, che il cuscino non sia rilevabile a seduta vuota.
- **Due smartphone non possono connettersi contemporaneamente** allo stesso cuscino: si connette uno solo dei due [FAQ].
- Un solo utente Master per cuscino; ogni utente, Master o Delegato, gestisce al massimo 3 Qshino; al massimo 5 Delegati per dispositivo [FAQ].
- Almeno 3 e al massimo 10 «Numeri Amici»; se lo smartphone non torna vicino all'auto, dopo 15 s parte un SMS, con la posizione se disponibile [FAQ; sito].
- Se il cuscino rileva il bambino ma non è connesso all'app emette bip periodici [FAQ; sito].
- Con la batteria esaurita il cuscino emette 4 bip e da quel momento smette di funzionare [FAQ; sito] (H-06).
- Il modulo di assistenza prevede l'oggetto «Cuscino - Aggiornamento software»: il software del cuscino può quindi cambiare (H-12) [Sito].
- L'app originale chiede di essere esclusa dalle ottimizzazioni della batteria di Android [FAQ].

## Capacità (RFC-002)

| PhysicalSignal | Access | Note / evidenza |
|---|---|---|
| `SEAT_OCCUPANCY` | DECLARED | Da verificare su dispositivo reale |
| `DEVICE_BATTERY` | DECLARED | Livello mostrato dall'app originale [Libretto, §1.2] |

## Semantica e trasporto (RFC-002 §4)

Nessun valore provato: gate G0 non eseguito.

| Campo | Valore | Evidenza | Test |
|---|---|---|---|
| `updateMode` (e `heartbeatIntervalMs`) | ? | | |
| `stateOnConnect` | ? | | |
| `ordering` (`OrderingGuarantee`) | ? | | |
| `connectSampleFresh` | ? | | |
| Letture ripetibili senza effetti (`livenessProbe`, letture `HEARTBEAT` e `READ_ON_DEMAND`) | ? | | |
| `requiresBonding` | ? | Il libretto fa selezionare il cuscino dal menu Bluetooth del sistema durante l'associazione [Libretto, §3]: indizio da verificare | |
| `addressRotation` | ? | | |
| `advertisesWhenIdle` | ? | Indizio contrario nelle FAQ (associazione solo con il bambino seduto) | |
| `maxConcurrentCentrals` | ? | Il produttore dichiara una sola connessione alla volta [FAQ] | |
| `requiresContinuousConnection` | ? | | |
| Compatibilità con l'associazione CDM | ? | | |
| Identificazione del firmware a ogni connessione | ? | | |
| Parametri di connessione e supervision timeout (H-21) | ? | | |
| Latenza di `NO_LOAD` alla rimozione del carico | ? | | |
| Durata dei `NO_LOAD` transitori (H-29) | ? | | |

## Trasporto e protocollo

Da verificare in `opennest-research` (gate G0): advertising e nome pubblicizzato, servizi, sicurezza, rotazione degli indirizzi, rilevabilità a seduta vuota, coesistenza con l'app originale (connessione singola dichiarata, H-13).

## Versioni testate

| HW rev | Firmware | Android / telefono | Adattatore | Esito |
|---|---|---|---|---|

Nessuna.

## Limiti noti

- Connessione singola dichiarata dal produttore: con Nido connessa l'app originale non può connettersi (H-13). Prove solo su un dispositivo di prova.
- Il firmware del cuscino è aggiornabile: un profilo vale solo per le versioni provate (H-12).

## Fonti

Consultate il 2026-12-21.

- [Libretto] [Libretto di istruzioni](https://qshino.it/wp-content/uploads/2025/01/00218-24_UNIPOLTECH_QSHINO_LIBRETTO_ISTRUZIONI_WEB.pdf): §1.2 «Specifiche tecniche», §3 «Installazione dell'App e associazione smartphone-Qshino», §8 «Dichiarazione di conformità».
- [FAQ] [FAQ di qshino.it](https://qshino.it/faq/): utenti Master e Delegati, Numeri Amici, connessione di due smartphone, associazione automatica, sostituzione della batteria, ottimizzazione energetica su Android.
- [Sito] [qshino.it](https://qshino.it/): funzionamento, avvisi sonori del cuscino, modulo di assistenza.
- [App Store, Qshino](https://apps.apple.com/it/app/qshino/id1481602827): editore UnipolTech S.p.A, versione 2.9.2 del 2026-12-15.
