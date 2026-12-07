# Luceni: fuentes municipales

## Tablones y avisos

La captura consulta la categoría oficial **Tablón Municipal** del Ayuntamiento:

- Archivo público: https://luceni.net/categoria/tablon-municipal/
- API pública que pagina el mismo archivo: https://luceni.net/wp-json/wp/v2/posts?categories=1&per_page=100&page=1&_embed=1
- Sede electrónica y tablón Gestiona: https://luceni.sedelectronica.es/board/
- Entrada de la sede desde la web municipal: https://luceni.net/ciudadano/

El lector recorre las páginas de la API hasta el total publicado por WordPress y conserva las entradas de todas las materias, incluidas las categorías compuestas `Cultura, Tablón Municipal` y `Biblioteca, Tablón Municipal`. Cada publicación conserva un ID formado por el ID estable de WordPress, el enlace canónico, título, fecha publicada, categoría, texto disponible y enlaces a adjuntos del contenido. No se asignan expediente ni procedimiento cuando el origen no los publica. La categoría se usa como archivo municipal de avisos; no se aplican filtros de contenido, tema ni fecha.

La sede Gestiona se lee con `municipio.gestiona_board.read_board` a través del mismo adaptador que combina las fuentes. La sede respondió correctamente con su tabla vacía (`No se han encontrado elementos`); por tanto, no hay una brecha de acceso en esa fuente. El archivo municipal aporta las publicaciones vigentes y archivadas.

## Captura local verificada

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`, el 2026-12-06 23:33 UTC (2026-12-07 hora local):

- Feed del sitio: archivo de Tablón Municipal, páginas API `page=1` y `page=2` (100 y 91 entradas; cabeceras WordPress: 191 totales, 2 páginas).
- Sede Gestiona: `https://luceni.sedelectronica.es/board/` (una página consultada, cero anuncios).
- Resultado combinado: 191 avisos únicos, `truncated=false`, todos con `fecha_publicacion` explícita.
- Fechas publicadas: 2023-06-27 a 2026-12-04.
- Categorías publicadas: 174 `Tablón Municipal`, 12 `Biblioteca, Tablón Municipal`, 5 `Cultura, Tablón Municipal`.
- 27 entradas no exponen texto de descripción y se conservan; 39 enlaces a adjuntos aparecen en 37 entradas.
- Los 191 avisos quedan como `pendiente` para clasificación posterior. No se asignan clases editoriales en este adaptador.
- Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

No se detectaron páginas fallidas, límites ni ciclos en las fuentes capturadas. El archivo de categoría es la lista municipal dedicada y su API acredita que se alcanzó el total de registros. El BOPZ general está fuera del alcance de este municipio y no se usa como feed municipal; tampoco se incorpora una plataforma general de contratación.

## Planeamiento y otros módulos

La página municipal de Urbanismo, https://luceni.net/areas/urbanismo/, ofrece información de servicios, cita y trámites (incluida una licencia menor), no un inventario o feed verificable de expedientes de planeamiento. La sede presenta un catálogo de trámites y el tablón vacío, no una colección urbanística pública. Los avisos de urbanismo que aparezcan en el archivo municipal quedan capturados con el resto, pero no constituyen una fuente fiable de proyectos para el formato normal de proyectos. Por esa razón `proyectos.enabled` y `licencias.enabled` están desactivados. No se verificó un calendario municipal de ejecuciones; `schedule.enabled` queda desactivado. No se generan coordenadas ni jitter.

La web municipal también presenta noticias fuera de la categoría de tablón; estas no se tratan como publicaciones del tablón. La página Noticias puede consultarse en https://luceni.net/noticias/.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_luceni` ejecutó 6 pruebas correctamente, incluidas una publicación no urbanística, cuerpo completo sobre extracto, un registro sin título de WordPress con encabezado publicado, paginación de varias páginas, deduplicación entre fuentes y detección de archivo vacío no confirmado.
