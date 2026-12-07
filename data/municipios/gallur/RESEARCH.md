# Gallur — INE 50118

## Fuentes oficiales y captura

- [Tablón de anuncios de la sede electrónica](https://gallur.sedelectronica.es/board/) — Gestiona. Se usó `municipio.gestiona_board.read_board`, que mantiene la sesión y sigue la paginación Wicket «Mostrar más». En la captura del 6 de diciembre de 2026: 63 anuncios, 3 peticiones de continuación, todas las filas visibles recorridas.
- [Archivo municipal Tablón Municipal](https://gallur.es/categoria/tablon-municipal/) — archivo dedicado del Ayuntamiento, separado del tablón vigente. Se recorrieron sus siete páginas (61 publicaciones; páginas 1–7, diez entradas por página salvo la última con una). También se leyó cada permalink para obtener los enlaces documentales disponibles: 74 adjuntos en total. La paginación usa el enlace oficial «Siguiente».
- [Página de inicio de la sede](https://gallur.sedelectronica.es/info.0) enlaza el tablón de la sede. El sitio municipal presenta el archivo como «Tablón Municipal»; ambos feeds se conservan en su unión sin filtrar por asunto.

## Resultado y metadatos

La captura real escribió 124 avisos: 63 del tablón Gestiona y 61 del archivo del sitio municipal. Los 124 traían fecha publicada explícita: Gestiona de `2009-12-31` a `2026-11-23`; el archivo de `2023-02-20` a `2026-11-23`. Gestiona aporta título, URL de documento, expediente, procedimiento, categoría, descripción y fecha cuando aparecen en sus columnas. El archivo aporta permalink, título, fecha, la categoría original `Tablón Municipal`, texto de resumen y 74 enlaces a documentos.

El origen específico se conserva en `fuente_captura` (`sede_gestiona` o `archivo_tablon_municipal`). La salida del pipeline deja las 124 filas con `clase: pendiente`, sin reglas editoriales. Todos los ID son estables y únicos por fuente/documento o permalink. `anuncios_state.json` reportó `complete: true`, 124 filas y 10 pasos de paginación combinados (7 páginas de archivo y 3 continuaciones Gestiona). No hubo fallos ni límites.

El BOP de Zaragoza y el perfil independiente de contratación no se incorporan como feeds generales. Una publicación municipal enlazada desde el tablón se conserva como aviso del tablón; esto no extiende el alcance a otros contenidos del boletín o de contratación. La inspección del archivo no encontró una fuente fiable dedicada al inventario de planeamiento: `proyectos.enabled` queda desactivado. Licencias y calendario también quedan desactivados, y no se sintetizan coordenadas.

## Validación reproducible

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_gallur` pasó: 2 pruebas, incluido un aviso de padrón no urbanístico y el enlace de paginación a página 2. La captura se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando al directorio `evidence/` de este trabajo; devolvió `status: ok`, `rows: 124`, `truncated: false`. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
