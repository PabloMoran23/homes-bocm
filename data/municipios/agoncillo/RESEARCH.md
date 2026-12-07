# Agoncillo — official notice and planning sources

Capture reviewed: 2026-12-06. The municipality is Agoncillo (`26002`), La Rioja.

## Notice capture

The official electronic notice board is Gestiona at [https://agoncillo.sedelectronica.es/board/](https://agoncillo.sedelectronica.es/board/). The municipal homepage links to the same official [electronic office](https://agoncillo.org/). The adapter uses the shared `municipio.gestiona_board.read_board` reader, with `anuncios.enabled: true`; it applies no subject, category, or date filters.

The live capture fetched the one exposed board page (0 “Mostrar más” clicks), returned 2 distinct notices, and reported `truncated: false` / `complete: true`:

| Title | Publication date | Procedure / original category | Description | Official record |
| --- | --- | --- | --- | --- |
| EDICTO INMATRICULACION | 2026-11-20 | Procedimiento Genérico / Anuncios | Edicto de Inmatriculación | [Preview](https://agoncillo.sedelectronica.es/preview-document/f7dbd5eb-e70f-4f9b-b7eb-a0bb196bffe4); expediente 932/2026 |
| 002-AGONCILLO | 2026-11-09 | Procedimiento Genérico / Anuncios | ELECTORES OCTUBRE 2026 | [Preview](https://agoncillo.sedelectronica.es/preview-document/341b8982-faa3-411a-9712-9451384044ad); expediente 172/2026 |

The board exposes title, expediente, procedure, category, description, publication date, and a document preview URL. It did not expose an end date or separate attachment link for these two rows. IDs are stable Gestiona IDs derived from the source host and document UUID. The complete live capture is preserved at `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The municipal [Bandos page](https://agoncillo.org/index.php/ayuntamiento/bandos) is an official exposed page, but the live page has no published bando entries or document links. It is not a second archive to union with the board. The linked [Empleo Público page](https://agoncillo.org/index.php/tramites/empleo-publico) exposes an upload/contact form, not a public list. The [Perfil del Contratante](https://agoncillo.org/index.php/tramites/perfil-del-contratante) links to the independent State procurement platform; that feed is outside this municipal-board capture. The municipal [Subvenciones page](https://agoncillo.org/index.php/tramites/subvenciones) contains programme information, forms, and BOR references, but no separate notice list/archive. The [Ordenanzas page](https://agoncillo.org/index.php/ayuntamiento/ordenanzas) links to current ordinance and regulation documents, not a publication-notice archive. These pages are recorded as useful official references and are not filtered into or substituted for the notice board.

The Gestiona board is an exposed-current-notices list; no public historical board archive was offered on the inspected board page. The general [Boletín Oficial de La Rioja](https://web.larioja.org/bor-portada/bor?q=AGONCILLO) is a provincial gazette, not a dedicated Agoncillo issue archive, so it is excluded. A separate [transparency portal](https://agoncillo.transparencialocal.gob.es/) was checked, but its TLS certificate was expired during this review; it was not verified as a notice board or a dedicated municipal publication mirror. No additional official board source was confirmed. This does not make the complete exposed Gestiona list partial.

## Planning output

The authority has a verified current planning publication at [Revisión del Plan General](https://agoncillo.org/index.php/ayuntamiento/revision-del-plan-general), with an exposed [Segunda Información Pública document archive](https://agoncillo.org/index.php/ayuntamiento/revision-del-plan-general/category/23-documentos-segunda-informacion-publica). The live archive page contains 14 downloadable files: three text/normative files, ten plan sheets (`P-1` through `P-3`, including numbered variants), and `REAJUSTE DPSNU_C.pdf`. The adapter preserves their source labels and official download URLs on one stable project record, `agoncillo-proy-452cabf425497391`.

The page says the plenary agreement was adopted on 2026-11-02 and opened a new public-information period of 20 working days from the day after publication in BOR. It gives no BOR publication date, so `fecha_publicacion` is empty; `fecha_acuerdo` is 2026-11-02. No coordinates or project geometry are published in this feed. The live project capture is preserved at `evidence/proyectos.jsonl` and contains one record with 14 document links.

The planning source is a public page and linked document archive, not a verified spatial feed; the output is retained with `publication_ready: false` and null geometry. Licences and schedule remain disabled, and missing-coordinate jitter is disabled.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_agoncillo` passes three tests. Tests cover a non-urbanism electoral-roll notice, Gestiona “Mostrar más” pagination, and extraction of the current planning record and its public archive.
