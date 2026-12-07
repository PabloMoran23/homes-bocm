# El Provencio: fuentes municipales

## Tablón oficial

- Sede electrónica y ficha con los avisos recientes: <https://elprovencio.sedelectronica.es/info.0>
- Tablón Gestiona leído por el lector compartido: <https://elprovencio.sedelectronica.es/board/>
- Enlace municipal a la sede: <https://www.elprovencio.com/sede-electronica/>
- Web municipal, con noticias y publicaciones recientes: <https://www.elprovencio.com/>

La sede identifica expresamente su sección como «Tablón de anuncios». El tablón usa esPublico Gestiona, por lo que `anuncios.enabled: true` y `anuncios.board_url` están configurados y se usa `municipio.gestiona_board.read_board` sin filtros por tema, categoría o fecha. La lectura del 2026-12-06 devolvió 16 registros en dos páginas (una carga «Mostrar más»), con `truncated: false`; la primera página y la carga adicional terminaron sin otra página expuesta. Todos los registros tienen URL de documento, título, fecha de publicación, expediente, procedimiento, categoría y descripción; no se expone fecha de fin. Las fechas documentadas en la captura van del 2026-08-14 al 2026-11-20. Se preservan categoría y procedimiento originales, y la clasificación queda pendiente.

La sede no ofreció en esta lectura un archivo histórico separado de avisos retirados; el lector informa sobre el tablón público vigente. La web municipal expone una lista de noticias recientes y sus páginas individuales. Está enlazada arriba como recurso útil, pero no se identificó allí un tablón de edictos ni un archivo oficial separado del tablón de sede. El BOP de Cuenca es un boletín provincial general (no un archivo municipal dedicado), y el perfil de contratación es un servicio independiente: no son feeds adicionales de este adaptador.

## Proyectos y licencias

No se encontró un inventario municipal fiable y consultable de proyectos urbanísticos con registros verificables; por ello `proyectos.enabled: false`. El tablón sí publicó documentación del POM y su evaluación ambiental estratégica (por ejemplo, los avisos de noviembre de 2026), que se recoge como anuncios ordinarios. No se convierte ese aviso en un registro de proyecto. `licencias.enabled: false` porque la sede publica formularios para solicitar licencias, no un registro público de licencias concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Evidencia y validación

La captura reproducible se guardó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Estado: `complete: true`, 16 filas, 1 clic de paginación. Fechas explícitas: 16/16; expediente: 16/16; procedimiento: 16/16; categoría: 16/16; descripción: 16/16; ID de documento: 16/16; fecha de fin: 0/16. No se encontró una denegación de acceso ni fallos de páginas.

Prueba ejecutada con el entorno del lote:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_el_provencio
Ran 2 tests ... OK
```

Las pruebas verifican un aviso ajeno a urbanismo, conservación de su fecha y enlace, y lectura de varias páginas hasta el final.
