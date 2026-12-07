# Sant Jordi / San Jorge (INE 12099)

## Cobertura de anuncios

Fuente municipal primaria: [Tablón de anuncios de la sede electrónica](https://santjordi.sedelectronica.es/board/), plataforma Gestiona. Se configura `anuncios.enabled: true` y el lector compartido `municipio.gestiona_board` recorre todas las páginas activas mediante la sesión y el botón «Mostrar más». No se aplican filtros de materias, categorías ni fechas. El identificador de documento y el host de la sede forman IDs estables.

La portada oficial de la sede ([santjordi.sedelectronica.es](https://santjordi.sedelectronica.es/)) también expone el tablón, y su página de información enlaza a los avisos. No se encontró un archivo histórico público separado del tablón vigente. El servicio ofrece anuncios activos y documentos/expedientes asociados; no se observó paginación adicional en la captura realizada.

Captura local verificada el 2026-12-06: 3 avisos, 1 página HTML visitada, 0 pulsaciones de «Mostrar más», sin truncamiento. Categorías de origen observadas: `Anuncios` (2) y `Urbanismo` (1); procedimientos `Elecciones`, `Planeamiento de Desarrollo` y `Contrataciones`. Se conservaron título, URL de documento, expediente, categoría, procedimiento, descripción y fecha explícita de publicación. Fechas publicadas: 2026-12-02, 2026-11-30 y 2026-10-15. No se derivaron fechas ausentes. El HTML de respuesta y la salida del runner (`anuncios.jsonl`, `anuncios_state.json`) se guardan bajo `evidence/`.

La lectura en vivo no consultó el BOP de Castellón general ni plataformas independientes de contratación, que son feeds distintos. Como referencia útil, el [BOP de Castellón](https://bop.dipcas.es/PortalBOP/informacion/) publica anuncios de diversas administraciones, pero no es un tablón municipal ni un archivo dedicado exclusivo de Sant Jordi. Una publicación del BOP no se toma como duplicado o sustituto del tablón.

## Planeamiento, licencias y agenda

No se encontró en la web municipal `https://www.santjordi.es/` ni en la sede un inventario público fiable de instrumentos/proyectos urbanísticos distinto de los anuncios publicados. Por ello `proyectos.enabled: false`; la cobertura de proyectos queda desactivada hasta verificar una fuente oficial de inventario. Los avisos de planeamiento sí quedan incluidos íntegramente en la captura del tablón. Licencias y agenda se mantienen desactivadas (`licencias.enabled: false`, `schedule.enabled: false`). No hay geocodificación de coordenadas inferidas (`jitter_missing: false`).

