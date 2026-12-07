# Balaguer — INE 25040

Verificación en vivo: 7 de diciembre de 2026. Captura local guardada en
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; inventario de
planeamiento en `evidence/proyectos.jsonl`.

## Tablones y cobertura

- [Tauler de la Seu Electrònica de la Paeria](https://balaguer.eadministracio.cat/board): tablón municipal eAdministració/Gestiona. Leído con el lector compartido, incluyendo sus páginas «Veure'n més». En la lectura verificada devolvió 21 avisos vigentes en 3 páginas; incluye categorías y procedimientos originales, expediente, descripción y enlace de vista previa del documento.
- [e-TAULER AOC de Balaguer](https://tauler.seu-e.cat/inici?idEns=2504040003): espejo oficial municipal enlazado desde la web de la Paeria. Su API pública informa 1.567 edictos en 157 páginas y `amagarHistoric: false`. Se recorrieron todas las páginas y se conservó el enlace estable a cada detalle. Las listas exponen categoría, tipo documental, fechas, etiquetas y descripción; algunos registros no tienen categoría. El detalle de edicto es el enlace público para consultar los documentos y adjuntos. Se deduplicó la unión con eAdministració cuando coincidieron título y fecha.
- [Índice municipal de tablón](https://www.balaguer.cat/portal/oficina_virtual/tauler.php) enlaza ambos tablones, además de [edictos de urbanismo](https://www.balaguer.cat/portal/65/) y el servicio municipal de [ofertas de empleo](https://www.ceibalaguer.cat/ofertes-de-feina/). El e-TAULER se trata como el archivo y espejo de edictos para todas las materias; las páginas temáticas son difusión por materia, no boletines municipales adicionales. No se consultó el BOP general ni el perfil independiente de contratación.

El HTML de aplicación e-TAULER es una carcasa React; las rutas públicas GET de la API
proporcionaron las listas de registros y organismo. La captura final registra 1.578
avisos deduplicados (21 del tablón Gestiona y 1.557 únicos del archivo AOC), 158
avances de página agregados en el estado (2 avances Gestiona y 156 del archivo
e-TAULER), `complete: true` e IDs únicos. Las fechas explícitas de publicación cubren
2019-05-15 a 2026-12-02; 1.555 avisos tienen fecha de retirada. Se conservan categoría,
subcategoría, tipo documental, descripción, expediente y el enlace oficial al detalle
cuando la fuente los expone; el tablón Gestiona enlaza directamente su vista previa.

## Planeamiento

La Paeria mantiene páginas oficiales separadas para [planeamiento vigente y en
trámite](https://www.balaguer.cat/portal/65/), que enlazan planeamiento general,
derivado y categorías específicas. Se comprobaron cuatro índices (general vigente,
general en trámite, derivado vigente y derivado en trámite) y ocho páginas de categoría
de planeamiento enlazadas (12 páginas en total); la lectura produjo 40 instrumentos/entradas nombradas con
URL municipal o PDF. La fuente no acredita fechas en esas filas ni geometría asociada,
así que el adaptador no las inventa y deja `publication_ready: false`. Este es un
inventario documental de planeamiento; la difusión de edictos recientes sigue en el
tablón capturado arriba.

No se ha verificado un registro público completo de licencias concedidas. Por eso
`licencias.enabled: false`; la planificación no se ejecuta en agenda y no se
geocodifican ubicaciones ausentes.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_balaguer -v`: 2 pruebas correctas. Cubren un aviso no urbanístico, fecha ISO y lectura de una segunda página sin omitir avisos.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`.
- Captura de proyectos mediante `BalaguerAyuntamientoAdapter.backfill_proyectos` en `evidence/proyectos.jsonl`.
