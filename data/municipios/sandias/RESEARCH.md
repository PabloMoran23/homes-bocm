# Sandiás — INE 32077

Verificado en vivo el 6 de diciembre de 2026. La captura de anuncios devuelve 28
avisos reales y completa el tablón público accesible; las nuevas publicaciones
quedan pendientes de clasificación por el pipeline común.

## Tablón municipal

- Fuente oficial: https://sandias.sedelectronica.gal/board/ — Sede Electrónica
  de Sandiás, plataforma Gestiona (esPublico). El portal municipal enlaza el
  «Taboleiro de Anuncios» desde https://www.sandias.es/e-administracion/.
- Configurado `anuncios.enabled: true` y `anuncios.board_url` explícito. Se usa el
  lector Gestiona compartido, que conserva el UUID de documento en el ID estable,
  el enlace público al documento y los valores originales de expediente,
  procedimiento, categoría, descripción y fecha.
- Lectura en vivo mediante `anuncios_runner.update`: página inicial y dos
  respuestas AJAX de «Mostrar máis» (3 páginas cargadas; 2 clics), 28 avisos,
  `truncated: false`, `complete: true`. No se aplicaron filtros. Los 28 registros
  tienen título, URL, identificador de documento, expediente, categoría,
  procedimiento, descripción y fecha de publicación documentada. No hay fechas
  de fin publicadas en las filas.
- Fechas de publicación observadas: 2021-08-23 a 2026-12-04. Categorías originales:
  Anuncios (11), Axudas e Subvencións (7), Bandos (6), Emprego Público (2),
  Orzamento (1) y Órganos de goberno (1). Los procedimientos originales incluyen
  contratacións (4), subvencións solicitadas a outra administración (7), actos
  públicos e distincións honoríficas (6), seleccións de persoal (2), actividades
  ou cursos (3), participación cidadá (2), modificacións orzamentarias (1),
  colaboración recadatoria (1), convenios (1) y convocatoria de pleno (1).
- La interfaz del tablón no ofrece filtro de histórico ni archivo independiente;
  la paginación devuelve todo el listado público, que incluye avisos desde 2021.
  No se encontró una segunda réplica municipal del tablón. La página de noticias
  municipal es una sección de actualidad, no otro listado oficial de edictos.
  El menú enlaza el Perfil do Contratante con la plataforma estatal y muestra
  presupuestos, ordenanzas y transparencia como servicios separados; no son
  tablones ni archivos de edictos. El BOP general y el servicio de contratación
  independiente quedan fuera de esta captura. Los anuncios de contratación que
  sí publica el tablón municipal están incluidos.

## Planeamiento / salida de proyectos

- La página municipal de Urbanismo, https://www.sandias.es/urbanismo/, enlaza
  «PLAN XERAL (PXOM)» al inventario SIOTUGA de la Xunta.
- Feed oficial consultado: https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES.
  La fila INE 32077 identifica el Plan xeral de ordenación municipal, aprobado
  definitivamente el 2007-07-13, adaptado á LOUG, y enlaza su inventario
  municipal: https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=32077.
  Se mantiene una salida de proyecto con esa fecha explícita. SIOTUGA ofrece
  WMS, pero no se verificó geometría asociada a este registro, así que las
  coordenadas quedan vacías y `publication_ready` es false.
- No se verificó un registro público de licencias concedidas. Licencias y
  ejecución programada están desactivadas; tampoco se aplica jitter a ubicaciones
  ausentes.

## Evidencia y validación

- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`;
  `evidence/proyectos.jsonl` conserva el registro SIOTUGA.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_sandias -v`: 3 pruebas correctas. Cubren la fecha y
  salida sin geometría del PXOM, la conservación de un bando no urbanístico y la
  lectura de dos páginas del tablón con IDs distintos.
- Captura de anuncios ejecutada en vivo llamando a `municipio.anuncios_runner.update`
  con `manifest._output_dir = Path("evidence")`; resultado `status: ok`, 28 filas,
  dos clics AJAX y `truncated: false`.
