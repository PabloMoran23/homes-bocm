# Maceda municipal source research

## Notice sources

The municipal website links its electronic office at <https://www.concellodemaceda.org/> and its e-sede identifies itself as “Sede Electrónica de Maceda”. The official board is:

- <https://concellodemaceda.sedelectronica.gal/board/> — public Gestiona “Taboleiro de anuncios”. The shared Wicket reader loaded the board and found four records on its initial page; there was no “Mostrar máis” control, so 0 additional pages were requested. The board capture was complete (`truncated: false`).
- <https://www.concellodemaceda.org/> — the homepage has a “TABOLEIRO DE ANUNCIOS” heading with no entries in that section in the captured HTML. It separately publishes an explicit “BANDO municipal” card for “LIMPEZA DE FINCAS PARA A PREVENCIÓN E DEFENSA CONTRA OS INCENDIOS FORESTAIS.” This official publication is included in the union, with its linked municipal biomass-plans page. No publication date or expediente is stated on the card.

The live capture on 2026-12-06 returned five unique notices, all marked `pendiente` for subsequent classification:

| Source title | Date explicitly shown | Original category | Original procedure | File / expediente |
| --- | --- | --- | --- | --- |
| ANUNCIO RESOLUCIÓN ALCALDÍA APROBACIÓN BOLSA DE EMPREGO GES MACEDA | 2026-11-06 | Emprego Público | Seleccións de Persoal e Provisións | 1092/2026 |
| COMUNICACIÓN HORARIO INVERNO PUNTOS LIMPOS | 2026-10-05 | Anuncios | Convenios | 709/2024 |
| LISTA DEFINITIVA CANDIDATOS A XURADO 2025-2026 | 2025-01-01 | Anuncios | Acceso á Información Pública | 1179/2024 |
| ACTA PLENO CONSTITUCIÓN CORPORACIÓN 17 XUÑO 2023 | 2023-07-05 | Órganos de goberno | Convocatoria de O Pleno | PLN/2023/4 |
| LIMPEZA DE FINCAS PARA A PREVENCIÓN E DEFENSA CONTRA OS INCENDIOS FORESTAIS. | Not stated | BANDO municipal | Not stated | Not stated |

The four board records have stable Gestiona IDs and public preview-document URLs. The municipal bando links to <https://www.concellodemaceda.org/faixasbiomasa.html>. The official website’s homepage and its Urbanismo page were inspected; the latter says the planning inventory is on SIOTUGA. These pages are not additional notice archives. No separate municipal issue archive was exposed from the reviewed official pages. The general BOP de Ourense and independent procurement service are not municipal-board mirrors and are outside this capture; the e-sede has its own “Perfil de contratante” navigation link for that separate service.

## Planning and licences

The municipality’s Urbanismo page, <https://www.concellodemaceda.org/urbanismo.html>, links the Maceda municipal inventory in the Xunta’s SIOTUGA: <https://siotuga.xunta.gal/siotuga/inventario.php?idconcello=32043&inv=1>. The live SIOTUGA response on 2026-12-06 returned HTTP 200 but showed only the municipality selector; it did not expose a Maceda plan record in the queried inventory response. The older `www.planeamentourbanistico.xunta.es` host linked from the municipal page had a TLS hostname mismatch during direct verification and redirected via the same published inventory URL to SIOTUGA. Given the absence of a verifiable record list or document set, `proyectos.enabled` is false. The authority’s SIOTUGA link is useful for manual access and should be rechecked if its public inventory interface begins returning records.

No public register of granted licences was verified; `licencias.enabled` is false. No schedule feed was verified, so `schedule.enabled` is false. The required missing-geocode jitter remains disabled.

## Pages visited and evidence

The local evidence capture saved the four checked HTML responses under `evidence/sources/`: the Gestiona board, municipal homepage, municipal Urbanismo page, and SIOTUGA Maceda inventory. The requested live `municipio.anuncios_runner.update` capture wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. It visited the board’s initial page (`clicks: 0`) and the municipal homepage (`1` supplemental page); both succeeded. The final state reports 5 rows and `complete: true`. No dates were added to the bando because its source page gives none.
