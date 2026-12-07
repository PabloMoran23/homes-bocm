# Investigación municipal: Bera

## Fuentes de avisos oficiales

- **Tablón electrónico oficial de Bera (Sedipualba):** <https://sedeelectronica.bera.eus/tablondeanuncios/>. La página de inicio de la sede enlaza a «Ver todos los anuncios» y el sitio municipal lo presenta como su tablón electrónico. La ficha de cada anuncio expone su código, sello de publicación y documentos adjuntos.
- **Histórico público del mismo tablón:** <https://sedeelectronica.bera.eus/tablondeanuncios/default.aspx?pub=false>. El título de esa página indica que es el histórico; permite seleccionar «Urtero» (todos los años), «Arlo guztiak» (todas las áreas) y páginas consecutivas. Se recorrieron todas las opciones sin filtros de año o área.
- **RSS oficial:** <https://sedeelectronica.bera.eus/tablondeanuncios/tablon_rss.aspx>. Devolvió 20 entradas, todas también presentes en la captura principal; no añade avisos distintos.
- **Página municipal informativa:** <https://bera.eus/es/actualidad/tablon/>. Explica el tablón y enlaza al listado anterior, sin publicar una lista independiente.

La lectura en vivo del 7 de diciembre de 2026 recorrió 2 páginas del tablón vigente (31 avisos) y 43 páginas del histórico (1.271 avisos). La unión deduplicada contiene **1.302 avisos**, con `truncated=false` y `complete=true`; no hubo páginas fallidas. El rango de fechas de publicación explícitas de esos registros es **2023-05-08 a 2026-12-01** y el de fin de exposición **2023-05-11 a 2029-09-21**. El RSS se conservó junto con las 45 páginas HTML listadas en `evidence/source-pages/`; la salida JSONL y el estado de la captura están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Se guardaron todos los registros, sin filtrar por materia, categoría ni fecha. La captura incluye, entre otros, empleo (concurso-oposición de personal de limpieza), avisos presupuestarios y tributarios, convocatorias y actas, edictos, contratos menores, bandos y participación urbanística. Cada fila incluye título, código estable, enlace de detalle, fecha de inicio y fin indicadas por el tablón y adjuntos que expone la ficha. La ficha aporta sello horario de publicación; se conserva como fecha ISO sin inventar hora. El listado y las fichas no asignan a cada aviso una categoría, expediente, procedimiento ni descripción estructurados, por lo que esos campos no se inventan. El nombre original del aviso y los títulos originales de sus archivos se conservan. La captura usa `clase: pendiente` para que la clasificación posterior se realice en el pipeline común.

El archivo del tablón cubre el material que Sedipualba ofrece en su histórico sin restricciones de acceso. Aunque el selector muestra años desde 2011, en las páginas devueltas por el listado sin filtro la fecha de publicación más antigua encontrada es 2023-05-08. La captura no atribuye avisos adicionales a los años anteriores sin registros devueltos.

## Planeamiento / salida normal de proyectos

- **Sistema de Información Urbanística de Navarra (SIUN):** <https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumentos>. Es el buscador oficial del Gobierno de Navarra; admite consulta de instrumentos por municipio y expone listado paginado, fichas, tramitación y documentos. La propia web municipal de urbanismo enlaza al SIUN para el Plan Municipal: <https://bera.eus/es/ayuntamiento/urbanismo/>.
- **Plan municipal en la web de Bera:** <https://bera.eus/es/plan-municipal-de-bera/>. Es una página de referencia que enlaza al SIUN, no un inventario de expedientes separado.

Se activó `proyectos.enabled=true` porque SIUN ofrece un feed consultable y verificable específico por municipio. Se recorrieron sus dos páginas de resultados y se capturaron **185 instrumentos asociados a Bera**, con 327 documentos SIUN y 455 trámites/fases disponibles. La salida de prueba está en `evidence/proyectos.jsonl`. El rango de aprobación definitiva explícita es **1976-12-24 a 2026-07-17**. 114 instrumentos no tienen documentos técnicos listados en su ficha; se mantienen en el inventario porque sí constan en el feed. No se asigna geometría ni `publication_ready`.

## Enlaces útiles fuera del alcance del tablón municipal

- **Boletín Oficial de Navarra (BON):** <https://bon.navarra.es/es/inicio>. Es el boletín general de Navarra, no un tablón municipal dedicado. La página municipal de urbanismo enlaza a un anuncio individual del BON sobre una modificación de ordenanza (<https://bon.navarra.es/es/anuncio/-/texto/2021/233/14>), pero no se incorporó el BON general como otra fuente de anuncios.
- **Portal de Contratación de Navarra:** <https://portalcontratacion.navarra.es/>. La sede lo enlaza como servicio de contratación general; no es un espejo dedicado del tablón municipal. El anuncio de contrato menor publicado en el tablón de Bera sí está incluido desde su propia ficha.

## Configuración y validación

- INE: `31250`; provincia: Navarra; comunidad autónoma: Navarra.
- Plataforma de anuncios: lector propio `municipio.adapters.bera:BeraAyuntamientoAdapter`; la URL oficial está fijada en `anuncios.board_url`.
- `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`.
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_bera` (4 pruebas, correctas). Cubren un aviso de empleo no urbanístico, recorrido de dos páginas con deduplicación, enlaces de documentos y metadatos de SIUN.
