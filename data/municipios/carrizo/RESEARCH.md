# Carrizo — investigación de fuentes

## Tablón municipal

- Tablón oficial enlazado desde la [página municipal del tablón](https://aytocarrizo.es/tablon-de-anuncios/): [Sede Electrónica de Carrizo — Tablón](https://carrizodelaribera.sedelectronica.es/board/).
- La sede identifica el sistema como esPublico Gestiona. Se utiliza `municipio.gestiona_board.read_board` compartido sin filtros por materia, categoría ni fecha. La sede muestra un único listado de exposición con botón AJAX «Mostrar más»; no presenta enlace a archivo histórico ni otro listado municipal de anuncios. El lector solicitó la primera página y un segundo bloque AJAX; el final quedó confirmado (`truncated=false`).
- Captura local de verificación: 14 avisos únicos en 2 páginas (página inicial + 1 continuación AJAX), final confirmado y sin truncamiento. Categorías originales: Anuncios (9), Ayudas y Subvenciones (2), Urbanismo (2) y Empleo Público (1). Rango de publicación explícito 2025-01-03 a 2026-09-25. Se conservan los procedimientos y expedientes que la sede ofrece. Ejemplos no urbanísticos: edicto de cobranza (Anuncios, procedimiento genérico, expediente 18/2026, fecha 2026-09-25), licitación del camping (Anuncios, procedimiento genérico, expediente 187/2026, fecha 2026-08-12), avisos de ayudas/subvenciones y empleo público. Los registros urbanísticos permanecen incluidos junto al resto.
- El espejo de WordPress municipal [Tablón de anuncios](https://aytocarrizo.es/tablon-de-anuncios/) enlaza a la misma sede y presenta noticias recientes, no una colección paralela de edictos. No se ha añadido el BOP de León general ni el perfil/plataforma de contratación, que son feeds separados.
- La página de inicio de la sede y el tablón mostraron un listado de avisos; no se encontró un archivo histórico expuesto en la navegación pública revisada. La captura cubre el listado actualmente expuesto, no publicaciones retiradas de la sede.

## Planeamiento

- La página oficial [Normativa Urbanística](https://aytocarrizo.es/normativa-urbanistica/) enlaza cinco documentos de las Normas Urbanísticas Municipales de Carrizo y dos enlaces relativos a la modificación puntual n.º 1, incluido el PDF de aprobación publicado en BOCYL. El adaptador devuelve siete enlaces únicos como inventario municipal de planeamiento, separado del tablón.
- No se infieren fechas de aprobación o publicación para los elementos del inventario porque la página no las consigna como metadatos estructurados. La modificación puntual n.º 2, que sí aparece en el tablón con expediente y fecha explícita, se captura allí.
- Licencias y agenda quedan desactivadas. No se encontró un registro fiable de licencias concedidas ni una agenda municipal oficial que deba capturarse en estos feeds.

## Evidencia y límites

- Las respuestas HTML/XML públicas consultadas se guardan bajo `evidence/source/`; el resultado procesado del lector se guarda en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Una lectura completa certifica el estado visible en el momento de la captura. La sede no expone en el listado revisado una navegación de avisos retirados; no se afirma cobertura histórica del tablón.
