# Verifica delle affermazioni su dispositivi e mercato

**Data della verifica:** 2026-12-21
**Ambito:** MR-001, schede `docs/devices/`, esempi di RFC-002 §3.1 e §10.
**Metodo:** siti dei produttori; descrizioni pubblicate dai produttori sull'App Store italiano (iTunes Lookup API); manuali e dichiarazioni ripubblicati da cercaseggiolini.it, marcati **[SEC]** perché fonti secondarie, probabilmente edizioni 2019–2020.

## Limiti della verifica

- **Non leggibili da client automatico** (403, Incapsula, pagina di challenge, contenuto solo JavaScript): chicco.it, foppapedretti.it, bebeconfort.co.it, besafe.com, il download center Cybex.
- La copia d'archivio di chicco.it non è stata consultata: l'accesso è stato bloccato dalla policy dei permessi e non si è cercato di aggirarlo.
- Prezzi e dati di queste pagine vanno verificati **a mano in un browser** (azione per il curatore).

## Link di MR-001 0.1

| Link | Esito |
|---|---|
| chicco.it, Easy-Tech | Non verificabile (403) |
| digicom.it/en/tippy-smart-pad/ | Rotto: rimanda a /en/news/ |
| digicom.it/b810-mobility-e-iot/ | Rotto: rimanda a /azienda/ |
| unipoltech.com, news Qshino | Rotto (404) |
| beghelli.it, Salvalavita Baby | Rotto (404): il prodotto non è più nel catalogo; restano la pagina di supporto e una news |
| business.filotrack.com, acquisizione | Rotto (certificato non valido; filotrack.com risponde 500) |
| besafe.com, dichiarazione di conformità | Raggiungibile, contenuto solo JavaScript |
| Inglesina, qshino.it, Cybex, PDF Peg Perego, Maxi-Cosi, cercaseggiolini | OK |

## Esiti per dispositivo

