# Investigación de fuentes: Monfero

## Tablón municipal

La sede oficial del Concello es `https://sede.monfero.es/`. Enlaza un tablón municipal propio, aunque la plataforma la aloja la Deputación da Coruña:

- [Tablón en castellano](https://sede.monfero.es/sxc/es/informacion/tablon/index.html)
- [Taboleiro en galego](https://sede.monfero.es/sxc/gl/informacion/tablon/index.html)
- [Inicio de la sede](https://sede.monfero.es/sxc/es/index.html), que ofrece el acceso al tablón y al perfil del contratante.

El tablón muestra diez entradas por página y avisa de que la vista normal enseña los 100 anuncios más recientes. Se recorren las diez páginas enlazadas (`page=1` a `page=10`) y se envía el formulario público de búsqueda por fechas sin texto ni categoría, con el rango abierto `1900-01-01`–`2099-12-31`. Esa búsqueda recupera el archivo histórico visible, más allá de las cien entradas recientes. Se abren también las páginas oficiales de detalle de cada entrada para recuperar expediente y documentos.

El archivo de evidencia de esta captura contiene la página inicial, las páginas 2–10, la respuesta completa de la búsqueda y las 494 páginas de detalle consultadas. `evidence/pages_visited.json` registra las URL y fallos; `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` son la salida del lector compartido.

## Captura en vivo

Lectura realizada el 2026-12-06 con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`:

- 494 avisos únicos en la unión de páginas y archivo.
- 11 respuestas de listado/archivo: página inicial, páginas 2–10 y una búsqueda archivística de rango amplio. Las diez páginas de listado aportaron 100 entradas recientes, deduplicadas con el archivo.
- 494 páginas de detalle consultadas; ninguna falló.
- Fechas de publicación expresas en 494/494: desde `2014-01-30` hasta `2026-12-03`.
- Categoría original conservada en 494/494; expediente en 385/494; descripción de texto en 107/494.
- 585 enlaces de adjuntos en 485 avisos. Nueve páginas no tenían adjuntos enlazados.
- No se publicó un campo independiente de procedimiento ni fecha de fin en las páginas examinadas; esos valores no se inventan.
- La captura queda `truncated: true` porque el archivo municipal antiguo indicado abajo no se pudo leer; la salida vigente de la sede sí se capturó y contiene avisos.

La captura incluye todas las materias del tablón, también avisos de empleo, economía, ayudas, actas, normativa y anuncios generales. No hay filtros por categoría, palabras o fechas de publicación. Los nuevos registros quedan como `pendiente` para clasificación posterior.

## Archivo antiguo y feeds relacionados

El dominio municipal antiguo publica documentos bajo [concellodemonfero.com/taboeiro/](https://www.concellodemonfero.com/taboeiro/), por ejemplo [una convocatoria municipal conservada en el directorio de 2018](https://www.concellodemonfero.com/taboeiro/2018/arquitecto/BASESCONVOCATORIAbop.pdf). El índice `/taboeiro/` no ofrece lectura pública en la comprobación: la petición HTTPS falla la validación del certificado del host y el acceso redirigido observado devuelve `403 Forbidden`. Se comprobó como alternativa el tablón vigente de la sede, cuya búsqueda pública sí entrega 494 entradas desde 2014. La evidencia de la comprobación del host antiguo queda resumida en `evidence/pages_visited.json`; por esa fuente no legible se conserva `truncated: true` y no se afirma cobertura histórica completa del archivo antiguo.

La sede también enlaza el [Perfil del Contratante](https://sede.monfero.es/sxc/es/), y enlaces generales al [BOP de A Coruña](https://bop.dicoruna.es/) y al [DOG](https://www.xunta.gal/diario-oficial-galicia). Son servicios o boletines independientes, no listados del tablón municipal; se documentan como accesos útiles y no se mezclan en la captura. El tablón sí contiene los anuncios municipales que publique sobre esos asuntos.

## Planeamiento y configuración

Se revisaron la sección de [trámites de Urbanismo](https://sede.monfero.es/sxc/es/procedimientosytramites/index.html), el [Portal de Transparencia](https://sede.monfero.es/sxc/es/portal_transparencia/) y el documento municipal [anuncio de aprobación inicial del PXOM publicado en el DOG](https://www.concellodemonfero.com/PXOM/DOGpxom.pdf). La sede ofrece trámites urbanísticos, pero no un inventario o feed público y mantenido de expedientes de planeamiento; el documento PXOM localizado es una publicación documental estática. Por eso `proyectos.enabled` queda en `false`. Los anuncios de urbanismo que aparezcan en el tablón siguen dentro de `anuncios.jsonl`.

La manifest fija INE `15050`, provincia `A Coruña` y comunidad `galicia`. Licencias y calendario quedan desactivados, y `geocode.jitter_missing` permanece en `false`.
