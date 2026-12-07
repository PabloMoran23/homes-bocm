# Doñinos de Salamanca: fuentes municipales

## Tablón de anuncios

- Fuente oficial principal: [Tablón de anuncios de la sede electrónica](https://doninosdesalamanca.sedelectronica.es/board/), sede Gestiona de Doñinos de Salamanca. El adaptador invoca el lector compartido `municipio.gestiona_board` para conservar su manejo de sesión y paginación.
- La captura local del 6 de diciembre de 2026 leyó las 18 filas de Gestiona y cuatro entradas distintas del bloque «Tablón de anuncios» de la [portada municipal](https://ayto-doninos.com/), para una unión de 22 avisos. Terminó sin truncamiento (0 clics de paginación; `complete: true`). El tablón Gestiona carga todas sus filas en la respuesta; no había botón «Mostrar más» ni otro archivo histórico expuesto en la sede.
- Las 18 filas de Gestiona contenían fecha de publicación explícita entre 2024-12-17 y 2026-12-04. La fuente también proporcionó título, URL de previsualización, expediente, procedimiento, categoría y descripción. Las cuatro tarjetas adicionales de la portada municipal solo muestran título y enlace; no se les asignó fecha ni categoría. Las 22 clases quedan en `pendiente`.
- Categorías originales: Anuncios (12), Empleo Público (3), Ordenanzas y reglamentos (1), Bandos (1) y Presupuesto (1). Se capturaron avisos de empleo, una ordenanza fiscal, presupuesto, bandos e informes de agua sin filtrar por materia.
- La portada oficial de la [sede electrónica](https://doninosdesalamanca.sedelectronica.es/) muestra tres avisos destacados y «Más publicaciones», que enlaza al tablón completo. El bloque municipal «Tablón de anuncios» destaca cuatro enlaces temáticos (enajenación de parcelas, ayuda por nacimiento, procesos selectivos y bolsas de empleo), sin paginación ni archivo propio. Se capturan esos títulos/enlaces además de Gestiona.
- La página municipal de [Procesos de selección](https://ayto-doninos.com/el-ayuntamiento/empleo-publico/procesos-de-seleccion/index.html) explica que los actos de los procesos se publican en el tablón de la sede y en la web municipal. Es una página temática, no un archivo general de edictos.
- El [perfil/sección municipal de licitaciones](https://ayto-doninos.com/el-ayuntamiento/licitaciones/) es una fuente de contratación diferenciada, no otro tablón municipal ni un archivo de edictos; no se agrega como feed de anuncios.
- No se identificó un boletín municipal separado ni un espejo oficial dedicado alojado por la Diputación. No se usa el BOP de Salamanca general: queda fuera del alcance municipal definido para este adaptador.

## Planeamiento y proyectos

- Fuente oficial municipal verificada: [Planeamiento urbanístico](https://ayto-doninos.com/el-ayuntamiento/urbanismo/planeamiento-urbanistico/). Es un inventario estructurado en tablas con documentos descargables, incluidos instrumentos de planeamiento, modificaciones y anuncios/publicaciones de sus expedientes. La captura de prueba produjo 69 filas con fecha mostrada en cada fila, desde 2016-03-29 hasta 2026-06-23. En 38 filas el encabezado especifica «Fecha Publicación»; en las demás solo dice «Fecha», conservada como `fecha` sin asignarle semántica adicional. Cada fila conserva título, sección, fecha, enlace al documento y una identidad estable derivada de su URL.
- La salida normal de proyectos está habilitada (`source: ayuntamiento`). No se encontró un inventario público de licencias concedidas que permita una captura fiable; licencias se mantiene desactivado. No se capturó un calendario o feed programado.
- Algunos documentos del inventario son reproducciones municipales de anuncios publicados en BOCYL o BOP; se conservan dentro del expediente municipal que los enlaza. No se consulta el BOCYL/BOP general como una fuente adicional.

## Validación y evidencia

- `python -m unittest municipio.test_doninos_de_salamanca` pasa. Incluye una lectura Gestiona simulada de dos páginas que retiene un anuncio de empleo junto con uno urbanístico.
- Páginas recorridas en las capturas: el tablón Gestiona (una página), la portada municipal (una página con cuatro tarjetas) y el inventario de planeamiento (una página con 69 filas). La sede también se revisó desde su portada y no se encontró un archivo histórico expuesto.
- La captura en vivo se ejecutó con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`. Resultados: `evidence/anuncios.jsonl` (22 anuncios) y `evidence/anuncios_state.json` (`complete: true`). La prueba del feed de proyectos guardó 69 filas en `evidence/proyectos.jsonl`.
