# O Incio: investigación de fuentes municipales

## Captura de anuncios

- Fuente oficial activa: [Taboleiro de anuncios de la sede electrónica](https://concellooincio.sedelectronica.gal/board/).
- La portada oficial de la sede enlaza el tablón y los anuncios individuales llevan a `preview-document/<UUID>` en ese mismo host. La sede es Gestiona, por lo que se usa el lector común sin filtrar por tema.
- Captura en directo verificada el 2026-12-06: seis registros, cero clics «Mostrar máis», `truncated=false`. Se leyeron todas las filas presentadas por el tablón; no había paginador ni enlace a un archivo histórico en la página de la sede. Las seis fechas de publicación explícitas abarcan 2024-12-27 a 2026-12-01. Las filas aportan título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa del documento.
- La captura incluye, entre otros, el bando «BANDO XANTAR NA CASA» (2025-10-17) y avisos generales y de padrón; por tanto, no es un listado limitado a urbanismo.
- La página [Taboleiro de anuncios del sitio institucional](https://concellodoincio.gal/o-concello/taboleiro-de-anuncios/) solo publica el encabezado «Taboleiro de anuncios», sin filas ni enlaces a documentos o archivo. No añade una fuente capturable.
- El sitio enlaza un [Perfil do Contratante](https://concellodoincio.gal/servizos-municipais/perfil-do-contratante/), que lleva a una plataforma separada de contratación; queda fuera del tablón municipal y no se considera un feed adicional de anuncios. El BOP general de Lugo también queda fuera del alcance.

## Planeamiento y salidas normales

- El menú institucional expone «Plan Xeral de Ordenación Municipal VIXENTE» y «Proxecto Plan Xeral de Ordenación Municipal». La ruta del PGOM vigente respondió 404 en la verificación. La página del proyecto redirige a una dirección FTP (`ftp://213.60.83.11:2121/`) sin inventario navegable de expedientes ni metadatos de publicación comprobables.
- No se ha verificado un feed fiable de planeamiento. `proyectos.enabled=false`; cobertura de proyectos no disponible a partir de las fuentes públicas consultadas. `licencias.enabled=false` porque tampoco se encontró un registro fiable de licencias concedidas. No se infieren fechas ni coordenadas.

## Enlaces y límites

- Sede/taboleiro: https://concellooincio.sedelectronica.gal/board/
- Web municipal, taboleiro: https://concellodoincio.gal/o-concello/taboleiro-de-anuncios/
- Web municipal, perfil de contratante: https://concellodoincio.gal/servizos-municipais/perfil-do-contratante/
- Catálogo institucional de trámites (incluye urbanismo): https://concellooincio.sedelectronica.gal/info.1

La lectura completa describe lo que muestra el tablón actual, no un archivo histórico de anuncios retirados. La página institucional titulada «Taboleiro» no expone tal archivo. El listado general del BOP y el perfil de contratación no se mezclan en la captura municipal.
