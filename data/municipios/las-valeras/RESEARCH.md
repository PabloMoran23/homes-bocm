# Las Valeras: fuentes y captura municipal

Revisado el 2026-12-06. La captura usa exclusivamente lectura pública anónima.

## Tablón y boletines municipales

- Tablón oficial Gestiona: <https://ayuntamientolasvaleras.sedelectronica.es/board/>.
- Sede oficial: <https://ayuntamientolasvaleras.sedelectronica.es/info.0>.
- Web municipal alojada por Diputación de Cuenca: <https://lasvaleras.dipucuenca.es/>. Su enlace «Tablón de anuncios» conduce a la misma sede Gestiona, por lo que no es una segunda fuente.
- La sede muestra un listado actual, sin enlace visible a archivo histórico y sin control de paginación en la página revisada. No se encontró una hemeroteca municipal separada.
- Se utiliza el lector compartido Gestiona para recorrer el listado y el adaptador solo añade los PDF que cada página oficial de vista previa expone en un `iframe`. Se conserva también la URL de vista previa del documento.
- No se añadieron el BOP general de Cuenca ni el Perfil del Contratante/PLACE: no son tablones municipales ni archivos municipales dedicados. El tablón genérico de la Junta de Castilla-La Mancha tampoco es un espejo dedicado del ayuntamiento.

## Captura en vivo

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`:

- Resultado: `status=ok`, 2 filas, 0 clics de paginación, `truncated=false`, estado `complete=true`.
- Páginas consultadas: el tablón (`/board/`) y las dos vistas previas oficiales de documento; ambas vistas exponen un PDF público embebido. No había página adicional en el tablón.
- Evidencia conservada en `evidence/`: `board.html`, `preview-afe7e4e0.html`, `preview-33fbf340.html`, `anuncios.jsonl` y `anuncios_state.json`.

Avisos obtenidos, sin filtrar por materia:

| Fecha de publicación | Título | Expediente | Procedimiento | Categoría |
| --- | --- | --- | --- | --- |
| 2026-12-04 | AUTORIZACIÓN PARA LA EJECUCIÓN DE TRABAJOS PREVENTIVOS CONTRA INCENDIOS FORESTALES EN FINCAS PARTICULARES. AYUNTAMIENTO DE LAS VALERAS | 797/2026 | Licencias Urbanísticas | Anuncios |
| 2025-01-28 | COMUNICACIÓN RELACIÓN DEFINITIVA DE CANDIDATOS A JURADOS AUDIENCIA PROVINCIAL DE CUENCA | 131/2025 | Procedimiento Genérico | Anuncios |

Ambas filas conservan descripción y URL de vista previa; no se publica fecha de fin. Los PDF están enlazados en `adjuntos` con título tomado del `iframe` de la vista previa. El aviso de jurados es una publicación no urbanística y se mantiene en la captura.

## Planeamiento y proyectos

El inventario oficial del Ministerio identifica para el código INE 16903 las Normas Subsidiarias de 1993 en su base de planeamiento municipal (actualización indicada: 2024-05-31): <https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_Castilla-La-Mancha.pdf#page=11>. El portal regional de Urbanismo publica documentos de expedientes de la Comisión Provincial, por ejemplo el acuerdo sobre una vivienda de guarda en Valeria-Las Valeras: <https://urbanismo.castillalamancha.es/sites/default/files/expedientes/punto_4.6_las_valeras.pdf>.

Estas fuentes acreditan documentos y el planeamiento base, pero no se verificó un feed municipal público, actualizado y completo de proyectos/actuaciones urbanísticas de Las Valeras. Por eso `proyectos.enabled=false`. Las licencias y el calendario también permanecen desactivados; no se infieren geometrías ni fechas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_las_valeras` ejecutado correctamente: 3 pruebas. Incluye la conservación de un aviso no urbanístico, recorrido de una segunda página sintética con ID estables y extracción de un enlace PDF absoluto desde una vista previa.
