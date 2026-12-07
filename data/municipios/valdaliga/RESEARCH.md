# Valdáliga: fuentes municipales

Verificación realizada el 2026-12-06. La web municipal enlaza el tablón de la sede, cuyo enlace abre un listado público alojado por SimplificaCloud. El lector conserva los avisos completos del listado estándar, sus categorías/procedencias de origen y los documentos descargables expuestos en cada detalle.

## Fuentes y cobertura

- Web municipal: <https://www.aytovaldaliga.org/>. Incluye la entrada «Tablón de Anuncios» que deriva a la sede electrónica.
- Sede electrónica y punto de entrada oficial al tablón: <https://sedevaldaliga.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/eMiservicio/41E6BF9D755E4825AF8E6B49E85B5079.asp>.
- El menú de sede enlaza «Tablón de anuncios» a `EnlacesPortadaSede.asp?enlacePortada=tablon`; la sede entrega un listado de edictos en `simplicant01.simplificacloud.com`, con detalles individuales y archivos descargables. Se usa el enlace generado por la sede y no se fija el token temporal de sesión.
- El listado estándar observado el 2026-12-06 tenía una página y seis avisos. Se visitó la portada de la sede, la página del listado y los seis detalles públicos (8 páginas fuente en total); no había enlace de página siguiente. Se recuperaron seis avisos, fechas de publicación 2024-12-18, 2025-05-09, 2026-04-28, 2026-10-21 y 2026-11-25; cinco procedencias «Alcaldía» y una «Oficina del Censo Electoral»; categorías originales «Anuncio» (4) y «Otros» (2). Los seis detalles exponen dos enlaces de descarga cada uno. Fechas ISO, títulos, URLs de detalle, procedencia, categoría, ID de documento y adjuntos están en `evidence/anuncios.jsonl`; estado de la captura en `evidence/anuncios_state.json`.
- La página del listado también expone «Búsqueda avanzada» mediante postback de formulario. No se verificó un resultado de archivo completo para esa función. Por tanto la captura de seis avisos del listado estándar es real, pero se marca incompleta (`truncated: true`) hasta que se confirme si esa búsqueda amplía la cobertura histórica. No se considera el listado vacío ni se oculta esta laguna.

## Otras publicaciones oficiales

- El Boletín Oficial de Cantabria publica edictos municipales, por ejemplo <https://boc.cantabria.es/boces/verAnuncioAction.do?idAnuBlob=421328>. Es el boletín provincial general, no un espejo dedicado exclusivamente al tablón municipal; queda fuera del feed de anuncios de este adaptador. La página municipal enlaza al BOC.
- La sede muestra «Perfil de contratante». La Plataforma de Contratación del Sector Público es un servicio de contratación separado, no el tablón municipal; no se mezcla aquí. Los enlaces útiles son accesibles desde la sede.
- No se identificó un espejo municipal del tablón en una diputación.

## Planeamiento y licencias

No se localizó un inventario oficial municipal fiable de expedientes de planeamiento con anuncios/documentos y fechas. Se deja `proyectos.enabled: false`; la cobertura pública de proyectos urbanísticos no queda verificada. No se capturaron formularios de solicitud como si fueran licencias otorgadas. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` conservan la configuración requerida.

## Evidencia y límites

La captura del runner es un snapshot legible de fuente: incluye los seis registros y sus adjuntos; los detalles usan URLs públicas generadas por sesión, mientras los IDs se basan en el identificador de documento y se mantienen estables. El parser pagina siguiendo los enlaces `rel=next` o «Siguiente», deduplica por ID y marca fallos, ciclos y el límite de páginas como truncados. La búsqueda avanzada no resuelta es el límite actual de cobertura.
