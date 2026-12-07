# Belorado (INE 09048) — investigación de anuncios

Verificación en vivo: 2026-12-06. Captura anónima y de solo lectura completada desde los dos listados oficiales municipales. La salida local está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; el estado dice `complete: true`.

## Fuentes oficiales recorridas

- Tablón de anuncios Gestiona: <https://belorado.sedelectronica.es/board/>. HTTP 200. Se recorrieron la página inicial y cuatro respuestas «Mostrar más»; 43 avisos únicos, sin truncamiento. Los enlaces de documento apuntan a `https://belorado.sedelectronica.es/preview-document/{UUID}`. En los 43 registros, la sede proporciona fecha de publicación, expediente, procedimiento y descripción. Categorías disponibles: `Anuncios` (41), `Bandos` (1) y `Ordenanzas y reglamentos` (1). Las fechas observadas van de 2026-12-04 a 2026-12-06.
- Archivo dedicado «Tablón de anuncios» del sitio municipal: <https://www.aytobelorado.org/anuncios>. HTTP 200; se visitaron sus nueve páginas `?page=0` a `?page=8`, siguiendo el paginador visible. Se extrajeron 89 entradas únicas enlazadas a páginas municipales `/noticias/`; las 89 tienen fecha explícita, con rango 2013-09-26 a 2026-10-02. El archivo no expone en sus tarjetas expediente, procedimiento ni categoría. Se conservó su URL de detalle como enlace fuente. Las entradas repetidas como «Leer más» se excluyen como enlaces duplicados a la misma entrada.
- Unión resultante: 132 avisos con IDs estables y únicos: 43 documentos Gestiona y 89 noticias del archivo web. No se aplican filtros de tema, tipo ni antigüedad. La clasificación de todos queda `pendiente` para el pipeline común.

Ambas fuentes respondieron durante la captura, todas las páginas enlazadas fueron recorridas y ninguna lista indicó páginas adicionales; no hay una brecha de cobertura observada. El BOP de Burgos general y el perfil de contratación son servicios separados y no se suman como tablones municipales. Enlace útil al perfil oficial: <https://belorado.sedelectronica.es/contractor-profile-list>.

## Planeamiento y otros pasos

La página municipal de Urbanismo (<https://www.aytobelorado.org/urbanismo>) ofrece «Normas urbanísticas», ortofoto y planos de redes, pero no un registro público fiable de proyectos o expedientes de planeamiento; por eso `proyectos.enabled: false`. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` están en `false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_belorado`: 2 pruebas pasaron, incluida una noticia ajena a urbanismo y el reconocimiento del paginador de varias páginas.
- Captura viva con `municipio.anuncios_runner.update` y `manifest._output_dir` dirigido a `evidence/`: `status=ok`, 132 avisos, 12 solicitudes de continuación combinadas entre el tablón y ocho páginas siguientes del archivo, `truncated=false`.
