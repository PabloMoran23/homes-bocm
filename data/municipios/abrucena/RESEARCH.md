# Abrucena — investigación de fuentes

## Cobertura de anuncios

- Tablón oficial activo: [Sede Electrónica de Abrucena](https://abrucena.sedelectronica.es/board/), plataforma Gestiona. El lector compartido devolvió 8 anuncios de la lista, sin botón de más resultados (0 clics; no se observó paginación). Incluyó bandos, anuncios generales, empleo y contratación; no se aplican filtros temáticos.
- Espejo/archivo municipal dedicado: [Tablón de anuncios de Abrucena en la web municipal/Diputación](https://www.abrucena.es/Servicios/cmsdipro/index.nsf/tablon_view_categoria123.xsp?p=abrucena). La página municipal anuncia también su histórico. Las solicitudes públicas realizadas durante esta captura fueron rechazadas por un filtro automatizado, con mensaje “Request Rejected”/identificador de soporte; se deja `truncated=true` mientras este espejo no sea legible. Es una laguna de archivo histórico, no una dependencia del BOP general.
- La web municipal enlaza además [Abrucena en el BOP de Almería](https://www.abrucena.es/Servicios/Boletin/BOP.nsf/procedenciaasunto?OpenView=&RestrictToCategory=Ayuntamiento+de+Abrucena). Se documenta como acceso útil, pero el BOP provincial general queda fuera de esta captura.
- También existe un [perfil del contratante municipal](https://www.abrucena.es/Servicios/cmsdipro/index.nsf/tablon_view_perfil.xsp?p=abrucena), un feed separado de contratación. Se deja fuera: no es el tablón municipal de anuncios.

## Captura de verificación

- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, realizada por `municipio.anuncios_runner.update` con `_output_dir` apuntando a `evidence/`.
- La sede Gestiona entregó 8 registros, sin paginación. Fechas de publicación expresas: 2026-12-04, 2026-11-19, 2026-11-18, 2026-11-12, 2026-10-13, 2026-09-23, 2026-09-14 y 2025-01-31. Se conservaron título, expediente, procedimiento, categoría, descripción, URL del documento y fecha cuando estaban disponibles; no se inventan fechas ausentes.
- Se visitó una página de lista de Gestiona y se intentó una página del espejo CMSDIPRO/dipalme. El segundo origen estaba inaccesible por rechazo automatizado. La captura conserva las 8 filas de Gestiona con `truncated=true`/`complete=false` para evitar retiradas por ausencia del archivo.
- El estado de la captura informa `rows=8`, `clicks=0`, `complete=false`; los 8 nuevos registros tienen `clase=pendiente`.
- Los anuncios nuevos quedan `pendiente` para clasificación posterior.

## Planeamiento y licencias

- La web municipal ofrece una sección [PGOU](https://www.abrucena.es/Servicios/Tablon/Tablon.nsf/expediente/Ayuntamiento_de_Abrucena_Secretaria__002-TA-2011091301) y hay documentación histórica publicada por la Diputación; la Junta describe [SITUA/VITUA](https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/situa.html) como acceso a instrumentos vigentes y en tramitación. No se verificó un inventario accesible y fiable de proyectos municipales activos ni una fuente de seguimiento de ejecución. Por ello `proyectos.enabled=false` y la cobertura de proyectos es nula hasta identificar una fuente municipal con inventario utilizable.
- No se verificó un registro público de licencias concedidas: `licencias.enabled=false`.
- `schedule.enabled=false`; no se encontró un calendario oficial utilizable para fechas futuras de ejecución. No se registraron coordenadas.
