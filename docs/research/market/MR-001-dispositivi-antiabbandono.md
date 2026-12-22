# Nido / OpenNest: analisi di mercato dei dispositivi antiabbandono

**Ricerca di mercato 001 | Italia | Revisione 0.2 del 2026-12-21 | Ricerca preliminare**

> Censimento non esaustivo. Include prodotti storici, accessori e varianti; la presenza in un catalogo non prova disponibilità attuale. La compatibilità con OpenNest non è ancora dimostrata per alcun protocollo proprietario. Le dichiarazioni dei produttori non sono state verificate su dispositivi reali.

**Fonti.** Siti dei produttori e descrizioni pubblicate dai produttori sull'App Store italiano, consultati il 2026-12-21; le date delle app sono quelle dell'ultima versione pubblicata sull'App Store italiano a quella data. **[SEC]** indica una copia di un manuale o di una dichiarazione del produttore ripubblicata da terzi (cercaseggiolini.it), probabilmente in edizione 2019–2020: è una fonte secondaria da confermare su documenti ufficiali attuali. Alcune pagine ufficiali (Chicco, Foppapedretti, Bébé Confort, BeSafe) non erano consultabili da client automatico: i dati che dipendono solo da loro sono marcati «da verificare».

## 1. Categorie

- Sensori BLE a pressione o peso: rilevano un carico sulla seduta.
- Sensori BLE ad aggancio: rilevano chiusura di clip o fibbia, non la presenza fisica.
- Sensori integrati: incorporati nel seggiolino.
- Sistemi autonomi: ricevitori, portachiavi o sistemi collegati al veicolo, talvolta senza smartphone.

## 2. Catalogo iniziale

| Produttore | Modello / sistema | Tipologia | App / smartphone |
|---|---|---|---|
| Chicco (Artsana) | BebèCare Easy-Tech | Clip | Sì |
| Chicco (Artsana) | BebèCare integrato (modelli attuali da verificare; Oasys 0+ Up e Oasys i-Size BebèCare fuori produzione [SEC]) | Sensori integrati | Sì |
| Digicom (B810) | Tippy Pad | Cuscino di presenza | Sì |
| Digicom (B810) | Tippy-Fi | Ricevitore BLE per Tippy Pad | Non necessario dopo la configurazione |
| Inglesina | Ally Pad | Cuscino con sensore di peso | Sì |
| Inglesina | Ally Key | Portachiavi BLE per Ally Pad | Non necessario |
| Foppapedretti | Babyguard | Cuscino con sensore di peso | Sì |
| Maxi-Cosi | e-Safety | Cuscino | App dismessa dal 2025-01-01 |
| Bébé Confort | e-Safety | Cuscino | App ancora pubblicata (ultimo aggiornamento 2024-04-02); disponibilità da verificare |
| BeSafe | SmartPad | Cuscino a pressione BLE [SEC] | Sì (app «Anti Abandon Device», ferma al 2020) |
| BeSafe | iZi Twist M / iZi Turn M i-Size | Fibbia monitorata integrata (Holmbergs DigitalSafety) | Sì; tipo di radio da verificare |
| Peg Perego | Memo Pad | Cuscino di presenza | Sì (app ferma al 2020) |
| Peg Perego | Memo Clip | Clip con sensore di aggancio | Sì (app ferma al 2020) |
| Filo | Tata Pad | Cuscino Bluetooth (BLE da verificare) | Sì (Tata App); disponibilità da verificare |
| Beghelli | Salvalavita Baby / Baby Alert | Cuscino con sensore di peso e ricevitore | Sì; funzionamento senza app da verificare |
| UnipolTech (Gruppo Unipol) | Qshino | Cuscino con sensore di peso | Sì |
| Cybex | SensorSafe | Clip | Sì (app CYBEX) |
| Remmy | Singolo / doppio | Sistema autonomo su accendisigari, sensore cablato [SEC] | No |
| Steelmate | Baby Bell / Baby Bell Plus | Sistema autonomo su accendisigari | Messaggi opzionali via app con smartphone collegato in USB al display (Plus) [SEC] |

