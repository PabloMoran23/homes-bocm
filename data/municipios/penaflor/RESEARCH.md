# Peñaflor (41074): fuentes y cobertura

Captura revisada el **5 de diciembre de 2026** mediante acceso público de solo lectura.

## Anuncios municipales

- **Fuente oficial:** [eTablón electrónico de edictos del Ayuntamiento](https://sede.penaflor.es/tablon-1.0/do/entradaPublica?ine=41074). La web municipal enlaza el mismo tablón como «eTablón». El listado publica el asunto/extracto, categoría («DescripciónAsunto»), fecha, caducidad, origen, referencia y acceso al edicto PDF. La portada de la sede también enlaza el tablón.
- **Recorrido:** se visitaron las dos páginas enlazadas del listado, con 10 y 3 filas. La segunda página apunta de vuelta a la primera; el lector usa el rango de filas/índice de página para evitar ese bucle. Resultado: **13 edictos únicos**, 13 PDF oficiales descargables, `clicks=1`, `truncated=false` y `complete=true`.
- **Identidad y datos:** IDs estables `penaflor-edict-41074-{referencia}`. Las 13 filas aportan fecha de publicación y caducidad explícitas; todas aportan categoría. Dos indican origen (`ALCALDE`/`ALCALDIA`); 11 no lo indican. Cuatro asuntos incluyen expediente reconocible. El tablón no facilita un campo separado de procedimiento. El resumen del anuncio se conserva como descripción y cada PDF se conserva como adjunto.
- **Fechas publicadas:** 27-01-2026 a 01-12-2026. **Caducidades:** 05-12-2026 a 31-12-2027. Categorías observadas: 6 «CONVOCATORIAS PERSONAL», 5 «INFORMACIÓN PÚBLICA» y 2 «ANUNCIO PARA GENERAL CONOCIMIENTO». No se aplican filtros de categoría, palabras o fecha.
- **Archivo:** no se encontró un enlace o pestaña a un archivo histórico separado. La página sí ofrece filtros de fechas: el intervalo amplio 01-01-1900–31-12-2099 informa el mismo total de 13 filas; el intervalo 2025 muestra el mensaje de que no hay elementos. La captura cubre el listado público completo que expone el tablón en esta consulta; no se atribuye cobertura a un archivo histórico que la sede no ofrece como listado distinto.
- **Evidencia local:** [`evidence/anuncios.jsonl`](../../../evidence/anuncios.jsonl), [`evidence/anuncios_state.json`](../../../evidence/anuncios_state.json), [`evidence/board-page-1.html`](../../../evidence/board-page-1.html), [`evidence/board-page-2.html`](../../../evidence/board-page-2.html), [`evidence/board-date-search-all.html`](../../../evidence/board-date-search-all.html), [`evidence/board-date-search-2025.html`](../../../evidence/board-date-search-2025.html), y `evidence/edict-{referencia}.pdf` para cada una de las 13 filas.

La Sede enlaza el [Boletín Oficial de la Provincia de Sevilla](https://bopsevilla.dipusevilla.es/) y la [Sede Electrónica de Contratación Local](https://sedeelectronicadipusevilla.es/LicytalSede/jsp/index.faces?cif=P4107400F). Son, respectivamente, un boletín provincial general y un servicio de contratación independiente; no son tablones o archivos municipales dedicados, así que se documentan como enlaces útiles y no forman parte de esta captura municipal.

## Planeamiento y licencias

- La web municipal enlaza [PBOM Peñaflor](https://www.penaflor.es/es/PBOM.html), cuyo enlace conduce al sitio documental dedicado [nuevoplandepeñaflor.es](https://xn--nuevoplandepeaflor-z0b.es/). La página oficial lista cuatro documentos de fases del PBOM; se guardan en la salida de proyectos con sus títulos y enlaces originales. Los enlaces de planos usan Dropbox, tal como los publica el sitio enlazado por el Ayuntamiento.
- Los documentos no aportan fechas de publicación verificables ni geometría asociada en el inventario; los registros llevan `publication_ready=false` y `geometry_status=unavailable`. Esto confirma una fuente de planeamiento para la salida normal, pero no una publicación georreferenciada lista para Radar.
- No se verificó un registro público municipal de licencias concedidas: `licencias.enabled=false`. No se verificó un calendario operativo de obras/contratos: `schedule.enabled=false`. No se infieren fechas ni coordenadas; `geocode.jitter_missing=false`.
- Evidencia conservada: [`evidence/proyectos.jsonl`](../../../evidence/proyectos.jsonl) y [`evidence/pbom-inventory.html`](../../../evidence/pbom-inventory.html).

## Validación

Pruebas deterministas ejecutadas con el intérprete municipal indicado:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_penaflor -v
Ran 3 tests — OK
```

Incluyen una noticia de Alcaldía ajena a urbanismo, paginación de dos páginas y preservación de filas recuperadas cuando falla una página posterior. La captura local se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`; devolvió 13 filas, un clic de paginación y `truncated=false`.
