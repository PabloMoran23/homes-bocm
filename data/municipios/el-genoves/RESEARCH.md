# El Genovés (46132): official notice board research

Research and live capture performed 2026-12-06. Read-only public requests only.

## Sources checked

- Official Gestiona notice board: <https://genoves.sedelectronica.es/board/>. The page title is “Seu Electrònica Genovés - Tauler d'anuncis”. This is the municipality's authoritative public notices list and the manifest points the shared Gestiona reader directly to it.
- Official e-office home: <https://genoves.sedelectronica.es/>. It links the Tauler d'anuncis, Portal de transparència, and Perfil de contractant. The notice rows link to official per-document preview pages, which expose “Descarregar una còpia”.
- Official municipal website: <https://www.genoves.es/>. Its landing page contains general municipal news, not a dedicated official notices board or an urban-planning register. It was checked as a possible mirror and planning source, but was not added as a notice feed.
- Official transparency portal: <https://genoves.sedelectronica.es/transparency>. It is a broader document index with an “Urbanismo, obras públicas y medio ambiente” category (62 files shown on the page when checked). It does not expose a separately named, dated planning-notice inventory in the public category listing, so it was not treated as either a notice mirror or a reliable planning feed. The page snapshot is preserved as `evidence/transparency-current.html` for follow-up research.

The official notice board response contained no “Mostrar més” control, no archive/history control, and no separate pages exposed by the listing. The shared reader visited one list page and made zero pagination clicks; it reported `truncated: false`. No dedicated official municipal mirror hosted by the Diputació was found. The general BOP de València is a separate provincial gazette, and the Perfil de contractant points to the independent state procurement platform; neither is included in this municipal board capture. They may be useful for other research but do not indicate missing municipal-board coverage.

## Live capture

Ran `municipio.anuncios_runner.update` with the loaded manifest's `_output_dir` set to the supplied `evidence/` directory. Result: `status=ok`, 4 rows, 0 pagination clicks, complete, not truncated. All rows retain their source title, official preview URL, expediente, procedure, original category, description, and publication date. No end date was shown. The reader records no separate attachment URL; each notice's official preview page links to its copy/download action. The shared pipeline marked all 4 rows `pendiente` for later classification.

| Source notice | Published | Original category | Procedure | Expediente |
| --- | --- | --- | --- | --- |
| [DECRET 2026-1685 [RA aprovació Pla GeneRHa2030]](https://genoves.sedelectronica.es/preview-document/6141d4a4-b6ac-4001-a93d-dc98485f1e88) | 2026-12-03 | Ocupació pública | Planificació i Ordenació de Personal | 2587/2026 |
| [03. Anunci de consulta pública prèvia.](https://genoves.sedelectronica.es/preview-document/2f1f54ec-8340-4e3c-9970-9ebfe763b508) | 2026-11-23 | Ordenances i reglaments | Disposicions Normatives | 2289/2026 |
| [Anunci Bases concurs decoració nadalenca 2026](https://genoves.sedelectronica.es/preview-document/b82152a5-3713-4ff7-a4a8-795ae24eda22) | 2026-11-19 | Anuncis | Foment de l'Activitat Econòmica | 2700/2026 |
| [Llista definitiva candidats a Jurats per al bienni 2025-2026](https://genoves.sedelectronica.es/preview-document/cff75c25-5cb4-4f99-8ad9-cd671cad6943) | 2025-01-15 | Anuncis | Certificats o Informes | 1742/2024 |

Capture evidence is in `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and the saved public list response `evidence/board-current.html`.

## Planning and other coverage

No reliable standalone public planning feed or project inventory was verified. The transparency portal's broad urbanism/works/environment file category and the municipal landing page's news items about works and funded activities do not identify a complete, stable planning-notice inventory, so `proyectos.enabled` remains false. The e-office notice board itself contains all currently exposed notices and is captured independently of the planning pipeline; it is not used to infer a project feed. No public licensing register was verified; `licencias.enabled` is false. No municipal schedule feed was verified; `schedule.enabled` is false. Missing coordinates remain unjittered.

This capture covers every notice exposed by the official board at capture time. The board offered no public archive control, so expired or otherwise removed historical notices are not available through the observed list; no completeness claim is made for notices no longer exposed by the municipality.
