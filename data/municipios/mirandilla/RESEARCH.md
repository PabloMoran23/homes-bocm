# Mirandilla — INE 06084

## Fuentes oficiales comprobadas

- [Sede electrónica municipal](https://sede.mirandilla.es/) anuncia el acceso al
  tablón de la entidad. La conexión directa respondió con un error de validación
  TLS desde el entorno de captura. El mismo tablón municipal está publicado en
  la [sede electrónica de Diputación de Badajoz](https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=268&pes_cod=7&ent_id=1&idioma=1),
  accesible anónimamente y asociado a Mirandilla (entidad 1, sección 7). Se usa
  este espejo oficial dedicado, no el tablón general provincial.
- El tablón carga su índice por una petición POST pública con token de sesión.
  El índice lista ocho secciones: Anuncios, Ayuntamiento, Bandos, Otras
  Administraciones, Empleo Público, Órganos de Gobierno, Programa Ejecución SAU
  R1 y Recurso Contencioso Administrativo SAU R1. Se capturan las siete secciones
  de publicaciones municipales; se excluye expresamente “Otras Administraciones”
  por no ser publicaciones del Ayuntamiento. Se sigue cualquier subsección
  añadida por el índice. La lista completa de cada sección la entrega el API y
  DataTables solo pagina esa lista en el navegador.
- La web municipal [Tablón](https://mirandilla.es/Tablon) es una página informativa
  sin entradas ni documentos publicados en su HTML público; la sede contiene el
  tablón oficial con avisos verificables.
- La página [Anuncios BOP](https://mirandilla.es/) enlaza al Boletín Oficial de
  la Provincia. El BOP general y la Plataforma de Contratación del Sector Público
  (mencionada por la sede) son servicios generales separados, no espejos
  municipales, por lo que no se incorporan a esta captura.
- [SITEX, registro autonómico de planeamiento](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37428)
  identifica el Plan General Municipal de Mirandilla como vigente. La página
  conserva la aprobación definitiva de 2019-12-19, el depósito de 2020-03-11 y
  la publicación en DOE de 2020-06-11. Se genera un registro de proyecto sin
  geometría ni coordenadas; SITEX no expone esos datos en este expediente.

## Captura en vivo

Ejecución anónima y de solo lectura el 2026-12-06 mediante
`municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en
`evidence/`. Resultado: `status=ok`, 145 avisos, 7 consultas de sección y
`truncated=false` (`complete=true`). Se visitó la portada del tablón, el índice
raíz y cada una de las siete secciones municipales. No hubo errores de página;
el tablero devolvió todas las filas declaradas por sus listas.

| Sección oficial | Avisos |
| --- | ---: |
| 1.- Anuncios | 22 |
| 1.- Ayuntamiento (incluye 1 expediente) | 82 |
| 2.- Bandos | 12 |
| 3.- Empleo Público | 3 |
| 5.- Órganos de Gobierno | 9 |
| 8.- Programa Ejecución SAU R1 | 15 |
| 9.- Recurso Contencioso Administrativo Programa Ejecución SAU R1 | 2 |

Las 145 filas documentan fecha de publicación entre 2019-06-28 y 2026-08-26;
4 documentan además fecha de fin. Hay 144 documentos enlazados a la verificación
electrónica oficial y un expediente con datos explícitos de creación, publicación
y tipo. La fecha de captura no se usa como fecha del anuncio. IDs derivan del
identificador documental/expediente oficial. Los documentos conservan su sección
original y el metadato de categoría; el expediente conserva su tipo como
procedimiento.

El registro SITEX se capturó en `evidence/proyectos.jsonl`; estado `ok`, un plan,
con las fechas citadas arriba. La página de consulta general
`https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=37428` es una aplicación
que carga la ficha por separado; se verificó la ficha cargada enlazada desde esa
consulta.

## Cobertura y validación

La captura cubre todas las listas municipales que expone el tablón dedicado en
esta lectura, incluidas las secciones de empleo, bandos, órganos y SAU, sin
filtrar por materia, fecha o palabras clave. “Otras Administraciones”, el BOP
provincial general y el servicio independiente de contratación quedan fuera por
no ser publicaciones del municipio ni espejos dedicados de su tablón. La página
informativa municipal no expone entradas adicionales. No se encontró un archivo
municipal aparte en la sede; la lectura abarca las listas e historial que el API
oficial entrega, pero no afirma cubrir publicaciones retiradas que ya no están
expuestas por esas listas.

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mirandilla`: 4 pruebas pasaron, incluidas una publicación de empleo ajena a urbanismo, la lectura de más de una página visual de DataTables, metadatos de expediente y validación de SITEX.
- Captura municipal: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Planeamiento verificado: `evidence/proyectos.jsonl`.