| Dispositivo | Affermazione di MR-001 0.1 | Esito | Fatto verificato e fonte |
|---|---|---|---|
| Chicco Easy-Tech | Fino a 4 dispositivi | In conflitto | Manuale [SEC]: massimo **3** dispositivi BebèCare per account famiglia |
| Chicco Easy-Tech | Allarme iniziale, +3 min, +40 s | Confermata | App Store, v1.7.2 del 2026-05-12: allarme 0 con 3 minuti; primo livello silenziabile entro 40 s; secondo livello con messaggi ai contatti e posizione. Il manuale 2019 [SEC] descrive 2 livelli: dipende dalla versione dell'app |
| Chicco Easy-Tech | 15 messaggi, pacchetti a pagamento | Confermata | App Store: «messaggi», non necessariamente SMS |
| Chicco Easy-Tech | Prezzo €19,90, listino €39,90 | Non verificabile | Pagina ufficiale bloccata; €39,90 consigliato [SEC] |
| Chicco integrato | Elenco dei seggiolini | Non verificabile | [SEC] 2019: Oasys 0+ Up e Oasys i-Size BebèCare fuori produzione; nessuna fonte per gli altri modelli |
| Tippy Pad | Autonomia superiore a 3 anni | Parziale | FAQ ufficiale: 4 anni con 2 h/giorno, batteria non ricaricabile né sostituibile |
| Tippy-Fi | Funziona senza smartphone | Confermata | FAQ ufficiale; BLE, fino a 3 Tippy Pad, CR2032 sostituibile |
| Digicom/B810 | Competenze BLE e API/SDK generici | Parziale | La pagina aziendale cita solo «Cloud – Piattaforma, dati e API»; nessun SDK Tippy pubblico |
| Ally Pad / Ally Key | Prezzi, peso, BLE, fino a 3 pad | Confermata | Pagine prodotto e manuali Inglesina |
| Babyguard | Batterie sostituibili | **Errata** | Manuale [SEC]: CR2430 non sostituibile, kit opzionale di sostituzione del sensore |
| Babyguard | €69,90 | Non verificabile | Sito bloccato; €89,00 consigliato [SEC] |
| Qshino | Produttore «Unipol» | Parziale | Fabbricante **UnipolTech S.p.A.** (Gruppo Unipol); modello ALFAEVO PAD01 |
| Qshino | 3 cuscini e 5 delegati | Confermata, precisata | 5 delegati per dispositivo; ogni utente gestisce al massimo 3 Qshino; da 3 a 10 «Numeri Amici», SMS dopo 15 s |
| Cybex SensorSafe | Clip BLE | Parziale | Manuale [SEC]: «Bluetooth classe 2», non dice Low Energy |
| Cybex SensorSafe | Temperatura, > 2 h, allontanamento | Confermata | Pagina ufficiale e manuale [SEC] |
| Peg Perego Memo | Presenza / aggancio, 4 dispositivi, SMS | Confermata | FAQ e dichiarazione ufficiali; app ferma al 2020-03-09, sito memo.pegperego.com non raggiungibile |
| Beghelli | 4 cuscini e 4 smartphone | Confermata, precisata | Pagina di supporto: ogni cuscino fino a 4 smartphone; contemporaneità non dichiarata |
| Beghelli | €27; nota del manuale sul background; app opzionale | Non verificabile | Pagina prodotto 404, manuale non trovato |
| Maxi-Cosi e-Safety | App dismessa dal 2025-01-01 | Confermata | Avviso ufficiale Maxi-Cosi |
| Bébé Confort e-Safety | Accomunato a Maxi-Cosi | Parziale | L'app Bébé Confort e-Safety è ancora pubblicata (v2.3, 2024-04-02) |
| BeSafe SmartPad | Da approfondire | Ora documentato | App «Anti Abandon Device» (ferma al 2020); BLE, CR2430 non ricaricabile, pressione [SEC] |
| BeSafe iZi Twist M / Turn M | Monitoraggio integrato BLE | Parziale | Holmbergs DigitalSafety: rileva lo slacciamento della fibbia (`RESTRAINT_CLOSURE`); BLE non confermato |
| Filo Tata Pad | Acquisizione | Non verificabile | Fabbricante Filo Srl; sito con prodotto «Esaurito»; app aggiornata al 2025-09-30 |
| Remmy | Autonomo, senza app | Confermata [SEC] | Sensore cablato e unità su accendisigari; sito «in preparazione» |
| Steelmate Baby Bell | App: No | Parziale | Versione Plus: messaggi via app con smartphone collegato in USB al display [SEC] |

## Dati trasversali

- **Un solo smartphone connesso alla volta** è dichiarato esplicitamente per Qshino, Tippy, Ally Pad, Babyguard, Memo, SensorSafe e Chicco. Per Beghelli e Tata Pad non è dichiarato. Conseguenza: se Nido si connette, l'app originale probabilmente non può farlo (H-13, RFC-005 §4.4).
- **Chicco, manuale [SEC]:**
  - il riavvicinamento dello smartphone non chiude l'allarme (coerente con INV-009);
  - con la clip chiusa l'app originale mostra «connesso – bambino seduto», cioè equipara la clip alla presenza (CAP-01: OpenNest non lo fa);
  - più smartphone sullo stesso account, uno solo connesso: quando il primo si allontana, il secondo ancora in auto si connette.
- **Nessun produttore pubblica protocollo BLE o SDK.** La ricerca non è esaustiva.
- **Ipotesi di ricerca, non un fatto:** Babyguard, Ally Pad, BeSafe SmartPad ed e-Safety dichiarano specifiche radio e ambientali identiche e lo stesso testo sulla connessione singola; Qshino ha specifiche simili; le FAQ di Memo e Tippy sono quasi identiche. Potrebbe esistere una piattaforma comune: da verificare in `opennest-research` prima di qualunque conclusione.

## Fonti principali

