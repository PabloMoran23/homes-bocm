# Bonrepòs i Mirambell — INE 46074

Verificación y captura en vivo: 2026-12-07.

## Tablón municipal

- [Seu Electrònica municipal](https://bonreposimirambell.sedelectronica.es/info.0) enlaza el **Tauler d'anuncis** y lo presenta en la portada como «Més publicacions».
- [Tauler oficial de anuncios](https://bonreposimirambell.sedelectronica.es/board/) es la lista oficial dedicada. La página recibida por HTTP 200 identifica «Seu Electrònica Bonrepòs i Mirambell - Tauler d'anuncis» y el autor eSPublico Gestiona. Se configura `anuncios.enabled: true`; usa el lector compartido `municipio.gestiona_board` y su paginación Wicket, sin filtros por asunto, categoría o fecha.
- La captura recorrió **1 página**, obtuvo **6 anuncios** y no encontró control «Més publicacions». El lector devolvió `truncated: false` y el estado local `complete: true`.
- Categorías originales: Ordenances i reglaments (4), Òrgans de govern (1), Anuncis (1). Procedimientos originales: Disposicions Normatives (4), Convocatòria de El ple (1), Certificats o Volants del Padró d'Habitants (1).
- Todos los 6 registros tienen `fecha_publicacion` explícita, entre 2025-01-15 y 2026-12-04. La fuente no mostró fechas de fin. Hay expedientes, descripciones y enlaces `preview-document` en cada fila; los registros conservan esos campos y URL. La portada incluye, entre otros, el acta plenaria «ACTA DEL PLE 2026-0007 [ACTA 261102]» (2026-12-04), por lo que la captura incluye avisos no urbanísticos.
- El HTML de la lista enlaza a la portada y no ofrece filtro ni archivo histórico visible. El tablón Gestiona expone los anuncios publicados/en exposición en su lista actual; no se ha hallado una lista municipal oficial de anuncios retirados. La ausencia de una hemeroteca accesible es una limitación histórica, no una omisión de categorías o páginas visibles.
- [BOP de València](https://bop.dival.es/bop) es un boletín provincial general, no un espejo o archivo dedicado exclusivamente a este municipio, por lo que no se incorpora al conjunto municipal. La sede lo enlaza como recurso externo.

## Planeamiento y otros flujos

- `proyectos.enabled: false`: no se verificó un inventario municipal vivo de expedientes de proyectos/planeamiento con documentos individualizados. El catálogo autonómico de [clasificación urbanística](https://dadesobertes.gva.es/es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-clasificacion-urbanistica) y el de [zonificación urbanística](https://dadesobertes.gva.es/es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-zonificacion-urbanistica) son capas cartográficas del planeamiento aprobado, no un feed municipal de proyectos publicados con expedientes y fechas; no se convierten sus polígonos en proyectos. El buscador de planificación de VAERSA [muestra una ficha municipal para Bonrepòs i Mirambell](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/350), pero su servidor no respondió dentro del timeout verificado y no se pudo confirmar un feed de expedientes; no se usa como fuente de captura.
- `licencias.enabled: false`: no se verificó un registro público municipal de licencias concedidas.
- `schedule.enabled: false`; `geocode.jitter_missing: false`.

## Evidencia y validación

- La captura local solicitada se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. `evidence/anuncios.jsonl` contiene las 6 filas y `evidence/anuncios_state.json` registra URL, estado completo, páginas/clics y número de filas. `evidence/source-page-01.html` conserva el HTML oficial recibido.
- `python -m unittest municipio.test_bonrepos_i_mirambell`: 2 pruebas pasan. Comprueban un aviso no urbanístico con categoría/fecha originales y que el lector compartido recoja un aviso en una segunda página Wicket sin marcar el tablón completo como truncado.
