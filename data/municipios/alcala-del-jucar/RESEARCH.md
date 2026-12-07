# Alcalá del Júcar: fuentes y captura

## Tablón municipal

- Fuente principal: [Tablón de anuncios electrónico (Sedipualba)](https://alcaladeljucar.sedipualba.es/tablondeanuncios/default.aspx).
- Archivo/certificados de publicaciones: [listado de publicaciones finalizadas](https://alcaladeljucar.sedipualba.es/tablondeanuncios/default.aspx?pub=false), accesible desde “Obtener certificados de publicación”. Incluido porque es un archivo oficial del mismo tablón.
- RSS oficial: [Suscripción RSS](https://alcaladeljucar.sedipualba.es/tablondeanuncios/tablon_rss.aspx); consultado como alternativa de descubrimiento. El HTML de listado ofrece la paginación completa y los detalles enlazan documentos descargables, así que el lector recorre ambas listas HTML.
- El listado es general y contiene toda materia. Se conservaron todos los avisos, incluidas ofertas de empleo, listas, subvenciones, asuntos electorales, presupuestarios, expropiación y consultas públicas, sin filtro temático.
- Se identificó el [tablón del sitio municipal](https://alcaladeljucar.es/tablon-de-anuncios/) como enlace informativo que remite a la sede. No se halló un segundo tablero municipal independiente.
- El BOP de Albacete y el perfil de contratante son fuentes distintas, no incluidos como feeds municipales: [BOP Dipualba](https://www.dipualba.es/bop/) y [perfil de contratación](https://contrataciondelestado.es/).

## Planeamiento

No se encontró un feed oficial municipal verificable de planeamiento que permita captura completa y recurrente. La web municipal reúne normativa y enlaces/documentos sueltos; los anuncios de información pública relativos a planeamiento sí quedan capturados desde el tablón general. Por ello `proyectos.enabled=false`. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` se mantienen desactivados.

## Captura de referencia

Captura ejecutada el 2026-12-06 con `municipio.anuncios_runner.update` y `manifest._output_dir` dirigido a `evidence/`. Resultado: 619 anuncios únicos, 22 páginas visitadas (2 vigentes y 20 del archivo; `clicks=20` postbacks) y 619 fichas abiertas; `truncated=false`. Los anuncios vigentes y el archivo se deduplican por el código numérico oficial. Identidad estable: código de anuncio de Sedipualba, prefijado por `02007`.

La captura preservada está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Todos los 619 registros tienen fecha de publicación documentada (rango 2015-08-05 a 2026-12-04); 579 incluyen fecha final. Se recuperaron 610 avisos con enlaces a adjuntos. En páginas de detalle aparecieron 34 valores con etiqueta de expediente y 25 con etiqueta de procedimiento; no apareció categoría o descripción estructurada. Campos ausentes quedan vacíos. La fuente anota, además, sellos horarios explícitos en varias fichas, aunque el lector no normaliza ese dato actualmente.

## Cobertura/limitaciones

La sede lista publicaciones públicas; el RSS es una vista auxiliar y no sustituye al archivo. El listado histórico requiere postback ASP.NET y mantiene la cookie de sesión. La lectura verificada completó ambas vistas sin fallo ni truncamiento; cualquier fallo posterior de página/detalle o el límite de páginas se informa mediante `truncated`. La plataforma no ofrece en la lista un campo de categoría/procedimiento para cada publicación.
