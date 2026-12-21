# Validazione

- [`test-matrix.yaml`](test-matrix.yaml): scenari VAL-01…41 (RFC-006 §9), almeno uno per hazard, con precondizioni, passi, esito atteso, criterio di accettazione e test collegati.
- `results/`: un file YAML per esecuzione, di un VAL o di un AND-T, con il formato unico di [RFC-006 §10](../rfcs/RFC-006-validation-compliance.md). Nome del file: `AAAA-MM-GG-<test_id>-<adapter>-<telefono>.yaml`, in kebab-case, con il modello del telefono e mai il suo numero di serie.

Regole:

- I risultati non si simulano: `NOT_RUN` resta tale finché il test non viene eseguito e documentato.
- Solo carichi rappresentativi e manichini, mai bambini; mai su un dispositivo usato come protezione reale (H-13).
- Niente indirizzi MAC, nomi Bluetooth, numeri di serie, identificativi di associazione, posizioni o dati personali nei risultati e nelle evidenze (`privacy_checked`).
- Le catture grezze restano nel repository privato di ricerca; qui entrano solo misure e conclusioni.
