# Safety

Artefatti versionati previsti da RFC-006.

| File | Contenuto | Fonte |
|---|---|---|
| [`hazard-register.yaml`](hazard-register.yaml) | Hazard H-01…H-33: unica fonte del loro testo, con catena causale, gravità, incertezza, mitigazioni, requisiti, test, rischio residuo e stato | RFC-006 §4–5 |
| [`requirements-traceability.csv`](requirements-traceability.csv) | Requisiti normativi REG-01…13 → evidenze → gate | RFC-006 §3 |
| [`release-gates.md`](release-gates.md) | Registro dei gate G0–G4 eseguiti | RFC-006 §7 |
| [`incident-response.md`](incident-response.md) | Procedura per falsi negativi e ritiro del supporto | RFC-006 §12 |

Ogni hazard resta `OPEN` finché mitigazione e test non sono verificati. Le RFC citano gli hazard solo per ID.
