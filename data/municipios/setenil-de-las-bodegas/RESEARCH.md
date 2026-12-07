# Setenil de las Bodegas: fuentes y captura

Revisión/captura: 2026-12-06. Código INE `11034`; provincia Cádiz; comunidad
autónoma Andalucía.

## Anuncios

Se configuró el lector municipal porque el aviso oficial de Setenil mantiene dos
listados públicos distintos:

1. [Tablón actual de la sede electrónica](https://setenildelasbodegas.sedelectronica.es/board/)
   (Gestiona). El lector compartido responde correctamente. Capturó 15 avisos,
   todos con fecha de publicación, expediente, procedimiento y descripción; no
   se expone fecha de fin ni adjuntos en las filas revisadas.
2. [Tablón de anuncios municipal](https://www.setenildelasbodegas.es/ayuntamiento/tablon-de-anuncios),
   servido por Phoca Download. Se recorrieron las seis páginas del listado
   general (`?start=20`, `40`, `60`, `80` y `100`) y las cinco categorías
   anunciadas: [Actas](https://www.setenildelasbodegas.es/ayuntamiento/tablon-de-anuncios/6-actas-de-plenos-y-juntas-de-gobierno),
   [Presupuestos](https://www.setenildelasbodegas.es/ayuntamiento/tablon-de-anuncios/7-presupuestos),
   [Edictos](https://www.setenildelasbodegas.es/ayuntamiento/tablon-de-anuncios/10-edictos),
   [Bandos](https://www.setenildelasbodegas.es/ayuntamiento/tablon-de-anuncios/11-bandos)
   y [Ordenanzas en tramitación](https://www.setenildelasbodegas.es/ayuntamiento/tablon-de-anuncios/13-ordenanzas-y-reglamentos-en-tramitacion).
   Se leyeron 13 páginas: seis del listado general, dos de Actas, una de
   Presupuestos, dos de Edictos, una de Bandos y una de Ordenanzas. La unión
   deduplicada de esos registros contiene 184 documentos. No se filtraron
   materias; también se conservan materiales del tablón general como horarios,
   avisos y folletos. Los documentos están enlazados en los registros. En 26
   títulos el sitio incluye una fecha; se conserva como `fecha_documentada` en
   ISO, sin tratarla como fecha de publicación. Las tarjetas no proporcionan
   otros campos estructurados de fecha, expediente, procedimiento o descripción.

La captura local de `municipio.anuncios_runner.update` terminó con 199 avisos
(15 Gestiona y 184 Phoca), siete paginaciones, `status=ok` y
`truncated=true`. Los nuevos registros conservan `clase=pendiente`. La captura
se conserva en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; las
respuestas HTML revisadas están en `evidence/source_pages/`.

**Cobertura parcial confirmada en el archivo:** el listado municipal muestra
contadores de 40 Actas y 25 Edictos en sus categorías, pero las páginas públicas
completas actualmente renderizadas contienen 32 y 22 documentos,
respectivamente. Presupuestos, Bandos y Ordenanzas sí coinciden con sus
contadores (1, 4 y 10). Se capturó todo lo que exponen esas páginas y el lector
marca `truncated=true` por la diferencia de 11 documentos que anuncian los
contadores. Se deben revisar de nuevo esas dos categorías en la siguiente
captura.

La sede Gestiona antigua señala que su tablón histórico llega hasta
30-04-2024; el tablón `/board/` sí está activo y devuelve publicaciones actuales.
La Diputación ofrece un [tablón provincial genérico de edictos](https://sede.dipucadiz.es/edictos/).
Su página de búsqueda devolvió un error de sesión expirada/403 en la consulta
pública revisada y no se verificó un archivo dedicado a Setenil, por lo que no
se incorporó el flujo genérico provincial. El [BOP de Cádiz](https://www.bopcadiz.es/#start)
y la plataforma independiente de contratación tampoco son fuentes del tablón
municipal de este adaptador.

## Planeamiento / proyectos

El Ayuntamiento anunció la nueva plataforma de su PBOM y la Diputación mantiene
una [página específica del PBOM de Setenil](https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/setenil/pbom/).
Es una fuente de planeamiento municipal verificable; el adaptador incluye los
dos documentos publicados allí: Documento completo de Información y Diagnóstico
y Cartografía. No se asignan fechas porque la página de documentos no las da.
La Diputación describe el planeamiento vigente como PGOU de 2006. No se
identificó un registro público fiable de licencias concedidas.

La captura de proyectos se conserva en `evidence/proyectos.jsonl` (dos filas;
`entity_policy.status=ok`). Licencias y calendario quedan desactivados; no se
añade jitter a coordenadas faltantes.

## Evidencia local

- `evidence/source_pages/gestiona_board.html`: página del tablón actual.
- `evidence/source_pages/phoca_*.html`: las 13 páginas públicas enumeradas
  arriba, con su contenido original HTML.
- `evidence/source_pages/pbom_setenil.html`: página dedicada del PBOM.
- `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y
  `evidence/proyectos.jsonl`: salidas de las capturas locales.
