# Mañón: fuentes y captura

## Tablón y archivo municipal

- Tablón oficial en castellano: <https://sede.manon.es/sxc/es/informacion/tablon/index.html>.
- Vista oficial en gallego (mismo tablón y mismas publicaciones): <https://sede.manon.es/sxc/gl/informacion/tablon/index.html>.
- La sede indica que la lista normal muestra los 100 anuncios más recientes. En la lectura del 2026-12-06 se recorrieron las 10 páginas disponibles, con 10 tarjetas por página.
- La página ofrece búsqueda por texto y fechas. Se usó el formulario público de fechas sin texto, desde 01/01/1900 hasta 06/12/2026; la respuesta de archivo mostró 217 publicaciones sin paginador adicional. Se unieron las publicaciones de esas páginas con el archivo y se deduplicaron por URL oficial.
- Se visitaron las 10 páginas normales, la respuesta del archivo y las 217 páginas de detalle: 228 solicitudes/páginas. Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 217 registros únicos, 217 ID estables, `complete: true`, sin páginas ni detalles fallidos.
- Metadatos de la captura: fecha de publicación documentada en los 217 registros; categoría/departamento en 211; expediente en 194; descripción textual en 46; uno o más adjuntos oficiales en 210. El portal no expone un campo de procedimiento distinto en estas fichas. Los adjuntos incluyen documentos y justificantes de publicación cuando están enlazados.
- Tres entradas antiguas muestran literalmente `25/09/0014`; se preservó el año tal como está publicado y se normalizó a `0014-09-25`, sin inferir una corrección. La cobertura de fechas literalmente publicadas va de `0014-09-25` a `2026-12-03`.
- La vista gallega es una réplica de idioma de las mismas fichas, no un registro separado. El directorio oficial de sedes de la Diputación identifica `https://sede.manon.es` como sede de Mañón: <https://entidadeslocais.dacoruna.gal/>.
- No se encontró un archivo municipal separado en la web general. El enlace «Perfil del contratante» de la sede es un servicio de contratación separado y no se incorporó como tablón; tampoco se incorporó el BOP general. Enlaces oficiales relacionados: <https://bop.dacoruna.gal/> y <https://www.xunta.gal/diario-oficial-galicia>. La sede también enlaza a la oficina de verificación documental y a su normativa del tablón: <https://sede.manon.es/sxc/es/sobrelasede/normativa/index.html>.

## Planeamiento

- El inventario oficial SIOTUGA de la Xunta identifica INE `15044`, Mañón, como municipio con Plan general de ordenación municipal aprobado definitivamente el `2016-05-18`, adaptado a la LOUG: <https://siotuga.xunta.gal/siotuga/urb?lang=es_ES>.
- La orden oficial de aprobación definitiva del PXOM está disponible en <https://siotuga.xunta.gal/siotuga/documentos/urbanismo/MANON/documents/28004no001.pdf>.
- Se mantiene un registro de proyecto independiente de los anuncios. No se asignan coordenadas ni geometría; SIOTUGA ofrece cartografía WMS, pero no se incorporó geometría al registro.
- No se verificó un registro público municipal de licencias concedidas. Licencias y calendario quedan desactivados; `geocode.jitter_missing` permanece en `false`.

## Validación

- `python -m unittest municipio.test_manon`: 4 pruebas aprobadas, incluida una publicación no urbanística y recorrido/deduplificación de páginas.
- Captura real ejecutada con el intérprete local indicado por el encargo y `manifest._output_dir = evidence/`: 217 registros, 228 páginas/solicitudes, `truncated: false`.
