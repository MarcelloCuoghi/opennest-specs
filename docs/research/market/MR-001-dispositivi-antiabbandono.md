# Nido / OpenNest: analisi di mercato dei dispositivi antiabbandono

**Market Research 001 | Italia | Dicembre 2026 | Ricerca preliminare**

> Censimento non esaustivo. Include prodotti storici, accessori e varianti; la presenza in un catalogo non prova disponibilità attuale. La compatibilità con OpenNest non è ancora dimostrata per alcun protocollo proprietario.

## 1. Categorie

- Sensori BLE a pressione: rilevano la presenza del bambino.
- Sensori BLE ad aggancio: rilevano chiusura di clip o cintura, non necessariamente presenza fisica.
- Sensori integrati: incorporati nel seggiolino.
- Sistemi autonomi: ricevitori, portachiavi o sistemi collegati al veicolo, talvolta senza smartphone.

## 2. Catalogo iniziale

| Produttore | Modello / sistema | Tipologia | App / smartphone |
|---|---|---|---|
| Chicco | BebèCare Easy-Tech | Clip | Sì |
| Chicco | BebèCare integrato (Oasys 0+ UP, Oasys i-Size, AroundU i-Size, Seat UP 012, Kiros i-Size Clip-On) | Sensori integrati | Sì |
| Digicom | Tippy Smart Pad | Cuscino di presenza | Sì |
| Digicom | Tippy-Fi | Ricevitore per Tippy | Non necessario |
| Inglesina | Ally Pad | Cuscino di presenza | Sì |
| Inglesina | Ally Key | Ricevitore per Ally Pad | Non necessario |
| Foppapedretti | Babyguard | Cuscino a pressione | Sì |
| Bébé Confort / Maxi-Cosi | e-Safety | Cuscino | Sì, ma app Maxi-Cosi dismessa |
| BeSafe | SmartPad | Da approfondire | Da verificare |
| BeSafe | iZi Twist M / iZi Turn M i-Size | Monitoraggio integrato BLE | Sì |
| Peg Perego | Memo Pad | Cuscino presenza | Sì |
| Peg Perego | Memo Clip | Clip aggancio | Sì |
| Filo | Tata Pad | Sensore antiabbandono | Da approfondire |
| Beghelli | Salvalavita Baby / Baby Alert | Cuscino e ricevitore | App opzionale rispetto al ricevitore |
| Unipol | Qshino | Cuscino a pressione | Sì |
| Cybex | SensorSafe | Clip intelligente | Sì |
| Remmy | Singolo / doppio | Sistema veicolo autonomo | No |
| Steelmate | Baby Bell / Baby Bell Plus | Sistema autonomo | No |

## 3. Schede sintetiche verificate

### Chicco BebèCare Easy-Tech
- Clip sulle cinture; Bluetooth e app; batteria CR2032 sostituibile; fino a 4 dispositivi; batteria visualizzata.
- Allarme iniziale, escalation dopo 3 minuti e ulteriore finestra di 40 secondi; messaggi ai contatti (15 iniziali, ulteriori pacchetti a pagamento).
- Prezzo sul sito ufficiale: €19,90, listino €39,90.
- Importante: chiusura clip ≠ prova di presenza fisica.
- Fonte: https://www.chicco.it/prodotti/in-auto-e-a-passeggio/in-auto/accessori-viaggio/chicco-beb%C3%A8care-easy-tech-8058664124817-00079463100000.html

### Digicom Tippy Pad e Tippy-Fi
- Cuscino di presenza Bluetooth; autonomia dichiarata superiore a 3 anni.
- Tippy-Fi permette una modalità senza smartphone.
- Digicom/B810 dichiara competenze BLE e API/SDK generici, non un SDK Tippy pubblico verificato.
- Fonti: https://digicom.it/en/tippy-smart-pad/ ; https://digicom.it/b810-mobility-e-iot/

### Inglesina Ally Pad e Ally Key
- Ally Pad: cuscino con sensore di peso e app; prezzo ufficiale €69, disponibilità da verificare.
- Ally Key: portachiavi BLE, allarme sonoro e luminoso, fino a 3 pad, prezzo ufficiale €31.
- Fonti: https://www.inglesina.com/it/products/ally-pad ; https://www.inglesina.com/it/products/ally-key

### Foppapedretti Babyguard
- Sensori di pressione, Bluetooth e app; SMS ai contatti dopo 40 secondi senza intervento.
- Batterie sostituibili, durata media dichiarata ~4 anni a 2 ore/giorno; €69,90 sul sito ufficiale.
- Fonte: https://www.foppapedretti.it/it/dispositivo-antiabbandono-babyguard-foppapedretti

### Unipol Qshino
- Cuscino di presenza con BLE; batteria CR2450 sostituibile; monitoraggio batteria; riconnessione automatica.
- Fino a 3 cuscini per utenza principale e 5 utenti delegati; contatti con geolocalizzazione opzionale.
- Fonti: https://qshino.it/ ; https://www.unipoltech.com/it/news/qshino-cos%C3%A8-e-come-funziona?TermStoreId=2d4937b9-5c4d-4184-aac4-dbead32b9c25&TermSetId=0b561eb8-a148-454a-b617-45845f0e920c&TermId=cecbeb8f-64d0-421a-a314-57abae1e096c