## 3. Schede sintetiche

### Chicco BebèCare Easy-Tech

- Clip sulle cinture; Bluetooth e app; batteria CR2032 sostituibile [SEC]; livello della batteria nell'app.
- Massimo 3 dispositivi BebèCare per account famiglia secondo il manuale [SEC]; il valore 4 riportato in precedenza è da verificare. Più smartphone sullo stesso account, uno solo connesso al dispositivo.
- Allarmi secondo la descrizione dell'app (v1.7.2, 2026-05-12): allarme 0 alla disconnessione, con 3 minuti di tempo; primo livello visivo, acustico e aptico, silenziabile entro 40 s; secondo livello con messaggi a tutti i contatti di emergenza (da 3 a 5) con posizione. 15 messaggi inclusi, pacchetti aggiuntivi in app. Le edizioni precedenti del manuale descrivono 2 livelli: il comportamento dipende dalla versione dell'app.
- Il riavvicinamento dello smartphone non chiude l'allarme [SEC].
- Con la clip chiusa l'app originale mostra «connesso – bambino seduto» [SEC]. **Per OpenNest la chiusura della clip non è prova di presenza fisica** (CAP-01).
- Prezzo ufficiale da verificare; prezzo consigliato storico €39,90 [SEC].
- Fonti: [App Store](https://apps.apple.com/it/app/chicco-beb%C3%A8care/id1424256979); [manuale [SEC]](https://www.cercaseggiolini.it/public/data/files/chicco-bebecare-easy-tech-manuale-istruzioni-cercaseggiolini.pdf); [pagina prodotto](https://www.chicco.it/prodotti/in-auto-e-a-passeggio/in-auto/accessori-viaggio/chicco-beb%C3%A8care-easy-tech-8058664124817-00079463100000.html) (non consultabile da client automatico il 2026-12-21).

### Digicom Tippy Pad e Tippy-Fi

- Tippy Pad: cuscino di presenza BLE; batteria non ricaricabile né sostituibile, durata dichiarata 4 anni con uso medio di 2 ore al giorno; fino a 4 Tippy Pad per smartphone; un solo smartphone connesso alla volta. €49,90 sullo shop ufficiale (2026-12-21).
- Tippy-Fi: BLE, funziona senza smartphone dopo la configurazione, fino a 3 Tippy Pad, CR2032 sostituibile; €24,90.
- Nessun SDK o protocollo pubblico trovato; il sito aziendale cita solo una piattaforma cloud con «Piattaforma, dati e API».
- Fonti: [FAQ Tippy Pad](https://www.tippyonboard.com/it/faq-tippy-pad/); [FAQ Tippy-Fi](https://www.tippyonboard.com/it/faq-tippy-fi/); [shop](https://shop.tippyonboard.com/prodotto/tippy-pad/); App Store: [Tippy](https://apps.apple.com/it/app/id1255422691) (B810 S.p.A., 2025-01-10), [Tippy-Fi](https://apps.apple.com/it/app/id1488892025) (2021-06-24).

### Inglesina Ally Pad e Ally Key

- Ally Pad: sensore di peso, BLE, app; batteria non sostituibile, livello visibile nell'app; progettato solo per i sistemi di ritenuta Inglesina; conto alla rovescia di 40 s prima dell'SMS; un solo smartphone connesso alla volta. €69,00, disponibile (2026-12-21).
- Ally Key: portachiavi BLE con segnale acustico e luce rossa lampeggiante; fino a 3 Ally Pad per Ally Key, ogni Ally Pad associabile a più Ally Key; CR2032 sostituibile. €31,00.
- Fonti: [Ally Pad](https://www.inglesina.com/it/products/ally-pad); [Ally Key](https://www.inglesina.com/it/products/ally-key); [manuale Ally Pad](https://www.inglesina.com/cdn/shop/files/allypad-manual.pdf); [manuale Ally Key](https://www.inglesina.com/cdn/shop/files/allykey-manual.pdf); [App Store, Inglesina Ally Pad](https://apps.apple.com/it/app/id1460114564) (2024-12-17).

### Foppapedretti Babyguard

- Sensore di peso, BLE e app; SMS dopo un conto alla rovescia di 40 s senza intervento [SEC].
- Batteria CR2430 **non sostituibile**, con kit opzionale di sostituzione del sensore; circa 2920 ore, cioè 4 anni a 2 ore al giorno [SEC]; livello nell'app; un solo smartphone connesso alla volta [SEC].
- Prezzo e disponibilità da verificare (prezzo consigliato storico €89,00 [SEC]); app ferma al 2023-10-04 ([App Store, Babyguard Foppapedretti](https://apps.apple.com/it/app/id1473006843)).
- Fonti: [manuale [SEC]](https://www.cercaseggiolini.it/public/data/files/foppapedretti-babyguard-manuale-istruzioni-cercaseggiolini.pdf); [pagina prodotto](https://www.foppapedretti.it/it/dispositivo-antiabbandono-babyguard-foppapedretti) (non consultabile da client automatico).

### UnipolTech Qshino

- Fabbricante UnipolTech S.p.A. (Gruppo Unipol); modello ALFAEVO PAD01 [libretto, §8].
- Cuscino con sensore di peso; BLE, 2400–2483,5 MHz; CR2450 non ricaricabile ma sostituibile; livello della batteria nell'app [libretto, §1.2; FAQ].
- Connessione automatica allo smartphone quando il cuscino rileva il bambino e lo smartphone è vicino [libretto, §3; FAQ].
- Un utente Master per cuscino; ogni utente, Master o Delegato, gestisce al massimo 3 Qshino; al massimo 5 Delegati per dispositivo [FAQ].
- Da 3 a 10 «Numeri Amici» ricevono un SMS dopo 15 s senza interruzione dell'allarme, con la posizione se disponibile [FAQ; sito].
- Due smartphone non possono connettersi contemporaneamente allo stesso cuscino [FAQ].
- App aggiornata al 2026-12-15 ([App Store, Qshino](https://apps.apple.com/it/app/qshino/id1481602827)).
- Fonti: [qshino.it](https://qshino.it/); [FAQ](https://qshino.it/faq/); [libretto](https://qshino.it/wp-content/uploads/2025/01/00218-24_UNIPOLTECH_QSHINO_LIBRETTO_ISTRUZIONI_WEB.pdf). Dettaglio per voce nella [scheda](../../devices/unipoltech-qshino.md).

### Cybex SensorSafe

- Clip Bluetooth (il manuale [SEC] dice «classe 2», non Low Energy: da verificare).
- Rileva clip aperta, temperatura intorno alla clip, clip chiusa oltre 2 ore, allontanamento con clip chiusa; avviso ad almeno 2 contatti con posizione.
- CR2032 sostituibile, stato della batteria inviato all'app [SEC]; un solo smartphone attivo alla volta; solo seggiolini CYBEX; ora gestito dall'app CYBEX ([App Store](https://apps.apple.com/it/app/id6474168019), Cybex GmbH, 2026-12-07). Kit neonati €59,95 (2026-12-21).
- Fonti: [pagina prodotto](https://www.cybex-online.com/it/it/sensorsafe-safety-kit.html); [manuale [SEC]](https://www.cercaseggiolini.it/public/data/files/cybex-sensorsafe-manuale-istruzioni-cercaseggiolini.pdf).

### Peg Perego Memo Pad / Memo Clip

- Pad: sensore di presenza; Clip: sensore di aggancio, solo su seggiolini i-Size Peg Perego. Compatibili solo con prodotti Peg Perego.
- Fino a 4 dispositivi per smartphone; smartphone associabili illimitati, ma il dispositivo non si collega mai a due insieme; allarme e SMS a un massimo di 3 numeri.
- CR2432 non sostituibile, durata dichiarata oltre 4 anni, livello nell'app.
- Disponibilità da verificare: app ferma al 2020-03-09 ([App Store, Memo Peg Perego](https://apps.apple.com/it/app/id1479406154)), sito dedicato non raggiungibile, prodotto assente dalla ricerca del negozio ufficiale.
- Fonti: [FAQ](https://www.pegperego.com/media/catalog/product/download/FAQ-MEMO-REV3.pdf); [dichiarazione](https://www.pegperego.com/media/catalog/product/download/MEMO-DICHIARAZIONE-REV2.pdf).

### Beghelli Salvalavita Baby

- Cuscino con sensore di peso, BLE e ricevitore Baby Alert; app, contatti e coordinate via smartphone.
- Fino a 4 cuscini; ogni cuscino associabile fino a 4 smartphone (contemporaneità non dichiarata).
- Prodotto assente dal catalogo ufficiale al 2026-12-21, ma l'app Salvalavita Baby risulta aggiornata il 2026-11-19 ([App Store](https://apps.apple.com/it/app/id1489344893)). Prezzo (€27,00 [SEC]), funzionamento senza app e comportamento con l'app rimossa dal background: da verificare.
- Fonti: [supporto](https://www.beghelli.it/it/supporto/installazione/come-configurare-salvalavita-baby); [news](https://www.beghelli.it/it/news/novit%C3%A0/salvalavita-baby-83670).

### e-Safety: caso di obsolescenza

- Maxi-Cosi comunica che l'app necessaria è dismessa dal **1° gennaio 2025**; senza app il prodotto non svolge la funzione prevista e ne sconsiglia l'acquisto, anche usato.
- L'app Bébé Confort e-Safety risulta ancora pubblicata (ultimo aggiornamento 2024-04-02, [App Store](https://apps.apple.com/it/app/id1450361756)); la disponibilità del prodotto è da verificare.
- CR2430 non ricaricabile, SMS a 3 contatti [SEC].
- Opportunità di ricerca per OpenNest, ma nessuna compatibilità o conformità è implicita.
- Fonti: [avviso Maxi-Cosi](https://www.maxi-cosi.it/c/important-notice-e-safety-smart-cushion); [manuale [SEC]](https://www.cercaseggiolini.it/public/data/files/bebe-confort-e-safety-manuale-istruzioni-cercaseggiolini.pdf).

### Altri

- **BeSafe SmartPad:** BLE, CR2430 non ricaricabile, sensori di pressione; fino a 3 dispositivi, SMS con coordinate [SEC]. App «Anti Abandon Device» (HTS BeSafe AS) ferma al 2020-10-02. Fonti: [manuale [SEC]](https://www.cercaseggiolini.it/public/data/files/besafe-smartpad-manuale-istruzioni-cercaseggiolini.pdf); [App Store](https://apps.apple.com/it/app/id1479063028).
- **BeSafe iZi Twist M / Turn M:** Holmbergs DigitalSafety avvisa se il bambino slaccia le cinture o è lasciato solo; il rilevamento si basa sulla fibbia (`RESTRAINT_CLOSURE`, non presenza); tipo di radio da verificare. App «BeSafe DigitalSafety» (Holmbergs Digital Safety AB), aggiornata al 2025-01-31. Fonti: [iZi Turn M](https://www.besafeitalia.it/prodotto/izi-turn-m-i-size/); [App Store](https://apps.apple.com/it/app/id1581942176).
- **Filo Tata Pad:** editore dell'app Filo srl; il sito dichiara un collegamento Bluetooth allo smartphone (BLE da verificare), tre livelli di allarme (il primo è una notifica sonora e visiva sullo smartphone, poi chiamata e SMS ai contatti di emergenza; dettaglio dei livelli da verificare), fino a 5 Tata Pad per smartphone e 5 contatti, condivisione con altri utenti e connessione contemporanea al Bluetooth dell'auto. Prodotto «Esaurito» sul sito, con un avviso sugli ordini fermo a gennaio 2024; app «Tata App» aggiornata al 2025-09-30. Fonti: [getmytata.com](https://getmytata.com/); [App Store](https://apps.apple.com/it/app/id1450202737).
- **Remmy:** sensore di peso cablato e unità su accendisigari 12–16 V, senza app [SEC]; il sito dice solo «in preparazione». Fonti: [manuale [SEC]](https://www.cercaseggiolini.it/public/data/files/remmy-remmy-singolo-manuale-istruzioni-cercaseggiolini.pdf); [remmy.it](https://remmy.it/).
- **Steelmate Baby Bell:** tappetino senza fili e display su accendisigari; tipo di radio non documentato; la versione Plus invia messaggi tramite un'app, con lo smartphone collegato in USB al display [SEC]. Fonte: [manuale [SEC]](https://www.cercaseggiolini.it/public/data/files/steelmate-baby-bell-manuale-istruzioni-cercaseggiolini.pdf).

## 4. Matrice di capacità preliminare

| Dispositivo | Presenza fisica | Clip / fibbia | BLE | Batteria in app | Un solo telefono connesso | Extra |
|---|---|---|---|---|---|---|
| Chicco Easy-Tech | No | Sì | Sì | Sì | Sì [SEC] | - |
| Chicco integrato | ? | ? | ? | ? | ? | - |
| Tippy Pad | Sì | No | Sì | ? | Sì | Tippy-Fi |
| Inglesina Ally Pad | Sì | No | Sì | Sì | Sì | Ally Key |
| Foppapedretti Babyguard | Sì | No | Sì | Sì [SEC] | Sì [SEC] | - |
| Qshino | Sì | No | Sì | Sì | Sì | Multiutente |
| Cybex SensorSafe | No | Sì | ? (Bluetooth) | Sì [SEC] | Sì | Temperatura, durata |
| Peg Perego Memo Pad | Sì | No | Sì | Sì | Sì | - |
| Peg Perego Memo Clip | No | Sì | Sì | Sì | Sì | - |
| Beghelli Salvalavita Baby | Sì | No | Sì | ? | ? | Ricevitore |
| BeSafe SmartPad | Sì [SEC] | No | Sì [SEC] | ? | ? | - |
| BeSafe iZi M | No | Sì | ? | ? | ? | Integrato |
| Filo Tata Pad | Sì | No | ? (Bluetooth) | ? | ? | - |
| e-Safety | Sì | No | ? | ? | ? | App Maxi-Cosi dismessa |
| Remmy | Sì [SEC] | No | No [SEC] | n/a | n/a | Autonomo |
| Steelmate Baby Bell | Sì [SEC] | No | ? | ? | n/a | Autonomo |

`?` significa non verificato, non assente. Capacità dell'app originale ≠ dati accessibili da OpenNest. «Presenza fisica» significa carico rilevato dal sensore (RFC-002 §3.1).

## 5. Implicazioni per OpenNest

- Distinguere l'osservazione di un carico dalla chiusura della clip, anche quando l'app originale le equipara.
- Separare le capacità hardware da quelle leggibili tramite adattatore.
- Non presumere BLE GATT standard: analizzare advertising, servizi, caratteristiche, autenticazione, cifratura, pairing e comportamento multi-client.
- **Connessione singola.** Quasi tutti i produttori dichiarano un solo smartphone connesso alla volta: se Nido si connette, l'app originale può non ricevere i dati e non dare l'allarme. È un rischio di sicurezza (H-13), non solo di compatibilità (RFC-005 §4.4).
- **Obsolescenza.** Diversi prodotti hanno app ferme da anni o sono usciti dal catalogo: la disponibilità va verificata prima di investire in un adattatore.
- **Ipotesi di ricerca, da non trattare come fatto:** Babyguard, Ally Pad, BeSafe SmartPad ed e-Safety dichiarano specifiche radio e ambientali identiche e lo stesso testo sulla connessione singola; Qshino ha specifiche simili. Potrebbe esistere una piattaforma comune, da verificare in `opennest-research`.
- Conservare la matrice modello/firmware/versione Android, le evidenze di test, i limiti e lo stato di validazione.
- Supportare modalità native, companion documentata e solo ricerca.

## 6. Roadmap adattatori (priorità di ricerca, non supporto garantito)

| Priorità | Target | Motivo |
|---|---|---|
| P0 | Simulatore | Test senza hardware |
| P1 | Chicco Easy-Tech | Clip a basso costo (prezzo consigliato storico €39,90 [SEC]); caso di riferimento per CAP-01 |
| P1 | Qshino | Presenza BLE, batteria sostituibile, documentazione ufficiale pubblica |
| P1 | Tippy Pad | Cuscino di presenza BLE in vendita sullo shop ufficiale |
| P2 | e-Safety | App Maxi-Cosi dismessa: recupero dell'hardware |
| P2 | Foppapedretti Babyguard | Peso e BLE; possibile piattaforma comune (ipotesi) |
| P2 | Inglesina Ally Pad | Ricevitore indipendente; possibile piattaforma comune (ipotesi) |
| P3 | Cybex SensorSafe | Temperatura e clip |
| P3 | Peg Perego Memo | Pad e clip; disponibilità incerta |
| P3 | Beghelli Salvalavita Baby | Ricevitore e BLE; fuori catalogo |

## 7. Prossimi passi

1. Verificare a mano in un browser le pagine non leggibili da client automatico (Chicco, Foppapedretti, Bébé Confort, BeSafe) e confermare su documenti ufficiali attuali i dati marcati [SEC].
2. Catalogo tecnico versionato per dispositivo in `docs/devices/`.
3. Esplorazione autorizzata con nRF Connect, log Bluetooth HCI Android, Wireshark, Android Studio e ADB, inclusa la prova di coesistenza con l'app originale (gate G0).
4. Validazione indipendente di allarmi e requisiti normativi prima di qualunque utilizzo reale.

## Fonti aggiuntive

- [Catalogo storico di configurazioni](https://www.cercaseggiolini.it/dispositivi-anti-abbandono/) [SEC]
- [BeSafe, dichiarazioni di conformità](https://www.besafe.com/en/legal/declaration-of-conformity/) (contenuto caricato solo via JavaScript, non verificato)
- Filo Tata Pad: la notizia dell'acquisizione da Traveler Innovations Ltd citata nella revisione 0.1 non è più raggiungibile; dato non verificato.

## Cronologia

| Revisione | Data | Modifiche |
|---|---|---|
| 0.1 | 2026-12 | Censimento iniziale. |
| 0.2 | 2026-12-21 | Fonti riverificate: link rotti sostituiti o marcati; correzioni (Chicco: 3 dispositivi secondo il manuale; Babyguard: batteria non sostituibile; Qshino: fabbricante UnipolTech; e-Safety separato per marchio; Tippy: 4 anni, batteria non sostituibile); fonti secondarie marcate [SEC]; colonna «un solo telefono connesso»; nuove righe BeSafe, Filo, Remmy, Steelmate; implicazione sulla connessione singola; ipotesi di piattaforma comune marcata come ipotesi. Include i rilievi della revisione indipendente: fonte per voce nella scheda Qshino; link e date dell'App Store per BeSafe, Peg Perego, Foppapedretti, Bébé Confort, CYBEX, Inglesina, Tippy, Beghelli e Tata; fonti per Filo, Remmy e Steelmate; BLE di Tata Pad declassato a «da verificare»; titolo tradotto. |
