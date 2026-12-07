# Roa: fuentes municipales

## Tablón oficial de anuncios

- Fuente principal: [Sede Electrónica del Ayuntamiento de Roa de Duero](https://roadeduero.sedelectronica.es/).
- Listado completo: [Tablón de anuncios Gestiona](https://roadeduero.sedelectronica.es/board/).
- La portada de la sede enlaza el tablón y muestra sus tres publicaciones más recientes; no es una lista adicional.
- El tablón usa Gestiona. Se configuró el lector compartido (`anuncios.enabled: true`) para recorrer el listado mediante su botón de carga adicional, conservando todos los temas y las categorías y procedimientos originales.
- Captura en `evidence/anuncios.jsonl` y estado en `evidence/anuncios_state.json`, obtenidos con `municipio.anuncios_runner.update` el 2026-12-06. Resultado: 16 anuncios, una carga adicional, `truncated: false`, `complete: true`. No se observó un archivo histórico público separado en el tablón.
- Fechas de publicación proporcionadas: 12 valores entre 2012-05-10 y 2026-12-03. Las 16 filas incluyen fecha, expediente y descripción. Se conservaron título, categoría y procedimiento: 9 categorías “Anuncios”, 5 “Ordenanzas y reglamentos”, 1 “Órganos de gobierno” y 1 “Bandos”. Los procedimientos incluyen convocatorias de pleno, ordenanzas fiscales, abastecimiento de aguas, seguridad pública, subvenciones y otros; no se aplicó ningún filtro.
- Los enlaces individuales del tablón apuntan a páginas oficiales `preview-document` en la sede Gestiona. Se conservan en `url`; no se hallaron campos de fecha de fin ni adjuntos separados en las filas consultadas.
- El sitio municipal [roadeduero.es](https://www.roadeduero.es/) contiene información municipal, pero no se verificó en él otro listado oficial de edictos o tablón separado del de la sede.

## Planeamiento municipal

- La sede municipal enlaza el [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=09&municipio=321), filtrado por Burgos y Roa (09321). Es un inventario oficial municipal de instrumentos de planeamiento, no un boletín general.
- El adaptador recorre las páginas de 15 filas hasta el final, deduplica por identificador PLAU y conserva título, libro/instrumento, fechas explícitas de publicación y acuerdo y enlace oficial a documentos. En la lectura del 2026-12-06 se obtuvieron 21 registros, con fechas de publicación entre 2004-09-06 y 2017-11-27. Los registros no aportan geometría verificada; por eso `publication_ready` es falso y `geometry_status` es `unavailable`.
- Captura de inventario en `evidence/proyectos.jsonl`.

## Límites de cobertura

- El Ayuntamiento publica anuncios en la sede Gestiona y el lector alcanzó el final indicado por la paginación. La sede no expuso una lista separada de retirados ni otro archivo de anuncios.
- Se encontró mediante búsqueda una sede Sedipualba llamada “ROS” (`https://ros.sedipualba.es/tablondeanuncios/default.aspx`), con RSS y selector de anuncios retirados; tanto el listado vigente como el histórico y el RSS devolvieron explícitamente “No se han encontrado anuncios”. Su identidad visible es ROS (P0900727I), no Ayuntamiento de Roa (DIR3 L01093214), por lo que no se incorporó como fuente municipal de Roa.
- El [Boletín Oficial de la Provincia de Burgos](https://bopbur.diputaciondeburgos.es/), el BOCyL general y la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) son publicaciones/servicios generales distintos y no se incorporaron al tablón municipal. Se enlazan en anuncios cuando la propia sede los expone; no se declara incompleto el tablón por no capturar esos feeds externos.
- No se verificó un registro público completo de licencias concedidas. Licencias y calendario quedan desactivados. La fuente de planeamiento de la Junta sí es fiable y se mantiene el flujo normal de proyectos.