### Cybex SensorSafe
- Clip BLE; rileva clip aperta, temperatura ambiente, permanenza prolungata e allontanamento con clip chiusa.
- Manuale: avviso per clip chiusa oltre due ore; possibilità di avvisare contatti.
- Fonte: https://www.cybex-online.com/it/it/sensorsafe-safety-kit.html

### Peg Perego Memo Pad / Memo Clip
- Pad: presenza fisica; Clip: aggancio. Fino a 4 dispositivi per smartphone; allarme e SMS.
- Compatibilità dichiarata con prodotti Peg Perego specifici.
- Fonti: https://www.pegperego.com/media/catalog/product/download/FAQ-MEMO-REV3.pdf ; https://www.pegperego.com/media/catalog/product/download/MEMO-DICHIARAZIONE-REV2.pdf

### Beghelli Salvalavita Baby
- Cuscino con sensore di peso, BLE e ricevitore Baby Alert; app, contatti e coordinate via smartphone.
- Fino a 4 cuscini e 4 smartphone; €27 indicati dal produttore.
- Manuale: se l'app è rimossa dal background non vengono inviati allarmi tramite app.
- Fonte: https://www.beghelli.it/it/prodotti/prodotti-per-la-casa/salvalavita/salvalavita-baby

### Maxi-Cosi e-Safety: caso di obsolescenza
- Il produttore comunica che l'app necessaria è stata dismessa dal **1 gennaio 2025**; senza app il prodotto non svolge la funzione prevista. Ne sconsiglia l'acquisto, anche usato.
- Opportunità di ricerca per OpenNest, ma nessuna compatibilità o conformità è implicita.
- Fonte: https://www.maxi-cosi.it/c/important-notice-e-safety-smart-cushion

## 4. Matrice di capacità preliminare

| Dispositivo | Presenza fisica | Clip | BLE | Batteria in app | Extra |
|---|---|---|---|---|---|
| Chicco Easy-Tech | No | Sì | Sì | Sì | - |
| Chicco integrato | Sì | No | Sì | ? | - |
| Tippy Pad | Sì | No | Sì | ? | Tippy-Fi |
| Inglesina Ally Pad | Sì | No | Sì | ? | Ally Key |
| Foppapedretti Babyguard | Sì | No | Sì | Sì | - |
| Qshino | Sì | No | Sì | Sì | Multiutente |
| Cybex SensorSafe | No | Sì | Sì | ? | Temperatura, durata |
| Peg Perego Memo Pad | Sì | No | Sì | Sì | - |
| Peg Perego Memo Clip | No | Sì | Sì | Sì | - |
| Beghelli Salvalavita Baby | Sì | No | Sì | Sì | Ricevitore |
| BeSafe SmartPad / Tata Pad / e-Safety | Da verificare | ? | ? | ? | ? |
| Remmy / Baby Bell | Da verificare | ? | Non confermato | ? | Autonomi |

`?` significa non verificato, non assente. Capacità dell'app originale ≠ dati accessibili da OpenNest.

## 5. Implicazioni per OpenNest

- Distinguere osservazione fisica da chiusura della clip.
- Separare capacità hardware da capacità leggibili tramite adattatore.
- Non presumere BLE GATT standard: analizzare advertising, servizi, caratteristiche, autenticazione, cifratura, pairing e comportamento multi-client.
- Conservare matrice modello/firmware/versione Android, evidenze di test, limiti e stato di validazione.
- Supportare modalità native, companion documentata e unsupported/research.

## 6. Roadmap adattatori (priorità di ricerca, non supporto garantito)

| Priorità | Target | Motivo |
|---|---|---|
| P0 | Simulator | Test senza hardware |
| P1 | Chicco Easy-Tech | Clip economica e reperibile |
| P1 | Qshino | Presenza BLE e batteria |
| P1 | Tippy Pad | Sensore diffuso |
| P2 | Maxi-Cosi e-Safety | App dismessa, recupero hardware |
| P2 | Foppapedretti Babyguard | Pressione e BLE |
| P2 | Inglesina Ally Pad | Ricevitore indipendente |
| P3 | Cybex SensorSafe | Temperatura e clip |
| P3 | Peg Perego Memo | Pad e clip |
| P3 | Beghelli Salvalavita Baby | Ricevitore e BLE |

## 7. Prossimi passi

1. RFC-002 Device Capability Model.
2. Catalogo tecnico versionato per dispositivo.
3. Esplorazione autorizzata con nRF Connect, log Bluetooth HCI Android, Wireshark, Android Studio e ADB.
4. Validazione indipendente di allarmi e requisiti normativi prima di qualunque utilizzo reale.

## Fonti aggiuntive

- [Catalogo storico di 18 configurazioni](https://www.cercaseggiolini.it/dispositivi-anti-abbandono/)
- [BeSafe sistemi integrati](https://www.besafe.com/en/legal/declaration-of-conformity/)
- [Filo Tata Pad e acquisizione](https://www.business.filotrack.com/filo-srl-acquisita-da-traveler-innovations-ltd/)
