# Espera (11017): fuentes oficiales

## Cobertura de anuncios

La captura incluye la unión deduplicada de dos tablones oficiales:

1. Archivo del tablón del sitio municipal: <https://www.espera.es/ayuntamiento/tablon-de-anuncios>. El sitio ofrece un archivo paginado con enlaces de páginas y de página final (`start=260` en la lectura comprobada). El adaptador recorrió las 27 páginas y capturó los enlaces individuales de los anuncios, sin filtrar por materia. Se conservaron título, URL del documento/artículo y fecha de publicación cuando aparecía en el listado.
2. Tablón electrónico de edictos de la sede del Ayuntamiento, con soporte de EPICSA/Diputación de Cádiz: <https://sede.espera.es/edictos/publico?idOrgan=19>. La página explica que es titularidad del Ayuntamiento y que contiene las publicaciones municipales. Captura referencia, título, URL de detalle, PDF descargable, publicación y finalización. No es Gestiona.

La página informativa institucional del tablón electrónico confirma su carácter oficial, acceso público y responsabilidad municipal: <https://sede.espera.es/web/espera/tablon-electronico-de-anuncios-y-edictos>. El sitio del Ayuntamiento también ofrece sus páginas de archivo de forma pública. Se excluyeron el BOP Cádiz general y las plataformas separadas de contratación: no son feeds del tablón municipal. Se citan para contexto, pero su ausencia no reduce la cobertura de este tablón.

## Lectura local comprobada

Prueba y captura efectuadas con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:

- `python -m unittest municipio.test_espera`: 2 tests, OK. Cubren la paginación del archivo con avisos de más de una materia y una publicación no urbanística del tablón de la sede, incluyendo fechas y enlaces de adjuntos.
- `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`: `status=ok`, 275 anuncios, 26 transiciones de página, `truncated=false` y `complete=true`.
- Composición: 264 registros del archivo web y 11 edictos de la sede; la deduplicación usa identidad estable por artículo municipal o referencia del edicto. Se encontraron 265 fechas de publicación explícitas; los registros sin fecha permanecen vacíos. Los 11 edictos exponen también fecha de finalización. No se asignaron categorías ni procedimientos ausentes en las listas consultadas. La captura queda marcada `pendiente` para clasificación posterior.
- Evidencia local del resultado: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La sede electrónica presenta en la consulta pública comprobada una página de edictos vigentes con referencias y PDF; no expone en esa vista un archivo paginado. El archivo histórico amplio disponible es el del sitio municipal, recorrido completo hasta su enlace final. Si una página web no responde, repite destino o deja de exponer filas, el adaptador marca `truncated=true`.

## Planeamiento y otras salidas

El menú del Ayuntamiento enlaza el Plan Básico de Ordenación Municipal, pero no se verificó un inventario legible y estable de publicaciones/expedientes de planeamiento; por eso `proyectos.enabled=false`. La captura general de anuncios sí conserva los avisos municipales de planeamiento que aparecen en los tablones. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false` según el alcance requerido.
