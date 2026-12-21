# opennest-specs

Specifiche, ricerca e documentazione di progetto di **OpenNest / Nido**: RFC, safety, validazione e schede dei dispositivi.

> Progetto sperimentale. Nessun documento di questo repo attesta conformità al D.M. 122/2019 o idoneità all'uso reale. Nido non si usa come protezione antiabbandono, né da sola né in aggiunta al dispositivo del produttore, e mai con un bambino a bordo (RFC-006 §6).

## Contenuto

| Percorso | Cosa contiene |
|---|---|
| [`docs/rfcs/`](docs/rfcs/) | RFC numerate (RFC-001…007) e processo di approvazione |
| [`docs/adr/`](docs/adr/) | Architecture Decision Records, decisioni puntuali più piccole di una RFC |
| [`docs/research/`](docs/research/) | Ricerche di mercato e studi preliminari |
| [`docs/devices/`](docs/devices/) | Una scheda per dispositivo: capacità, livello di maturità L0–L4, evidenze |
| [`docs/safety/`](docs/safety/) | Hazard register, tracciabilità normativa, gate di rilascio, incident response |
| [`docs/validation/`](docs/validation/) | Matrice di test e risultati versionati |
| `scaffolding/` | Area di lavoro AI/bozze, **non pubblicata** |
| `tools/` | Script (link check, build del sito) |

## Pubblicazione

Solo `docs/` è destinata alla pubblicazione (sito statico generato con [Zensical](https://zensical.org/), configurazione in `zensical.toml`). `scaffolding/` resta nel repo ma fuori dal sito.

## Sito

La documentazione pubblicata è su <https://marcellocuoghi.github.io/opennest-specs/>, aggiornata a ogni rilascio.

## Contribuire

Segnalazioni, idee e contributi sono benvenuti: leggi [CONTRIBUTING.md](CONTRIBUTING.md) e il [Codice di condotta](CODE_OF_CONDUCT.md). Problemi di sicurezza o che possono causare un mancato allarme: **non** aprire una issue pubblica, segui [SECURITY.md](SECURITY.md).

## Rilasci

Versioni [SemVer](https://semver.org/lang/it/) `0.x`. Il [CHANGELOG](CHANGELOG.md) è generato automaticamente dai Conventional Commits; i rilasci li decide il curatore ([RELEASING.md](RELEASING.md)).

## Licenza

[CC-BY-4.0](LICENSE): puoi riusare e adattare i contenuti citando la fonte.