- App Store: [Chicco BebèCare](https://apps.apple.com/it/app/chicco-beb%C3%A8care/id1424256979), [Qshino](https://apps.apple.com/it/app/qshino/id1481602827)
- Qshino: [sito](https://qshino.it/), [FAQ](https://qshino.it/faq/), [libretto](https://qshino.it/wp-content/uploads/2025/01/00218-24_UNIPOLTECH_QSHINO_LIBRETTO_ISTRUZIONI_WEB.pdf)
- Tippy: [FAQ Tippy Pad](https://www.tippyonboard.com/it/faq-tippy-pad/), [FAQ Tippy-Fi](https://www.tippyonboard.com/it/faq-tippy-fi/), [shop](https://shop.tippyonboard.com/prodotto/tippy-pad/)
- Inglesina: [Ally Pad](https://www.inglesina.com/it/products/ally-pad), [Ally Key](https://www.inglesina.com/it/products/ally-key), [manuale Ally Pad](https://www.inglesina.com/cdn/shop/files/allypad-manual.pdf), [manuale Ally Key](https://www.inglesina.com/cdn/shop/files/allykey-manual.pdf)
- Cybex: [SensorSafe](https://www.cybex-online.com/it/it/sensorsafe-safety-kit.html)
- Peg Perego: [FAQ Memo](https://www.pegperego.com/media/catalog/product/download/FAQ-MEMO-REV3.pdf), [dichiarazione Memo](https://www.pegperego.com/media/catalog/product/download/MEMO-DICHIARAZIONE-REV2.pdf)
- Beghelli: [supporto Salvalavita Baby](https://www.beghelli.it/it/supporto/installazione/come-configurare-salvalavita-baby), [news](https://www.beghelli.it/it/news/novit%C3%A0/salvalavita-baby-83670)
- Maxi-Cosi: [avviso e-Safety](https://www.maxi-cosi.it/c/important-notice-e-safety-smart-cushion)
- BeSafe Italia: [iZi Turn M](https://www.besafeitalia.it/prodotto/izi-turn-m-i-size/)
- Secondarie [SEC], cercaseggiolini.it: [manuale Chicco Easy-Tech](https://www.cercaseggiolini.it/public/data/files/chicco-bebecare-easy-tech-manuale-istruzioni-cercaseggiolini.pdf), [manuale Babyguard](https://www.cercaseggiolini.it/public/data/files/foppapedretti-babyguard-manuale-istruzioni-cercaseggiolini.pdf), [manuale SensorSafe](https://www.cercaseggiolini.it/public/data/files/cybex-sensorsafe-manuale-istruzioni-cercaseggiolini.pdf), [manuale BeSafe SmartPad](https://www.cercaseggiolini.it/public/data/files/besafe-smartpad-manuale-istruzioni-cercaseggiolini.pdf), [manuale e-Safety](https://www.cercaseggiolini.it/public/data/files/bebe-confort-e-safety-manuale-istruzioni-cercaseggiolini.pdf), [manuale Remmy](https://www.cercaseggiolini.it/public/data/files/remmy-remmy-singolo-manuale-istruzioni-cercaseggiolini.pdf), [manuale Baby Bell](https://www.cercaseggiolini.it/public/data/files/steelmate-baby-bell-manuale-istruzioni-cercaseggiolini.pdf), [catalogo](https://www.cercaseggiolini.it/dispositivi-anti-abbandono/)

## Effetto sulle specifiche

- MR-001 revisionata (0.2): link rotti sostituiti o marcati, fatti corretti, [SEC] distinto, colonna «un solo smartphone connesso», ipotesi di piattaforma comune come ipotesi.
- Schede: `chicco-easy-tech.md` corretta; `qshino.md` rinominata `unipoltech-qshino.md` (convenzione `produttore-modello.md`, F-40).
- RFC-002 §10: aggiunti `DEVICE_BATTERY` per la clip con temperatura e la connessione singola come punto da verificare.
- La coesistenza con l'app originale (RFC-005 §4.4, H-13) è confermata come rischio concreto.
