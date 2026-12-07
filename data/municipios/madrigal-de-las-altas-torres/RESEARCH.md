# Madrigal de las Altas Torres — investigación municipal

## Tablón oficial capturado

- Tablón de anuncios Gestiona del Ayuntamiento: <https://aytomadrigaldelasaltastorres.sedelectronica.es/board/>.
- Página de inicio de la sede, que enlaza el tablón: <https://aytomadrigaldelasaltastorres.sedelectronica.es/info.0>.
- La captura usa el lector compartido `municipio.gestiona_board.read_board`; el lector recorre “Mostrar más” hasta el final o marca truncamiento ante fallos/límites. No filtra por tema, categoría o fecha.
- En la lectura del 2026-12-06 se visitó la portada del tablón y no hubo llamadas de paginación: 2 anuncios y 0 clics; resultado completo. La portada contiene filas para **ANUNCIO VACANTE JUEZ DE PAZ SUSTITUTO** y **ORDENANZA REGULADORA DE CREACION Y FUNCIONAMIENTO DEL REGISTRO ELECTRÓNICO MUNICIPAL ACUERDOS CREACION SEDE ELECTRONICA Y PERFIL DEL CONTRATANTE**.
- Metadatos de origen disponibles: título/documento, expediente, procedimiento, categoría, descripción y fecha de publicación. Para la vacante: expediente `311/2025`, procedimiento `Juzgado de Paz`, categoría `Anuncios`, publicación `2026-11-11`. Para la ordenanza: expediente `Mis Documentos`, procedimiento `Otros`, categoría `Ordenanzas y reglamentos`, publicación `2010-12-14`. Las filas no ofrecen fecha de fin.
- El documento y su URL de previsualización se conservan en cada registro. Las fechas derivan explícitamente de las celdas del tablón.

## Otras páginas oficiales y cobertura

- La web municipal lista páginas separadas “Bandos y comunicaciones” y “Información Pública”. En “Información Pública” se publican documentos urbanísticos municipales, ordenanzas, informes y enlaces de contratación; página: <https://www.madrigaldelasaltastorres.es/ayuntamiento/informacion-publica/>.
- La sede del tablón fue accesible por HTTP 200. Las páginas de la web municipal (portada, `/ayuntamiento/bandos-y-comunicaciones/` y `/ayuntamiento/informacion-publica/`) devolvieron HTTP 403 en la lectura pública directa realizada el 2026-12-06. La indexación pública sí confirma la página “Información Pública”, pero no permite demostrar que ese archivo sea una fuente dinámica completa ni recuperar todas sus publicaciones. Queda una brecha documentada en esas páginas del sitio municipal, no en el tablón Gestiona leído.
- La portada municipal visible en el índice enlaza sus últimas noticias y anuncios; no se ha agregado el feed general de noticias como tablón, pues su acceso directo también está restringido y no se verificó un archivo oficial completo.
- La página municipal de información pública enlaza el perfil de contratante alojado en la Plataforma de Contratación del Sector Público y publicaciones BOP/BOCYL. No son feeds de tablón municipal y quedan fuera de esta captura. Enlaces útiles: <https://contrataciondelestado.es/> y <https://www.diputacionavila.es/bops/>.
- No se ha verificado un feed oficial municipal de planeamiento/proyectos actual y completo. El archivo de Información Pública conserva documentos históricos, pero su actualidad y exhaustividad no pudieron comprobarse; por eso `proyectos.enabled: false`. Licencias y calendario también quedan desactivados.

## Validación

- Pruebas deterministas: `python -m unittest municipio.test_madrigal_de_las_altas_torres`.
- Captura en vivo: ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. El número de filas y estado final se guardan en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
