# Valverde de Leganés: fuentes municipales

## Anuncios

La captura une cinco fuentes públicas oficiales y deduplica por título normalizado y fecha documentada:

1. Tablón de anuncios Gestiona: <https://valverdedeleganes.sedelectronica.es/board/>. El lector compartido sigue la paginación Wicket. En la captura viva del 2026-12-07 recorrió 3 llamadas «Mostrar más» (4 páginas) y devolvió 36 avisos: 14 de Anuncios, 13 de Empleo Público, 4 de Urbanismo, 3 de Ayudas y Subvenciones y 2 de Ordenanzas y reglamentos. Se conservan las categorías, procedimientos, descripciones, expedientes y fechas de publicación explícitos.
2. Archivo municipal de Anuncios: <https://valverdedeleganes.es/plantilla.php?enlace=Anuncios>. La página completa expone 664 enlaces de documentos. La captura devolvió 663 filas únicas de esta lista después de deduplicar una coincidencia. Fechas de alta documentadas: 2021-04-06 a 2026-12-03. Se extraen título, descripción y PDF adjunto.
3. Convocatorias: <https://valverdedeleganes.es/plantilla.php?enlace=Convocatorias>. Lista municipal separada: 159 documentos expuestos, 158 filas únicas tras deduplicar una coincidencia. Fechas de alta: 2022-05-17 a 2026-12-04; título, descripción y PDF disponibles.
4. Bandos: <https://valverdedeleganes.es/plantilla.php?enlace=Bandos>. Lista municipal separada con 18 documentos, fechas de alta entre 2020-04-24 y 2026-10-26; título, descripción y PDF disponibles.
5. Índice municipal en el BOP de Diputación de Badajoz: <https://valverdedeleganes.es/bop.php>. Es un índice dedicado al municipio enlazado desde su web oficial, no el BOP provincial general. La captura obtuvo 29 anuncios (fechas 2025-12-12 a 2026-11-10), con enlace directo al anuncio oficial en `dip-badajoz.es`, número del BOP y título. No expone paginación en la página consultada.

Las secciones municipales y el tablón pueden duplicar documentos. La unión conserva un registro y añade las URLs alternativas. Las fechas solo se convierten cuando la fuente las muestra. No se consultan el perfil de contratación independiente ni el BOP general completo. Las portadas oficiales enlazan a esas fuentes distintas, pero no forman parte del tablón municipal.

La plataforma web municipal devolvió ocasionalmente una redirección a `https://www.badajoz.es/errores/error403.php` durante la exploración. La lectura final reintentó y obtuvo las cinco fuentes completas, por lo que `anuncios_state.json` registra `complete=true`, 904 filas y `truncated=false`. Si alguna página no se obtiene tras los reintentos, la captura conserva las filas disponibles, marca `truncated=true` e incorpora la URL y el error a `captura_observaciones`. El lector no asume que una página vacía equivale a archivo completo.

Se visitaron 8 páginas: 4 del tablón Gestiona y una página para cada lista municipal Anuncios, Convocatorias, Bandos y BOP. No se observaron páginas siguientes en esas listas: el listado Anuncios presenta sus 664 enlaces en una página; Convocatorias, Bandos y BOP también se presentan en una página. La fuente Gestiona sí tiene paginación activa. Las 904 filas capturadas tienen fecha de publicación/alta documentada; hay descripción en 875 filas, procedimiento en 36 y PDF adjunto en 839. Todas quedan `clase: pendiente` para clasificación posterior.

## Planeamiento / proyectos

Fuente oficial verificada: SITEX, Sistema de Información Territorial de Extremadura. Sus fichas oficiales para Valverde de Leganés documentan modificaciones de las Normas Subsidiarias y planes parciales con referencias registrales, estado, tramitación y fechas. Ejemplos: [NNSS, modificación 020](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39899), [modificación del Plan Parcial del Polígono Industrial](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/40267) y [Plan Parcial PO-5](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/38958). El adaptador publica 11 fichas registrales verificadas como proyectos, con fechas de aprobación/publicación expresas y sin inventar geometría. La selección de fichas cubre los instrumentos SITEX verificados durante la investigación; no se presenta como un volcado histórico exhaustivo del registro. Esta salida es distinta de la captura de anuncios.

La ficha SITEX es un registro de instrumentos de planeamiento, no un inventario de licencias. No se ha verificado un registro público de licencias concedidas; por eso `licencias.enabled=false`. No se ha verificado una agenda municipal oficial de obras/actuaciones; por eso `schedule.enabled=false`. No se aplica jitter a coordenadas ausentes.

## Captura de evidencia y validación

Prueba determinista: `python -m unittest municipio.test_valverde_de_leganes` (2 pruebas, OK). Cubre un aviso municipal de subvención y la segunda página del tablón Wicket. La captura viva se ejecutó con el Python solicitado, `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`. `evidence/anuncios.jsonl` contiene las 904 filas, `evidence/anuncios_state.json` su estado completo y `evidence/proyectos.jsonl` las 11 fichas SITEX. Rango de fechas de anuncios: 2020-04-24 a 2026-12-04.
