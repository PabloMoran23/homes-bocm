# Fortuna: cobertura e investigación

## Tablón municipal

Fuente principal: [Tablón de Edictos de la Sede Electrónica del Ayuntamiento de Fortuna](https://sede.fortuna.regiondemurcia.es/web/tablonEdictos.do?entidad=30020&idioma=1&opcion=0). Es un tablón municipal de la plataforma Expert@, no Gestiona. Se leyó la página pública, y se envió el formulario oficial sin filtros de texto, tipo ni procedencia, con un intervalo de fechas amplio para consultar el rango público completo. La respuesta incrusta todos los resultados en `listaJS`; no presenta enlaces de página siguiente ni controles de paginación.

Captura en vivo del 2026-12-07:

- 1 página de entrada y 1 respuesta de búsqueda; 0 clics/páginas adicionales.
- 2 avisos recibidos, sin duplicados; estado `complete: true`, `truncated: false`.
- Los dos avisos ofrecen fecha de publicación y retirada, referencia, expediente, descripción y procedencia. La fuente dejó vacíos tipo y categoría en ambas filas.
- Aviso de empleo: «Listado provisional de admitidos y excluidos en el proceso selectivo de cinco plazas de agente de Policía Local», publicado 2026-12-01, retirada 2027-01-21, expediente 866/2026, órgano Alcaldía; adjunta Publicación y Resolución.
- Aviso económico: «Publicación de documentos del expediente Inicio expediente de oficio: Plan Económico- Financiero 2025/ 2026 1832/2025», publicado 2025-10-21, retirada 2027-01-01, expediente 1832/2025, procedencia Intervención; adjunta Publicación y Propuesta PEF 2025 2026.
- Los cuatro enlaces de documentos respondieron HTTP 200 y entregaron PDF. Los enlaces absolutos están guardados por aviso en `anuncios.jsonl`.

Evidencia conservada en `evidence/`: `fortuna_board_landing.html`, `fortuna_board_full_search.html`, `anuncios.jsonl`, `anuncios_state.json` y los cuatro PDF enlazados (`fortuna_doc_250_1.pdf`, `fortuna_doc_250_2.pdf`, `fortuna_doc_180_1.pdf`, `fortuna_doc_180_2.pdf`). La captura no filtra por tema y conserva los avisos nuevos como `clase: pendiente`.

La sede muestra un enlace de perfil del contratante a la Plataforma de Contratación del Sector Público, que es un servicio separado, y el BORM es el boletín regional general. No se incluyen esos feeds independientes ni se considera que su ausencia incompleta el tablón municipal. La consulta amplia no mostró un archivo separado de avisos retirados; se capturaron todos los registros que devolvió el listado público al momento de la lectura. No se encontró una réplica oficial municipal dedicada alojada en una diputación.

## Planeamiento / proyectos

La [Oficina Técnica municipal](https://www.aytofortuna.es/es/index.asp?c=cjlurb&op=oftec&sc=serv) publica el PGMO como programa/proyecto asociado. El ayuntamiento también publica el [PDF oficial de planos del PGMO](https://www.aytofortuna.es/es/arch/oftec/PLANOS%20ALEGACIONES%20Y%20ERRORES%20MATERIALES.pdf); se comprobó que responde HTTP 200 como PDF y se guardó una copia en `evidence/fortuna_pgmo_materiales.pdf`. Se emite una fila del instrumento PGMO como salida normal de proyectos. Esta fuente es un inventario documental del planeamiento general, no un registro de actuaciones urbanísticas individuales; no se extrajeron geometrías ni coordenadas.

El portal del ayuntamiento enlaza también una carpeta de documentos a través de un acortador externo. No se usa como sustituto de un inventario geográfico ni se infieren fechas de publicación a partir del contenido de los planos. El PDF identifica su propio contenido como texto refundido de la aprobación definitiva y fecha los planos en mayo de 2021; esa fecha de plano no se presenta como fecha de publicación del registro.

## Límites y configuración

- `licencias.enabled: false`: no se verificó un registro público completo de licencias concedidas.
- `schedule.enabled: false`: no se encontró una fuente municipal fiable de ejecución programada.
- `geocode.jitter_missing: false`: no se fabrican coordenadas.
- Fuentes consultadas para notices: tablón oficial y sus documentos adjuntos. Para planeamiento: página municipal de Urbanismo y documento municipal del PGMO.
- No se reporta cobertura parcial del tablón en esta lectura; la sede devolvió las dos filas sin paginación. Los avisos ya retirados que no aparezcan en la respuesta pública no se pueden reconstruir desde esta lista.
