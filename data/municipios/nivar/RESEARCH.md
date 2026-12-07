# Nívar — INE 18144

Verificación y captura en vivo: 2026-12-06.

## Tablón oficial y alcance

- [Tablón de anuncios de la sede electrónica](https://ayuntamientodenivar.sedelectronica.es/board/) — HTTP 200. Es el tablón oficial de Gestiona; la portada oficial [Inicio](https://ayuntamientodenivar.sedelectronica.es/info.0) enlaza el mismo tablón y muestra sus avisos. El lector compartido Gestiona abre la sesión y recorre el control «Mostrar más» cuando está presente. En la lectura verificada el tablón tenía una página, no mostró control de paginación y devolvió **2 avisos**, sin truncamiento.
- [Portal municipal](https://ayuntamientodenivar.com/) — punto de entrada municipal. La sede enlaza «Urbanismo y Vivienda», pero no se verificó allí un índice público estable de proyectos o instrumentos con expedientes y fechas explícitas. Por eso `proyectos.enabled` queda desactivado; no se sustituyó el feed de planeamiento con anuncios aislados.
- [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) — fuente provincial útil para consultar publicaciones municipales, pero no es el tablón municipal ni un archivo dedicado a Nívar; queda fuera de esta captura. La sede muestra enlaces al perfil de contratante, pero no se encontró un espejo del tablón o archivo municipal dedicado en ese servicio.

No se observó en la sede un archivo público separado del tablón ni una página histórica adicional enlazada desde el board. La cobertura corresponde a los avisos expuestos en el tablón municipal en la fecha de captura; no incluye el BOP general, el perfil de contratante independiente ni otros feeds provinciales.

## Resultado y metadatos

La captura se ejecutó por `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Visitó el board oficial: una carga inicial, **0 clics de paginación**, 2 avisos y `truncated: false` (`complete: true`). Evidencia local en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

1. «Publicación BOP. Día 25.11.2026. Provisión de Puesto de Técnico de Gestión de Obras.» — categoría original «Empleo Público»; procedimiento «Selecciones de Personal y Provisiones de Puestos»; expediente `647/2026`; descripción «Publicación Bases provisión de Puesto de Técnico de Gestión de Obras.»; publicación `2026-11-25`.
2. «Edicto Lista Cobratorias.» — categoría original «Anuncios»; procedimiento «Procedimiento Genérico»; expediente `175/2026`; descripción «Edicto Listas Cobratorias. Padrón Basura. Período 04/26.»; publicación `2026-10-08`.

Ambos tienen URL oficial de previsualización y UUID documental estable. Las dos filas son nuevas capturas en estado `pendiente`; no se infieren fechas de fin, ubicación, coordenadas ni fases. La ausencia actual de otras páginas es observada en la respuesta viva del tablón y no prueba que el board haya tenido históricamente solo estos avisos.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_nivar -v`: **2 pruebas pasan**, incluida una respuesta simulada de dos páginas con dos anuncios y la delegación del adapter al lector compartido. Captura en vivo: 2 avisos, completa según el tablón observado. Licencias y programación desactivadas; `geocode.jitter_missing` es falso.
