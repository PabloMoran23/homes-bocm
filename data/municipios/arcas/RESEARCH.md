# Arcas (Cuenca): fuentes municipales

Verificación realizada el 2026-12-06 mediante solicitudes públicas de solo
lectura. El tablón oficial funciona en Gestiona y se configura con el lector
compartido.

## Anuncios oficiales

- Tablón oficial: <https://arcas.sedelectronica.es/board/>.
- Inicio de la sede, que enlaza al tablón: <https://arcas.sedelectronica.es/>.
- La sede identifica el software como esPublico Gestiona. El tablón expuso ocho
  filas en la lectura comprobada. La tabla estaba en «Mostrando: Todos» y no
  presentó un control de siguiente página ni un botón «Más publicaciones» en
  esa página. El lector compartido devolvió `clicks: 0`, `truncated: false`.
- También se abrió la página de inicio de la sede para confirmar su enlace al
  tablón y su sección de transparencia. El portal de transparencia expone la
  categoría «Urbanismo, obras públicas y medio ambiente» con cero registros.
- La web municipal enlaza el tablón de la sede. No se encontró un archivo
  municipal histórico independiente ni una réplica oficial dedicada alojada
  por la Diputación. El enlace de la sede al BOP de Cuenca lleva al boletín
  provincial general, que queda fuera de esta captura; no se usa como sustituto
  del tablón. El perfil de contratante también es un servicio distinto y no se
  incorpora.
- La portada de la sede y el tablón exponen publicaciones de distintas materias.
  Se mantienen todas sin filtro: anuncios, personal, presupuesto, normativa y
  subvenciones cuando aparecen.

## Captura de evidencia

La llamada local a `municipio.anuncios_runner.update` usó
`manifest._output_dir = evidence/` y terminó con `status: ok`, ocho filas,
cero clics y sin truncamiento. Los archivos resultantes son
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Todos los registros
quedaron con `clase: pendiente`.

Los ocho avisos capturados se publicaron entre 2026-07-30 y 2026-12-02. El
tablón aportó título, URL oficial de previsualización, expediente, procedimiento,
categoría, descripción y fecha de publicación en cada fila. No aportó fecha de
fin en las filas visibles. Las páginas de previsualización muestran el PDF del
aviso en un visor; la URL de previsualización se conserva como enlace documental
de la fuente.

| Fecha | Categoría original | Procedimiento original | Expediente | Título |
| --- | --- | --- | --- | --- |
| 2026-12-02 | Anuncios | Elaboración y Aprobación del Presupuesto | 588/2026 | Anuncio BOP Aprobación inicial del Presupuesto correspondiente al ejercicio 2027 |
| 2026-11-25 | Anuncios | Selecciones de Personal y Provisiones de Puestos | 112/2025 | Anuncio BOP Modificación de la Oferta de Empleo Público |
| 2026-11-25 | Anuncios | Planificación y Ordenación de Personal | 511/2026 | Anuncio BOP Modificación de la Plantilla de Personal |
| 2026-11-18 | Anuncios | Modificaciones Presupuestarias | 508/2026 | Anuncio BOP modificación de créditos |
| 2026-11-04 | Ordenanzas y reglamentos | Disposiciones Normativas | 332/2026 | Anuncio aprobación definitiva |
| 2026-11-04 | Presupuesto | Modificaciones Presupuestarias | 330/2026 | Anuncio aprobación definitiva BOP |
| 2026-11-04 | Ordenanzas y reglamentos | Gastos, Dietas y Asistencias | 35/2025 | Anuncio aprobación definitiva Fondo de Acción Social |
| 2026-07-30 | Anuncios | Subvenciones Solicitadas a Otra Administración | 105/2026 | CARTEL PROGRAMA DE APOYO ACTIVO AL EMPLEO |

La muestra contiene avisos de empleo, presupuesto, normativa y subvenciones, no
solo anuncios urbanísticos. La captura refleja el tablón público accesible en la
fecha de consulta; no se encontró un archivo oficial adicional en la sede.

## Planeamiento y licencias

No se verificó un inventario municipal fiable de proyectos de planeamiento: la
categoría urbanística de transparencia registraba cero elementos y la ruta
municipal <https://www.arcasayuntamiento.es/urbanismo> respondió con una página
de sección no disponible. Por eso `proyectos.enabled` permanece `false`; no se
fabrican proyectos ni fechas. `licencias.enabled` también permanece `false`
porque no se localizó un registro público fiable de licencias concedidas.

## Verificación local

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_arcas` ejecutó tres pruebas correctamente. Las
pruebas cubren metadatos de un aviso no urbanístico y la unión de registros al
leer dos páginas Gestiona simuladas.
