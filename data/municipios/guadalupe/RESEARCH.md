# Guadalupe (Cáceres) — fuentes y cobertura

## Tablón municipal

- Fuente capturada: [Tablón electrónico oficial de Guadalupe](https://guadalupe.sedelectronica.es/board/), plataforma Gestiona (`guadalupe.sedelectronica.es`). Se configuró el lector compartido con `anuncios.enabled: true` y la URL oficial.
- Se comprobó también la portada de la sede, [Sede Electrónica - Inicio](https://guadalupe.sedelectronica.es/info.0), que expone el mismo tablón y los anuncios más recientes. No se encontró un índice municipal separado de archivo histórico. El tablón Gestiona expone los anuncios vigentes y se recorrió con su paginación AJAX; una lectura completa no acredita avisos retirados anteriormente.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 22 avisos, 2 clics de paginación, `complete: true`, sin páginas fallidas ni límite alcanzado. Fuentes consultadas: tablón completo, no solo el resumen de portada.
- Campos con valores en la captura: ID estable Gestiona, título, URL pública del documento, expediente (22/22), descripción (22/22), categoría original (22/22), procedimiento original (22/22) y fecha de publicación documentada (22/22). No había fecha de fin documentada. Las 18 fechas de publicación distintas van de `2025-01-02` a `2026-12-02`; las categorías originales fueron «Ayudas y Subvenciones» (13), «Empleo Público» (5) y «Anuncios» (4). Todos quedan como `pendiente` para clasificación posterior, sin filtro temático.
- El BOP de Cáceres aparece como referencia/documento en algunos anuncios, pero el boletín es general provincial; no se añade como otro feed municipal. Tampoco se incorporó el servicio independiente de contratación. La sede ofrece enlaces a servicios de contratación y transparencia, pero no se verificó que publiquen un segundo tablón municipal o un archivo dedicado de avisos; no se duplican feeds ajenos al tablón oficial.

## Planeamiento / proyectos

- Fuente registral identificada: [ficha del Plan General Municipal de Guadalupe en SITEX Extremadura](https://sitex.juntaex.es/SITEX/ptofiguras/imprimirinfogeneral/37025), registro 37025. La [ficha cartográfica asociada](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37025) indica trámite de depósito en el Registro Administrativo de Instrumentos de Planeamiento Urbanístico el `2019-03-15`.
- Se conserva el inventario normal de proyectos habilitado y una entrada del PGM en el adaptador. No se asignan geometría ni fechas no presentes en la ficha. La consulta directa al SITEX desde el entorno local excedió el tiempo de respuesta durante esta investigación; la identificación del registro y el trámite constan en las páginas oficiales indexadas. La siguiente sincronización de proyectos debe confirmar la lectura directa de la ficha.

## Cobertura restante

- `licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas.
- `schedule.enabled: false`; `geocode.jitter_missing: false`.
- La captura cubre el tablero municipal público actualmente expuesto. No afirma cubrir anuncios ya retirados ni feeds generales provinciales/autonómicos.
