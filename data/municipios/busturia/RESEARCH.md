# Busturia: investigación de fuentes

## Tablón municipal

Fuente principal: [tablón y archivo municipal de bandos, anuncios y convocatorias](https://www.busturia.eus/es-ES/Ayuntamiento/Tablon-Anuncios/Paginas/default.aspx). El índice actual ofrece avisos de 2026 y enlaces a los archivos anuales de 2011 a 2025. Se siguieron todas las páginas numeradas, incluida la vista completa de 2014 ([Anuncios 2014](https://www.busturia.eus/es-ES/Ayuntamiento/Tablon-Anuncios/Paginas/Anuncios2014-Veatodos.aspx)).

La segunda fuente es el [tablón electrónico por categorías](https://www.busturia.eus/es-ES/Ayuntamiento/tablonanuncios/Paginas/default.aspx), que enlaza los listados del Ayuntamiento. Se recorrieron las páginas disponibles de los listados generales y de las áreas de otros anuncios, padrón, actividades municipales, presupuestos, personal y ordenanzas/urbanismo, además de las páginas de detalle de avisos. Las páginas de detalle aportan documentos firmados y otros adjuntos que no aparecen en los listados. Se excluyó el apartado «Anuncios de otras administraciones y de terceros»: aunque está en el sitio municipal, sus publicaciones no son del Ayuntamiento.

No se aplicaron filtros por tema, categoría ni fecha. La captura local del 2026-12-06 devolvió **527 avisos**, con `complete: true` y `truncated: false`: 500 registros de los archivos anuales y 27 del tablón electrónico, deduplicados por URL canónica del documento o de la publicación. El recorrido hizo 83 peticiones posteriores a los dos índices iniciales; abarcó los listados paginados y las 27 páginas individuales del tablón. El resultado quedó en `evidence/anuncios.jsonl`; el estado, en `evidence/anuncios_state.json`.

Los archivos antiguos ofrecen el título y el enlace al PDF; no muestran categoría ni expediente de forma estructurada. Hay 171 fechas explícitas en títulos de esos avisos. En el tablón electrónico los 27 registros conservan remitente, categoría original, inicio y fin de exposición y enlaces a sus adjuntos; no se publica una fecha de publicación separada. Cada página individual se consultó para incluir también sus archivos de firma. Una fecha anómala aparece literalmente en el título «BANDO (18-05-2102): Sorteo txosnas fiestas 2012»; se conserva como `fecha_mencionada: 2102-05-18` sin corregir la fuente.

La sección [Anuncios de otras administraciones y de terceros](https://www.busturia.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/Anuncios-otras.aspx) no forma parte de la captura municipal. El [Boletín Oficial de Bizkaia](https://www.bizkaia.eus/lehendakaritza/Bao_bob/2026/05/19/II-2578_cas.pdf) publica también actos de Busturia, pero es el boletín provincial general, no un tablón municipal ni un archivo dedicado; por ello queda como referencia y no como feed de captura. La plataforma independiente de contratación también queda fuera del alcance.

## Planeamiento

La sección municipal del [PGOU de Busturia](https://www.busturia.eus/es-ES/Servicios/Urbanismo/PGOU/Paginas/default.aspx) y sus páginas oficiales de documentación, diagnóstico y participación ciudadana ofrecen un inventario verificable del proceso de revisión. La extracción local produjo un registro del PGOU con **4 documentos** enlazados. Las páginas no acreditan una fecha de publicación común ni geometría vinculada, así que esos valores quedan vacíos. Por esta fuente fiable se mantiene `proyectos.enabled: true`; no se infieren fechas ni coordenadas.

No se verificó un registro público de licencias concedidas: `licencias.enabled: false`. No se encontró una programación municipal verificable: `schedule.enabled: false`. Se conserva `geocode.jitter_missing: false`.
