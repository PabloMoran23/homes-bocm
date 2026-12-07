# Yeles — INE 45201

## Cobertura y fuentes

- Tablón oficial municipal: <https://yeles.sedelectronica.es/board/>. La sede
  oficial identifica al Ayuntamiento de Yeles y enlaza el tablón desde su página
  de inicio: <https://yeles.sedelectronica.es/info.0>. La portada de
  <https://www.yeles.es/> es la oficina virtual municipal; la sede enlazada es
  la fuente de publicación administrativa consultada.
- El tablón es Gestiona (`yeles.sedelectronica.es`). Se usa el lector común, que
  conserva las categorías y procedimientos originales y pulsa el control AJAX
  «Mostrar más» con la sesión pública. No se usa `?page=N` para la sede.
- La página expone el formulario de consulta y los avisos vigentes. No se halló
  un selector/enlace de archivo histórico ni una segunda lista de anuncios en
  el portal municipal. No se encontró una réplica oficial dedicada alojada por
  Diputación. El BOP de Toledo es un boletín provincial general, no un espejo
  dedicado del tablón de Yeles, por lo que queda fuera de esta captura. La sede
  enlaza el BOP como recurso informativo: <https://bop.diputoledo.es/>.
- Fuente separada de proyectos: Archivo de Acuerdos de Expedientes de Urbanismo
  de la Junta de Comunidades de Castilla-La Mancha,
  <https://urbanismo.castillalamancha.es/acuerdos-expedientes>. Es un archivo
  regional paginado de actuaciones urbanísticas, no el tablón municipal. El
  registro verificado de Yeles es «CPOTU Toledo Modificación Puntual nº5 de las
  NNSS de Yeles», fechado explícitamente 2026-09-22, con ficha
  <https://urbanismo.castillalamancha.es/urbanismo/acuerdos/cpotu-toledo-modificacion-puntual-no5-de-las-nnss-de-yeles>
  y documento PDF
  <https://urbanismo.castillalamancha.es/sites/default/files/expedientes/CPOTU%20Toledo%20Modificaci%C3%B3n%20Puntual%20n%C2%BA5%20de%20las%20NNSS%20de%20Yeles%20.pdf>.
  El adaptador recorre sus páginas y selecciona por campo de localidad. Esta
  fuente cubre decisiones regionales urbanísticas publicadas, no todos los
  proyectos municipales; no publica geometría verificable.

## Captura de anuncios

Captura pública en vivo realizada el 2026-12-07 mediante
`municipio.anuncios_runner.update`, con `_output_dir` apuntando a `evidence/`.
Resultado: `status=ok`, 13 avisos, 1 continuación AJAX, `truncated=false` y
`complete=true`. Los 13 registros quedan con `clase=pendiente` para clasificación
posterior. No se filtraron por tema, categoría ni antigüedad.

Todos los 13 anuncios tenían título, URL oficial de vista previa, fecha de
publicación, expediente, procedimiento, categoría y descripción. Las fechas
observadas van de 2026-09-04 a 2026-12-04; ninguna tenía fecha de fin. La URL
oficial de vista previa de cada documento quedó registrada; la tabla no expuso
enlaces de adjuntos independientes. Categorías originales: Empleo Público (10),
Órganos de gobierno (2) y Anuncios (1). El registro «Corte de agua»/«Avisos» de
prueba sintética confirma que el lector no depende de categorías urbanísticas,
pero no forma parte de la captura real.

No se detectaron páginas fallidas, ciclos, límites alcanzados ni truncamiento.
El resultado cubre el contenido actualmente expuesto por el tablón; no acredita
avisos expirados que no estén disponibles en un archivo público.

## Configuración y validación

- `anuncios.enabled: true`, lector Gestiona compartido y URL de tablón oficial.
- `proyectos.enabled: true` por el archivo oficial regional citado; el feed se
  mantiene separado de anuncios. `licencias.enabled: false`,
  `schedule.enabled: false` y `geocode.jitter_missing: false`.
- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_yeles` — 2 pruebas correctas. Cubren la extracción de una ficha urbanística, un aviso ajeno a urbanismo y la paginación del lector Gestiona.
- Evidencia local de la captura: `evidence/anuncios.jsonl` y
  `evidence/anuncios_state.json`.
