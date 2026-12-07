# Arbizu: fuentes y captura

## Anuncios oficiales

Fuente principal: [tablón de anuncios de la sede electrónica de Arbizu](https://arbizu.egoitzaelektronikoa.eus/board/), publicado también desde la [portada de la sede](https://arbizu.egoitzaelektronikoa.eus/info.0). La sede identifica el proveedor como esPublico Gestiona. El manifest fija esta URL y `anuncios.enabled: true`; `anuncios_runner.update` usa el lector Gestiona compartido.

En la lectura pública del 6 de diciembre de 2026 se visitó una página del tablón y se obtuvieron 8 avisos; no apareció control «mostrar más», paginador ni enlace a un archivo histórico. Resultado: `clicks=0`, `truncated=false`, `complete=true`. La salida local está preservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, junto con el HTML de la página en `evidence/source_board.html`. La prueba del lector incluye una respuesta simulada de dos páginas porque la lectura real actual no ofrece una segunda página.

Los 8 avisos se conservaron sin filtrar: 4 con categoría original `Aurrekontuak`, 2 `Iragarkiak`, 1 `Hirigintza` y 1 `Laguntzak eta Diru-Laguntzak`. Las fechas de publicación que constan en origen son 2026-03-10, 2026-05-12, 2026-10-21, 2026-11-23 (dos avisos), 2026-11-24 y 2026-12-02. El lector conserva título, expediente, procedimiento, categoría, descripción, fecha y URL oficial del documento; no había fechas de fin indicadas. Los enlaces de cada aviso llevan a su vista previa pública, donde se puede abrir o descargar el documento. Todos los registros nuevos quedan `pendiente` para clasificación posterior.

La sede enlaza además su [portal de transparencia](https://arbizu.egoitzaelektronikoa.eus/transparency), que agrupa documentos de transparencia por materias y ofrece «mostrar más». Se revisó esa página; es el catálogo general de transparencia, no un segundo tablón ni un archivo de avisos, por lo que no se mezcló con la captura de anuncios. El sitio municipal [arbizu.eus](https://www.arbizu.eus/) no expone otra lista de anuncios o archivo de tablón; su página pública de noticias consultada no mostraba entradas.

El [Boletín Oficial de Navarra](https://bon.navarra.es/es/) publica un boletín general con anuncios de múltiples entidades y permite búsquedas por entidad remitente. También contiene un índice general de anuncios locales. Conforme al alcance de esta captura, ese boletín general no se incorpora como feed municipal; no se encontró un archivo de ediciones dedicado exclusivamente a Arbizu. La sede enlaza por separado el [Portal de Contratación de Navarra](https://www.navarra.es/home_es/Servicios/PortalContratacion/), que no es el tablón municipal y queda fuera de esta captura. No se considera que la omisión de esas fuentes generales deje incompleto el tablón municipal.

## Planeamiento y proyectos

La página municipal [HAPO de Arbizu](https://www.arbizu.eus/eu/orria/hiri-antolamendurako-plan-orokorra-hapo) describe el Plan General y publica tres documentos: el HAPO/PGOU, los planos y el estudio ambiental. Se capturó un registro de inventario documental con enlaces oficiales en `evidence/proyectos.jsonl`; no se infieren fechas, geometría ni coordenadas. El HTML fuente está preservado en `evidence/source_hapo.html`.

No se verificó un registro municipal de licencias concedidas ni un calendario oficial de ejecución. Por eso `licencias.enabled` y `schedule.enabled` están desactivados, mientras que el feed documental de planeamiento sí está habilitado. `geocode.jitter_missing` queda desactivado.

## Evidencia y validación

Páginas consultadas y preservadas localmente: tablón Gestiona (8 avisos), portal de transparencia (catálogo documental), página municipal HAPO (3 documentos enlazados). También se abrió una vista previa de aviso para confirmar que enlaza al documento. `evidence/` contiene las respuestas HTML públicas y las salidas JSONL/estado de la captura. No se detectaron fallos de página, topes, bucles ni restricciones de acceso.

Prueba determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_arbizu` (3 pruebas correctas). Comprueba el inventario HAPO, que los anuncios no urbanísticos se conservan y que el lector compartido sigue la paginación cuando una fuente ofrece varias páginas.
