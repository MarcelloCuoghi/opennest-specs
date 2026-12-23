# RFC

| RFC | Titolo | Stato | Dipende da |
|---|---|---|---|
| [RFC-001](RFC-001-safety-model.md) | Safety Model | Accepted 0.2 | — |
| [RFC-002](RFC-002-device-capability-model.md) | Device Capability Model | Accepted 0.2 | 001 |
| [RFC-003](RFC-003-observation-lifecycle.md) | Observation Lifecycle & Safety Evaluation | Accepted 0.2 | 001, 002 |
| [RFC-004](RFC-004-alarm-policy.md) | Alarm Policy & Escalation | Accepted 0.3 | 001–003 |
| [RFC-005](RFC-005-android-runtime.md) | Android Monitoring Runtime | Draft 0.2 | 001–004, 007 |
| [RFC-006](RFC-006-validation-compliance.md) | Validation & Compliance | Draft 0.2 | 001–005, 007 |
| [RFC-007](RFC-007-core-engine.md) | Core Engine & Ports | Accepted 0.2 | 001–004 |

## Processo

1. Copiare [`_template.md`](_template.md) in `RFC-NNN-slug.md` con il primo numero libero.
2. Stato `Draft` → discussione → `Accepted` / `Rejected` / `Superseded by RFC-NNN`.
3. Una RFC accettata non viene riscritta: le modifiche sostanziali passano da una nuova revisione o da una nuova RFC. Ogni RFC ha una sezione *Cronologia*.

## Prefissi degli identificativi

| Prefisso | Tipo | RFC |
|---|---|---|
| `SAF-`, `INV-` | Principi, invarianti | 001 |
| `DEV-`, `CAP-` | Requisiti, test del modello di capacità | 002 |
| `OBS-`, `OBS-T` | Requisiti, test di valutazione | 003 |
| `ALM-`, `ALM-T` | Requisiti, test di allarme | 004 |
| `AND-`, `AND-T` | Requisiti, test del runtime Android | 005 |
| `REG-`, `H-`, `VAL-` | Requisiti normativi, hazard, test di validazione | 006 |
| `ENG-`, `ENG-T` | Requisiti, test dell'engine | 007 |

Gli ID non si rinumerano mai: si deprecano.

## Questioni aperte

- Coordinamento multi-caregiver e più telefoni per dispositivo: fuori dalla serie 0.x (RFC-004 §12).
- Semantica del collegamento per sensori solo advertising (RFC-002 §14).
- Provider remoto per l'escalation ai contatti (RFC-004 §9).
- Valori reali di grazia, sincronizzazione, conferma di fine sessione, grazia di ripristino, escalation della causa locale, sosta in viaggio, presa visione ed escalation: solo dopo analisi dei rischi e misure (RFC-006 §8).
- Strategia di attivazione automatica in background: presenza CDM o servizio sempre attivo, da decidere con le misure della milestone M2 (RFC-005 §4.5).
- Sorgente del contesto di viaggio del telefono (riconoscimento dell'attività o velocità dalla posizione), permessi e latenza del passaggio a piedi: da decidere con le misure di M2 (RFC-005 §6.3, H-34).
