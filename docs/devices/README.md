# Dispositivi

Una scheda per dispositivo, da [`_template.md`](_template.md). Livelli di maturità da RFC-006 §6, con i valori di `MaturityLevel` (RFC-002 §4).

| Livello | `MaturityLevel` | Uso consentito |
|---|---|---|
| L0 | `L0_RESEARCH` | Documentazione |
| L1 | `L1_PROTOCOL_EXPERIMENTAL` | Banco di prova, senza bambini |
| L2 | `L2_FUNCTIONAL_LAB` | Banco di prova, senza bambini |
| L3 | `L3_SYSTEM_VALIDATED` | Solo nell'ambito validato |
| L4 | `L4_RELEASE_APPROVED` | Distribuzione nei limiti dichiarati |

`SIMULATED` non è un livello di maturità: indica il simulatore (RFC-002 §4) e non vale mai come L3. Nessuna prova con bambini, a nessun livello del progetto (RFC-006 §6); mai prove su un dispositivo usato come protezione reale (H-13).

Ogni fatto di una scheda ha la sua fonte, oppure è marcato «da verificare». La sezione «Semantica e trasporto» raccoglie i valori da provare al gate G0 (RFC-006 §7).

## Catalogo

| Dispositivo | Tipo | Priorità (MR-001 §6) | Livello |
|---|---|---|---|
| Simulatore | Software | P0 | `SIMULATED` |
| [Chicco BebèCare Easy-Tech](chicco-easy-tech.md) | Clip | P1 | L0 |
| [UnipolTech Qshino](unipoltech-qshino.md) | Cuscino con sensore di peso | P1 | L0 |
| Digicom Tippy Pad | Cuscino di presenza | P1 | scheda da creare |

Primo dispositivo per il gate G0: UnipolTech Qshino (decisione del curatore, 2026-12-22).

Gli altri dispositivi di MR-001 si aggiungono quando parte la ricerca. Nome del file: `produttore-modello.md`.
