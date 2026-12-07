# Los Navalucillos: research del tablón municipal

## Fuente y alcance

Fuente primaria: [Tablón de anuncios de la Sede Electrónica del Ayuntamiento de Los Navalucillos](https://losnavalucillos.sedipualba.es/tablondeanuncios/), alojado en la réplica dedicada municipal de Sedipualba. La portada municipal enlaza “Ver todos los anuncios” y la propia sede expone la lista completa, el detalle público de cada anuncio y sus documentos.

Se recorrieron las dos listas públicas que ofrece el tablón:

- [Anuncios expuestos actualmente](https://losnavalucillos.sedipualba.es/tablondeanuncios/)
- [Anuncios publicados anteriormente / certificados de publicación](https://losnavalucillos.sedipualba.es/tablondeanuncios/default.aspx?pub=false)

La lista vigente devolvió 7 registros. El archivo ofrece un filtro de año (2011–2026), así que además de la vista general se solicitaron los 16 años individualmente para no dejar registros ocultos por el filtro. Solo 2026 devolvió anuncios (27); los años 2011–2025 confirmaron “No se han encontrado anuncios”. La unión deduplicada fue de **34 anuncios**. Se consultaron 18 páginas de listado (lista vigente, archivo general y 16 vistas por año) y los detalles de los 34 anuncios; todos los detalles respondieron y ofrecieron al menos un enlace de documento. El lector devuelve `truncated=false` (sin fallos ni límites observados). La sede usa filtros por año en vez de un paginador numerado.

La [suscripción RSS oficial](https://losnavalucillos.sedipualba.es/tablondeanuncios/tablon_rss.aspx) es una alternativa de descubrimiento para anuncios recientes, no una lista histórica adicional. La lista publicada anteriormente ya extiende la lista vigente y se usa como archivo público. No se halló un espejo provincial municipal dedicado que amplíe estas listas. El BOP de Toledo general y la Plataforma de Contratación del Sector Público son servicios distintos, fuera de este tablón municipal; la sede enlaza la contratación como trámite independiente.

## Metadatos capturados

Captura en `evidence/anuncios.jsonl`; estado en `evidence/anuncios_state.json`. La ejecución local de `municipio.anuncios_runner.update` terminó con `status=ok`, 34 filas, 34 detalles, y `complete=true`. Los identificadores son estables e incorporan el ID numérico de anuncio Sedipualba. Se conservaron título, URL oficial de detalle, ID/código de anuncio, lista de origen, fechas explícitas de exposición y enlaces de adjuntos. Fechas detectadas: **2026-01-21 a 2026-12-03**; las fechas se almacenan en ISO `YYYY-MM-DD`. Cada detalle tenía adjuntos; títulos de archivo no se presentaban como texto de enlace, así que los adjuntos conservan etiqueta descriptiva genérica y URL fuente.

La interfaz pública muestra el espacio general “ANUNCIOS Y BANDOS”; no expone en los registros revisados una categoría original individual ni un procedimiento. Por eso no se infieren esos campos. La captura se marca `pendiente` para clasificación posterior. Se incluyen asuntos de cualquier tema, como anuncios de empleo, ordenanzas, cobranza y bandos.

## Planeamiento y cobertura restante

No se verificó un inventario oficial municipal fiable y estructurado de instrumentos de planeamiento ni un feed de planeamiento independiente. `proyectos.enabled=false`; la cobertura de avisos de urbanismo se limita a cualquier aviso que el Ayuntamiento publique en este tablón. `licencias.enabled=false` porque no se encontró un registro público de licencias. No se ha usado el BOP provincial general ni la contratación independiente para completar el tablón.
