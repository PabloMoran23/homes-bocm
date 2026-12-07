# Arguedas — fuentes municipales

## Tablón de anuncios

Fuente oficial principal: [Sede Electrónica de Arguedas](https://sedeelectronica.arguedas.es/), plataforma Sedipualb@.

- [Tablón municipal](https://sedeelectronica.arguedas.es/tablondeanuncios/default.aspx): lista los anuncios vigentes, con fecha de exposición y enlace a su ficha.
- [Archivo de anuncios retirados](https://sedeelectronica.arguedas.es/tablondeanuncios/default.aspx?pub=false): ofrece el histórico público paginado y un selector de años.
- [RSS oficial](https://sedeelectronica.arguedas.es/tablondeanuncios/tablon_rss.aspx): publica los 20 anuncios más recientes; se une con las listas por ID.
- Las fichas individuales exponen el código de anuncio, sello de tiempo y documentos adjuntos. El adaptador conserva enlaces a esos documentos y descarga las páginas de ficha como evidencia local.
- El menú de la sede enlaza «Anuncios publicados», «Suscripción RSS» y «Obtener certificados de publicación». El enlace municipal actual `/anuncios/` devuelve 404, pero «Ver todos los anuncios» desde la sede y el menú de tablón llevan a las fuentes funcionales indicadas arriba.

### Captura verificada

Ejecución de `municipio.anuncios_runner.update` el 2026-12-06, con `manifest._output_dir` dirigido a `evidence/`:

- 351 anuncios únicos: 26 de la lista vigente y 325 del archivo sin filtro; el RSS aportó 20 registros ya incluidos en la unión.
- Se recorrieron 1 página vigente, las 11 páginas del archivo general, el RSS y las 351 fichas individuales.
- También se verificaron los 16 valores del selector de año (2011–2026): 25 respuestas de lista en total; 2023–2026 ocupan 13 páginas y coinciden con 325 anuncios de archivo, y 2011–2022 muestran el estado oficial vacío. Se unieron todas las páginas y se eliminaron duplicados por el ID oficial.
- Total de respuestas de páginas conservadas: 389 (listas por 37 respuestas, RSS por 1 y fichas por 351). La paginación del lector registró 35 operaciones de navegación. El estado de captura quedó `complete: true`, `truncated: false`, `rows: 351`.
- Los 351 anuncios tienen fecha de publicación/exposición y fecha de fin documentadas, código de anuncio, sello de tiempo y al menos un enlace de adjunto. Las fechas publicadas abarcan 2023-02-28 a 2026-12-02. El ID estable es `arguedas-sedipualba-<código>`.
- La web de la sede ofrece filtros de área («Acuerdos y resoluciones municipales», «Bando», «Convocatorias y concursos», «Edictos», «Empleo público», «Otras AAPP – Gobierno de Navarra», «Otras AAPP – Otros» y «Otros anuncios»), pero no asigna un área a cada fila o ficha pública. Por ello no se inventa una categoría por título. Tampoco se exponen procedimiento ni descripción separada del documento adjunto.
- Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/arguedas_source_pages/` (HTML de listados y fichas, y XML RSS).
- Cobertura completa de las listas públicas accesibles. No se incluyen el [Boletín Oficial de Navarra](https://bon.navarra.es/) general ni los portales independientes de contratación: son feeds separados, no espejos dedicados del tablón municipal.

## Planeamiento y proyectos

- La [página municipal de transparencia de urbanismo](https://www.arguedas.es/general/transparencia/urbanismo-obras-publicas-y-medioambiente/) enumera obligaciones y temas, pero no enlaza un inventario municipal vigente de expedientes o proyectos.
- La [página del Plan Urbanístico Municipal](https://www.arguedas.es/plan-urbanistico-municipal-de-arguedas/) relata el proceso de aprobación inicial de 2016 y enlaza un resumen, no un feed actual de proyectos.
- Como no se verificó un feed municipal fiable para proyectos/planeamiento, `proyectos.enabled` queda en `false`. Las publicaciones de planeamiento que aparecen en el tablón sí se conservan dentro de la captura general de anuncios.
- No se verificó un registro público de licencias municipales; `licencias.enabled` queda en `false`. `schedule.enabled` y `geocode.jitter_missing` quedan en `false`.
