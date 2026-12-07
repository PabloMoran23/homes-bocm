# Sumacàrcer (46236): fuentes y cobertura

Investigación y captura verificadas el 2026-12-07. El adaptador consulta el tablón público Gestiona del Ayuntamiento:

- Tablón oficial (fuente primaria y URL configurada): https://sumacarcer.sedelectronica.es/board/
- Sede electrónica: https://sumacarcer.sedelectronica.es/info.0
- Web municipal: https://www.sumacarcer.es/

La ficha pública de la sede identifica el apartado «Tauler d'anuncis» y lista los anuncios municipales. La ruta directa `/board/` responde públicamente y presenta el listado oficial. El lector compartido Gestiona sigue la paginación Wicket «Mostrar más» cuando está presente, conserva todas las categorías y usa URLs estables de vista previa documental. La página examinada no contenía enlace «Mostrar más» ni otro control de archivo/paginación: expuso tres registros, que el lector capturó en la única página. La URL raíz y `/info.0` dieron bucle de redirección al cliente HTTP usado; esto no impidió leer directamente el tablón.

## Captura local

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Resultado: `status=ok`, 3 registros, 0 clics de paginación, `truncated=false`, estado completo. El archivo de evidencia es `evidence/anuncios.jsonl` y el resumen está en `evidence/anuncios_state.json`.

| Anuncio | Publicación | Categoría | Procedimiento | Expediente | URL documental |
|---|---|---|---|---|---|
| Edicte aprovació padró IAE | 2026-07-02 | Anuncis | Col·laboració i Delegació de la Gestió Recaptatòria | 1/2026 | https://sumacarcer.sedelectronica.es/preview-document/f4b2d36d-5f0e-400d-8d43-42655eda0385 |
| Anunci obertura piscina municipal any 2026 | 2026-06-22 | Anuncis | Serveis Públics | 551/2026 | https://sumacarcer.sedelectronica.es/preview-document/d26d59ec-e6eb-4476-a1b4-eb7ef8371c85 |
| Edicte aprovació padró IBI urbana i rústica | 2026-06-15 | Ordenances i reglaments | Col·laboració i Delegació de la Gestió Recaptatòria | 1/2026 | https://sumacarcer.sedelectronica.es/preview-document/bb8a80fa-fc6a-4e3b-8585-4e8a8e4e3475 |

La sede muestra categoría, procedimiento, expediente, descripción y fecha de publicación para los tres. No muestra fecha de fin en las filas. Los registros quedan pendientes de clasificación compartida; no se filtraron por tema.

## Alcance y límites

El feed cubierto es el tablón municipal Gestiona vigente completo que expone la sede. No se halló un archivo público diferenciado ni un segundo espejo municipal oficial. El BOP de València publica anuncios municipales, pero es el boletín provincial general y no un archivo dedicado a Sumacàrcer; queda fuera del alcance conforme a la definición del proyecto. La Plataforma de Contratación del Sector Público también es un servicio separado, y queda fuera de esta captura. Se mantienen como enlaces de referencia, no como fuentes que hagan incompleto el tablón:

- Boletín Oficial de la Provincia de València: https://bop.dival.es/
- Perfil de contratante: https://contrataciondelestado.es/

No se verificó un feed municipal fiable de planeamiento: el catálogo de trámites de la sede enumera el área de Urbanismo y Vivienda, pero no es un inventario de planes, publicaciones urbanísticas o proyectos. Por ello `proyectos.enabled=false`. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false` permanecen configurados.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sumacarcer` ejecutó 2 pruebas correctamente. Incluyen un anuncio general/tributario (no urbanístico) y una lectura determinista de dos páginas mediante el lector compartido.
