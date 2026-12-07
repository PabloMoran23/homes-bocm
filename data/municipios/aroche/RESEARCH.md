# Aroche — INE 21008

Verificación de fuentes y captura en vivo: 2026-12-06. La captura pública se hizo
con `municipio.anuncios_runner.update` y el lector Gestiona compartido. La salida
local está preservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Tablón municipal y cobertura

- https://aroche.es/ — página municipal oficial; enlace «Sede Electrónica» a la
  sede municipal. También separa «Perfil del Contratante», noticias y el mapa
  urbano, que no se tratan como tablones de anuncios.
- https://aroche.sedelectronica.es/ — sede oficial Gestiona. Expone «Tablón de
  anuncios» como servicio público municipal.
- https://aroche.sedelectronica.es/board/ — listado oficial consultado. El lector
  encontró una página, 6 filas y ningún control «Mostrar más»; no hizo clics y
  `anuncios_state.json` registra `complete: true`. No se encontró paginación,
  vínculo a un archivo público de anuncios ni otro listado municipal dedicado.
- La sede enlaza además una sección llamada «Archivo», pero al abrir el enlace
  público redirige a una pantalla «Identificación electrónica» que exige
  identificarse. No es un archivo público de anuncios y no se intentó acceder con
  credenciales.
- La portada de la sede muestra tres anuncios recientes, ya incluidos en el
  listado completo. No se cuenta como fuente adicional ni como archivo.
- El perfil de contratante está fuera de la captura del tablón. Tampoco se añade
  el BOP general de Huelva ni otros servicios provinciales independientes; no se
  identificó una réplica oficial dedicada a los anuncios de Aroche alojada por la
  Diputación.

Resultado real: **6 anuncios**, todos con ID estable Gestiona y enlace público a
su documento de vista previa. El listado observado incluye contratos, licencia
ambiental, selección de personal, edicto de cobranza y convenio; no se aplican
filtros temáticos. La categoría publicada es `Anuncios` en los seis registros.
Los procedimientos originales se conservan: `Contrataciones Patrimoniales`,
`Licencias de Actividad`, `Selecciones de Personal y Provisiones de Puestos`,
`Disposiciones Normativas` y `Colaboración y Delegación de la Gestión
Recaudatoria`. Hay fechas explícitas de publicación entre 2023-11-30 y
2026-11-23; ninguna fecha de fin fue expuesta en las filas. Los registros incluyen
expediente, título, descripción y URL `preview-document`; no se inventan fechas ni
se extraen adjuntos adicionales no expuestos en el listado.

## Planeamiento y licencias

https://aroche.es/index.php?item=1 — el portal municipal describe un plano urbano
con referencias catastrales; es cartografía de consulta, no un registro de
expedientes o feed de proyectos verificable. La sede puede publicar avisos de
urbanismo, que permanecen incluidos en la captura general de anuncios. Por ello
`proyectos.enabled: false`. No se verificó un registro público de licencias
concedidas; `licencias.enabled: false`. La página del área de urbanismo identifica
el contacto municipal, pero no ofrece un inventario de actuaciones. La contratación
separada no se incorpora al capturador de anuncios.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_aroche -v`: 2 pruebas correctas. Cubren un aviso de
  selección de personal con categoría, procedimiento, fecha, expediente y URL; y
  una respuesta de dos páginas procesada hasta el final.
- Captura real mediante `municipio.anuncios_runner.update`: `status: ok`, 6 filas,
  0 clics, `truncated: false`; estado completo. Los seis registros están marcados
  `clase: pendiente` por el pipeline.
- Evidencia capturada en `evidence/anuncios.jsonl` y
  `evidence/anuncios_state.json` dentro de este lote local.
