# Nerva: fuentes oficiales y cobertura

## Anuncios

- Web oficial municipal: https://www.nerva.es/es/
- Enlace municipal «Sede Electrónica»: https://www.nerva.es/es/sede-electronica.html
- Sede municipal (Gestiona/esPublico): https://nerva.sedelectronica.es/info.0
- Tablón oficial consultado: https://nerva.sedelectronica.es/board/
- La página del tablón tiene una lista de exposición activa y documentos públicos `/preview-document/<UUID>`. No se encontró en la página un enlace a archivo histórico, ni paginación adicional al final de la lista en esta lectura. No se consultó el BOP de Huelva general ni un servicio separado de contratación: no son espejos dedicados del tablón municipal.

## Captura en vivo

Ejecución el 2026-12-07 mediante `municipio.anuncios_runner.update`; el manifest apuntó `_output_dir` a `evidence/`.

- Estado: `ok`; 6 avisos, 0 clics de paginación, `truncated=false`, `complete=true`.
- Páginas/listados: una página del tablón (`/board/`). Los seis documentos enlazados exponen URL oficial de vista previa y UUID estable.
- Fechas de publicación expresas: 2026-11-30 (4 avisos), 2026-09-02 (1) y 2025-02-13 (1). No se expusieron fechas de fin.
- Metadatos incluidos por el sitio: título, descripción, expediente, procedimiento, categoría y fecha de publicación. Los seis registros indican categoría original «Anuncios»; cuatro indican «Procedimiento Genérico» y dos «Elecciones».
- Evidencia íntegra de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Cobertura: se captura todo lo que la página pública del tablón ofrece, sin filtro temático. La lectura no incluye documentos históricos que ya no aparezcan como expuestos. El sitio muestra una antigüedad de 2025 en uno de los elementos aún publicados; no anuncia un archivo histórico navegable.

## Planeamiento / proyectos

- Transparencia municipal, indicador de usos del suelo: https://www.nerva.es/es/gobierno-abierto/portal-transparencia/resultados-de-transparencia/Usos-y-destinos-del-suelo/
- Plataforma oficial de consulta de instrumentos: http://ws041.juntadeandalucia.es/medioambiente/situadifusion/pages/documentosCompartir.jsf (el enlace municipal aporta una consulta parametrizada para Nerva, código INE 21052).
- Publicación oficial de aprobación definitiva del PGOU: https://www.juntadeandalucia.es/boja/2018/5/6 (BOJA n.º 5, 2018-01-08; expediente CP-111/2013).

El adaptador emite el PGOU como registro de planeamiento acreditado por la resolución. Es un inventario del instrumento publicado y no un inventario dinámico exhaustivo de cambios posteriores; no se verificó un feed municipal público que liste todas las modificaciones. La resolución de aprobación deja ámbitos y disposiciones en suspenso, así que no se interpreta como cobertura geométrica ni como afirmación de que todo el plan esté vigente. `publication_ready=false`, sin geometría inferida.

## Configuración y comprobación

- Avisos: `anuncios.enabled=true`, `anuncios.board_url=https://nerva.sedelectronica.es/board/`; utiliza el lector Gestiona compartido.
- Planeamiento: `proyectos.enabled=true` por la publicación oficial del PGOU.
- Licencias y agenda: desactivadas; `geocode.jitter_missing=false`.
- El lector requirió `insecure_ssl=true` para la sede, cuyo certificado/cadena presenta problemas de validación en este entorno. La captura pública se completó sin autenticación.
- Prueba determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_nerva` (2 pruebas, OK), incluida paginación simulada y un aviso no urbanístico.
