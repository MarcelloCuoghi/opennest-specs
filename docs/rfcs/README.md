# RFC

| RFC | Titolo | Stato | Dipende da |
|---|---|---|---|
| [RFC-001](RFC-001-safety-model.md) | Safety Model | Draft 0.1 | — |
| [RFC-002](RFC-002-device-capability-model.md) | Device Capability Model | Draft 0.1 | 001 |
| [RFC-003](RFC-003-observation-lifecycle.md) | Observation Lifecycle & Safety Evaluation | Draft 0.1 | 001, 002 |
| [RFC-004](RFC-004-alarm-policy.md) | Alarm Policy & Escalation | Draft 0.1 | 001–003 |
| [RFC-005](RFC-005-android-runtime.md) | Android Monitoring Runtime | Draft 0.1 | 001–004 |
| [RFC-006](RFC-006-validation-compliance.md) | Validation & Compliance | Draft 0.1 | 001–005 |

## Processo

1. Copiare [`_template.md`](_template.md) in `RFC-NNN-slug.md` con il primo numero libero.
2. Stato `Draft` → discussione → `Accepted` / `Rejected` / `Superseded by RFC-NNN`.
3. Una RFC accettata non viene riscritta: le modifiche sostanziali passano da una nuova revisione o una nuova RFC.

## Questioni aperte già individuate

- Coordinamento multi-caregiver e ownership BLE (RFC-002 §14, RFC-004 §12).
- Policy di freschezza per sensori event-driven (RFC-003 §4).
- Provider remoto per escalation ai contatti (RFC-004 §9).
