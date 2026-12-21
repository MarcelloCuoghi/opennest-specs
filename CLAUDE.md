# Istruzioni per agenti AI: opennest-specs

Repo di sola documentazione. Vale anche il `CLAUDE.md` del workspace (cartella superiore).

- Bozze e analisi in `scaffolding/`; in `docs/` solo testo pronto da pubblicare.
- Le RFC approvate non si riscrivono: si emette una nuova revisione (campo **Stato** e sezione *Cronologia*) o una nuova RFC che la sostituisce.
- ID stabili: principi e invarianti (`SAF-`, `INV-`), requisiti (`DEV-`, `OBS-`, `ALM-`, `ENG-`, `AND-`, `REG-`), hazard (`H-`), test (`CAP-`, `OBS-T`, `ALM-T`, `ENG-T`, `AND-T`, `VAL-`). Tabella in `docs/rfcs/README.md`. Non rinumerare mai; deprecare.
- Nomi file: `RFC-NNN-slug.md`, `ADR-NNNN-slug.md`, `MR-NNN-slug.md`, schede dispositivo `produttore-modello.md` in kebab-case.
- Ogni affermazione su un dispositivo deve avere una fonte o un'evidenza di test; altrimenti va marcata come da verificare.
- I risultati di test in `docs/validation/results/` non si inventano: `NOT_RUN` finché non eseguiti (RFC-006 §10).

## Git

- Mai commit su `master`: crea un branch `<tipo>/<n-issue>-<slug>` (vedi `CONTRIBUTING.md`).
- Messaggi in Conventional Commits; un commit = una modifica coerente.
- Non fare push, merge su `master`, tag o release senza richiesta esplicita del curatore.
- Non modificare `CHANGELOG.md` a mano: lo genera release-please.
