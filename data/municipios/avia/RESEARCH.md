# Avià — INE 08011

Verificación en vivo: 2026-12-06. Las lecturas fueron anónimas y de solo lectura.
El tablón oficial devolvió avisos y el parser pasó las pruebas locales.

## Tablón municipal y otras listas oficiales

- [Tauler d'anuncis de la sede electrónica de Avià](https://avia.eadministracio.cat/board) — HTTP 200. La portada municipal enlaza este tablón y la página de [transparencia de Avià](https://seu-e.cat/ca/web/avia/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) apunta al mismo destino. La tabla muestra «Mostrant: Tots» y ofrece documento, expediente, procedimiento, categoría, descripción y fecha de publicación.
- Plataforma identificada en el HTML como esPublico Gestiona/Wicket. Se utiliza `municipio.gestiona_board.read_board`; el adaptador ensancha temporalmente su selector de fila porque esta sede usa `<tr>` sin la clase de fila del formato que el lector compartido espera. El lector compartido conserva la sesión, la paginación Wicket, los IDs y la extracción. En esta lectura la página no expuso botón «Mostrar más» ni control siguiente: 1 página, 0 clics, 4 documentos, `truncated=false`.
- La web municipal expone además [Avisos](https://www.avia.cat/actualitat/avisos) y su [RSS oficial de avisos](https://www.avia.cat/rss/13). Ambos devolvieron los mismos 5 elementos. Se incorporan como unión adicional con el tablón, junto con enlace, descripción de la ficha, fecha explícita y adjuntos enlazados. La lista y el RSS no ofrecían paginación ni archivo público.
- Captura combinada: 9 filas (4 tablón + 5 avisos), 9 con fecha de publicación, 9 con categoría, 4 con expediente y procedimiento, 9 con enlace/adjunto; todos quedaron `clase: pendiente`. El estado local indica `complete: true`, 0 clics y 9 filas.

### Filas del tablón en la captura

| Fecha | Título | Expediente | Categoría | Procedimiento |
| --- | --- | --- | --- | --- |
| 2026-11-30 | Anunci de convocatòria. | 752/2026 | Anuncis | Seleccions de Personal i Provisions de Llocs de treball |
| 2026-11-24 | Anunci de licitació de les obres de millora dels Polígons Industrials al terme municipal d'Avià. | 445/2024 | Anuncis | Subvencions Sol·licitades a Una altra Administració |
| 2026-07-02 | ANUNCI_OFERTA_PUBLICA | 432/2026 | Ocupació pública | Planificació i Ordenació de Personal |
| 2026-05-19 | ANUNCI BOP APROVACIÓ DEFINITIVA | 601/2025 | Ordenances i reglaments | Aprovació o Modificació d'Ordenança Fiscal Reguladora |

Les fechas son las mostradas por el tablón. Los títulos visibles y los datos de categoría/procedimiento se conservan tal como los presenta la sede; no se reclasifican por el tema del título. El documento de licitación aparece en el procedimiento original de subvenciones, también conservado sin corregir.

### Cobertura y límites

La sede municipal y el tablón oficial enlazado desde la web pública se verificaron. El listado público actual no muestra un archivo histórico, enlace de archivo ni controles de paginación; la búsqueda del tablón no anuncia un modo de archivo. No se afirma cobertura de avisos retirados que la sede no expone públicamente. El directorio de transparencia es un acceso al mismo tablón, no una fuente de edictos independiente.

La página de avisos y el RSS amplían la captura municipal, pero son una lista informativa distinta del tablón jurídico. El RSS contenía cinco ítems y coincidía con la lista al verificarla; no se encontró archivo o paginador asociado.

Enlaces útiles: la web municipal publica un [perfil de contractant](https://contractaciopublica.gencat.cat/) y se enlaza a normativa en el portal de [Seu-e](https://seu-e.cat/ca/web/avia). El perfil de contratación es un servicio independiente y los boletines provinciales generales no se incorporan a esta captura. Se conserva cualquier anuncio de contratación publicado en el tablón municipal.

## Planeamiento municipal

Se verificó un inventario municipal utilizable, por lo que `proyectos.enabled: true`. Se consultaron las páginas oficiales [POUM](https://www.avia.cat/ajuntament/planejament-urbanistic/poum), [Modificacions del POUM](https://www.avia.cat/ajuntament/planejament-urbanistic/modificacions-del-poum) y [Modificacions en tràmit d'aprovació](https://www.avia.cat/ajuntament/planejament-urbanistic/modificacions-del-poum/modificacions-en-tramit-daprovacio), y se siguieron 7 fichas enlazadas. La extracción live escribió 7 filas a `evidence/proyectos.jsonl`:

- Normes urbanístiques.
- Regulació de piscines en sòl no urbanitzable.
- Col·locació plaques solars i millora tèrmica dels edificis.
- Sector PMU-2 «Nucli antic».
- Modificació puntual POUM — claus 8a, 8b i 8e.
- Avanç de la modificació puntual del POUM en els àmbits del sector 5c.
- Aprovació inicial del POUM en l'àmbit del PAU-8 Cal Piteu d'Avià.

La ficha PAU-8 acredita acuerdo plenario de aprobación inicial el 2026-03-30 y enlaza cuatro PDF oficiales. No se encontró geometría fiable asociada a estos registros; las coordenadas y geometrías quedan vacías y `publication_ready` es false. Las fechas `fecha_aprob` se rellenan solo cuando la ficha formula explícitamente una fecha de acuerdo/aprobación.

`licencias.enabled: false`: no se verificó un registro público de licencias concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Evidencia y validación

Las respuestas HTML/XML se guardaron en `evidence/`: tablón, tres índices de planeamiento, siete fichas de planeamiento, lista de avisos, RSS y cinco fichas individuales de avisos. También se guardaron `anuncios.jsonl`, `anuncios_state.json` y `proyectos.jsonl`.

- Captura: `municipio.anuncios_runner.update(manifest)` con `manifest._output_dir` apuntando a `evidence/`; resultado `status=ok`, 9 filas, `truncated=false`.
- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_avia` — 3 pruebas pasaron, incluida una notificación no urbanística y la lectura/deduplicación de varias páginas.
- No se usaron sesiones autenticadas ni se hicieron escrituras externas.
