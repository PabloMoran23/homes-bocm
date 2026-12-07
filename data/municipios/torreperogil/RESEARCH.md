# Torreperogil

## Fuentes verificadas

- Tablón oficial Gestiona: https://torreperogil.sedelectronica.es/board/ — listado activo con carga AJAX «Mostrar más»; se lee con `municipio.gestiona_board.read_board` sin filtros.
- Archivo municipal “Publicaciones”: https://torreperogil.es/ayuntamiento/publicaciones/ — la página declara que recoge bandos, informes, edictos y avisos publicados en el tablón. Sus documentos enlazados se añaden a la captura como archivo municipal.
- Planeamiento: https://torreperogil.es/2021/01/29/pgou-torreperogil/ — página municipal del PGOU con memoria justificativa, estudio de impacto, catálogo, normas urbanísticas y planos. Es documentación oficial útil para proyectos, aunque no constituye un inventario dinámico de expedientes.
- Aprobación del PGOU también publicada en BOJA: https://www.juntadeandalucia.es/boja/2011/81/42.

El BOP general de Jaén y servicios de contratación separados no se incorporan: no son tablones municipales dedicados. Pueden servir como enlaces complementarios de búsqueda.

## Captura y límites

La captura de anuncios devuelve la unión deduplicada del tablón Gestiona y los documentos que el archivo municipal enlaza. Se conserva toda categoría, incluidos empleo público, bandos, edictos, subvenciones y demás temas. Los enlaces archivados sin fecha documental quedan sin fecha; no se deriva fecha de modificación del sitio. El archivo municipal es una colección histórica editorial y no afirma ser exhaustivo frente al tablón actual. Se registrará cualquier fallo de lectura del tablón o de la página de archivo como `truncated`.

Captura local verificada el 2026-12-07: se visitó `https://torreperogil.sedelectronica.es/board/` y se completó 1 llamada AJAX «Mostrar más»; también se leyó `https://torreperogil.es/ayuntamiento/publicaciones/`. El resultado fue 84 registros (14 avisos vigentes del tablón y 70 documentos enlazados en el archivo), 2 páginas/llamadas contadas por el runner, `truncated: false`. La suma es deduplicada por ID estable. El tablón acredita categoría, procedimiento, descripción, expediente y fecha en los 14 avisos. En el conjunto, 25 registros tienen fecha explícita; hay 18 fechas distintas entre 2016-06-03 y 2026-12-04. Los 70 documentos históricos conservan título y enlace; si su título no acredita una fecha se deja vacía. Ejemplos recientes: 2026-12-04 (selección de personal), 2026-12-02 (bando de ampliación horaria) y 2026-11-26 (selección de personal). La captura se guardó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; el estado es completo.

## Planeamiento y cobertura

Se mantiene `proyectos.enabled: true` porque el Ayuntamiento ofrece la documentación oficial del PGOU. La lectura local produjo 7 documentos oficiales en `evidence/proyectos.jsonl`, con `publication_ready: false`; no se presenta como feed de nuevos expedientes. No se halló un feed municipal fiable y consultable de licencias concedidas, así que `licencias.enabled: false`. No se publica calendario oficial de sesiones en una fuente verificada, por lo que `schedule.enabled: false`.
