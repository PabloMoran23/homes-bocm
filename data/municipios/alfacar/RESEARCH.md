# Alfacar — INE 18011

## Fuentes y cobertura

- Tablón oficial electrónico: https://alfacar.sedelectronica.es/board/
- Sede municipal, que enlaza al mismo tablón: https://alfacar.sedelectronica.es/info.0
- Web del Ayuntamiento: https://ayuntamientodealfacar.es/
- Servicio municipal «Obras y Urbanismo» de la sede: https://alfacar.sedelectronica.es/citizen-service/906166d6-feb3-4296-a805-7e7ba43f2669

La sede se identifica como Gestiona de esPublico. El lector compartido lee el listado completo y pulsa «Mostrar más» conservando la sesión. La lectura real visitó la portada `/board/` y realizó una petición AJAX de continuación (dos lotes de resultados en total). El listado terminó sin truncamiento. No se encontró un acceso separado a un archivo histórico del tablón; la propia lista observada incluye publicaciones con fecha de 2010. La web municipal remite al tablón de la sede y no mostró un segundo tablón o boletín municipal dedicado.

Captura local verificada con `municipio.anuncios_runner.update` usando `manifest._output_dir = evidence/`: 26 avisos, `clicks: 1`, `truncated: false`, `complete: true`. Evidencia conservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Categorías originales observadas: Ordenanzas y reglamentos (13), Empleo Público (9), Anuncios (3) y Urbanismo (1). Procedimientos originales: Otros (15), Selecciones de Personal y Provisiones de Puestos (9), Acceso a la Información Pública (1) y Subvenciones Solicitadas a Otra Administración (1). Todos los 26 registros tienen enlace oficial al documento y categoría/procedimiento. La fecha de publicación está disponible en los 26: rango observado 2010-12-30 a 2026-12-03. No se publicó fecha de fin en ninguno. Se capturaron también avisos ajenos al urbanismo (empleo, ordenanzas, anuncios y subvención) sin aplicar filtros.

El portal del Ayuntamiento enlaza también el Perfil del contratante en https://alfacar.sedelectronica.es/contractor-profile-list. Es un servicio de contratación separado, no un tablón municipal de avisos; queda fuera del alcance de esta captura. El Boletín Oficial de la Provincia de Granada es un boletín provincial general, no un espejo municipal dedicado, y también queda fuera del alcance.

## Planeamiento y otras capacidades

El PGOU de Alfacar cuenta con publicaciones oficiales localizables en BOJA, por ejemplo https://www.juntadeandalucia.es/boja/2008/244/19. La Junta ofrece SITU@ como consulta de planes aprobados y en tramitación (https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf), pero en esta investigación no se verificó un inventario municipal consultable y estable de expedientes con el que construir una captura normal de proyectos. Por ello `proyectos.enabled: false`; la publicación de asuntos urbanísticos que aparezcan en el tablón queda incluida en anuncios. La fuente municipal no mostró un registro público fiable de licencias concedidas, así que `licencias.enabled: false`.

Configuración adicional: `schedule.enabled: false` y `geocode.jitter_missing: false`. Comunidad autónoma Andalucía, provincia Granada e INE `18011`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alfacar -v`: 3 pruebas correctas. Cubren la conservación de categoría y procedimiento de un aviso no urbanístico, paginación con dos lotes del lector compartido y delegación del adaptador al lector común.
