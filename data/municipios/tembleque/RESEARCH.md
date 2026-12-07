# Tembleque — INE 45166

Verificación en vivo: 2026-12-06. La captura oficial de anuncios produjo cuatro
avisos; todos se conservan como `pendiente` para clasificación posterior.

## Tablones y cobertura

- [Administración y Gestión del Ayuntamiento](https://www.ayuntamientodetembleque.es/ayuntamiento/administraci%C3%B3n-y-gesti%C3%B3n)
  enlaza el tablón virtual general y un tablón específico de Bandos. La página
  indica que ambos son tablones virtuales de la sede electrónica municipal y que
  permiten consultar entradas antiguas mediante «Mostrar más».
- [Tablón general de la sede](https://tembleque.sedelectronica.es/board/): HTTP
  200; una página leída por `municipio.gestiona_board.read_board`, cero clics de
  paginación, cuatro filas y `truncated=false`. No se encontró un control de
  página siguiente en la respuesta viva. La fila más antigua que devuelve esta
  lectura es un acta de 2011, por lo que la lista expone también archivo antiguo.
- [Tablón municipal de Bandos](https://tembleque.sedelectronica.es/board/974e6d5e-f59b-11de-b600-00237da12c6a/):
  HTTP 200; una página, dos filas. Las dos también aparecen en el tablón general;
  se verificó la unión sin duplicados (cuatro avisos). No hay un tercer tablón
  municipal enlazado desde la página oficial revisada.

La captura del tablón general está preservada en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`. El estado indica cuatro filas completas y cero
clics. Fechas de publicación expresas: 2026-10-25, 2026-10-16, 2025-01-14 y
2011-06-27. Se preservan categoría, título/descrición, expediente, procedimiento
y URL oficial de vista previa del documento. Los datos originales incluyen dos
avisos de categoría `Edicts`, uno `Public announcements` y un acta de `Governing
Bodies`; no se filtró por materia. No se halló un enlace de adjunto distinto de
la vista previa oficial de cada documento.

No se captura el [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/webEbop/),
que es un boletín provincial general, ni la Plataforma de Contratación del Sector
Público: la web municipal informa que su perfil de contratante está allí desde
2019. Son fuentes independientes, no tablones municipales ni archivos de una
edición municipal. Son referencias útiles para ampliar una consulta, pero no
constituyen faltantes de esta captura.

## Planeamiento y proyectos

La web municipal [Áreas y Servicios](https://www.ayuntamientodetembleque.es/ayuntamiento/%C3%A1reas-y-servicios)
describe objetivos de suelo industrial, pero no ofrece un inventario actualizable
de proyectos urbanísticos con expedientes. La Junta de Comunidades mantiene
[planeamiento municipal](https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal)
y [acuerdos de expedientes de urbanismo](https://urbanismo.castillalamancha.es/acuerdos-expedientes),
además de archivos de comisiones con asuntos de Tembleque. Estos son registros y
documentación regionales de planeamiento; no se verificó que constituyan un
inventario municipal completo y vigente de proyectos en ejecución. Por ello
`proyectos.enabled` permanece en `false`; no se genera una salida normal de
proyectos a partir de anuncios ni de una selección de documentos regionales.
`licencias.enabled` y `schedule.enabled` también quedan desactivados, y no se
añaden coordenadas ni jitter.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_tembleque -v`:
  1 prueba correcta. Comprueba un aviso no urbanístico, metadatos publicados y
  recorrido de una segunda página del lector Gestiona.
- Captura real mediante `municipio.anuncios_runner.update` con
  `manifest._output_dir` establecido en el directorio `evidence/`: `status=ok`,
  cuatro filas, cero clics, `truncated=false`.
