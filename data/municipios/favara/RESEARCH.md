# Favara: investigación de anuncios y urbanismo

## Fuentes oficiales comprobadas

- Tablón oficial activo de la sede electrónica (Gestiona): <https://favara.sedelectronica.es/board/>. Consultado el 2026-12-06. La página expone el listado vigente como tabla `AdvertisementBoardListPanel`; cada fila ofrece documento, expediente, procedimiento, categoría original, descripción, fecha de publicación y enlace de vista previa. Se configura el lector Gestiona compartido para recorrer la paginación Wicket cuando aparezca.
- Inicio y enlaces de la sede electrónica: <https://favara.sedelectronica.es/info.0>. La portada enlaza el tablón de anuncios. El endpoint de inicio redirigió en bucle al leerlo directamente, por lo que su comprobación secundaria se contrastó con el resultado indexado públicamente y con la página oficial del tablón accesible.
- Web municipal: <https://www.favara.es/>. Se revisó como posible listado complementario de anuncios y planeamiento. No se identificó un tablón municipal o archivo de anuncios distinto del tablón de la sede.

## Alcance y cobertura

El tablón accesible se leyó entero mediante `municipio.anuncios_runner.update`; la captura en `evidence/` conserva la salida JSONL/estado y la respuesta HTML de origen. En la lectura del 2026-12-06 había 2 anuncios vigentes en una página, 0 clics de paginación, y el lector informó `truncated=false`. Las fechas explícitas de publicación fueron 2026-11-27 y 2026-10-16. Se conservaron los títulos, expedientes, procedimientos, categorías originales, descripciones y URLs de documento presentes en las filas. El tablero actual no mostró control de archivo/histórico; por tanto, la lectura completa se refiere a los anuncios activos que la sede expone, no a avisos retirados que no ofrece en la vista pública observada.

Se revisó la existencia de las categorías y se capturaron todos los registros disponibles, sin filtrar por materia. Los avisos visibles incluyen un listado de ayudas escolares y un bando de adhesión a la AVPT. La prueba determinista de paginación incluye también un aviso de empleo público para verificar que los anuncios no urbanísticos no se excluyan cuando la fuente devuelva varias páginas.

## Otras publicaciones útiles

- El BOP de la Diputación de Valencia publica anuncios de Favara; por ejemplo, el anuncio oficial sobre aprobación definitiva de la modificación de las Normas Subsidiarias (Zona Verde), expediente 826/2023, BOPV 2025/14672: <https://bop.dival.es/bop/downloads?anuncioNumReg=2025%2F14672&lang=es>. El BOP general no es un tablón dedicado a Favara, así que se documenta como referencia y no se incorpora al conjunto del tablón municipal.
- El DOGV publicó el anuncio de información pública de esa modificación urbanística en 2025. Es otra publicación oficial general, no un archivo municipal dedicado: <https://dogv.gva.es/>.
- El registro autonómico de instrumentos de planeamiento y el visor de planeamiento de la Generalitat son referencias útiles para consultar el plan vigente; no se encontró un feed público municipal fiable con un inventario de expedientes/proyectos capturables para Favara.

## Proyectos, licencias y límites

Se deja `proyectos.enabled: false`: la web municipal y la sede no exponen un inventario o feed fiable de proyectos urbanísticos. El anuncio de una modificación puntual en boletines generales no equivale por sí solo a un feed municipal de proyectos. No se inventan registros ni geometrías. `licencias.enabled` y `schedule.enabled` permanecen desactivados, y `geocode.jitter_missing` es `false`.

La captura cubre el tablero municipal oficial accesible y no el BOP provincial completo ni un servicio de contratación separado. No se observó un espejo oficial dedicado de Favara fuera de su sede electrónica. La evidencia es una instantánea del tablón público obtenida en la fecha indicada; la lista puede cambiar posteriormente.
