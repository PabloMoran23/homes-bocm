# Granja de Torrehermosa

## Anuncios oficiales

La sede electrónica del Ayuntamiento, publicada en la plataforma de la Diputación de Badajoz, enlaza el **TABLÓN DE ANUNCIOS** desde la portada oficial. Se captura el listado municipal completo en:

- Portada de la sede: https://accede.dip-badajoz.es/portal/entidades.do?ent_id=37&idioma=1
- Tablón Virtual municipal: https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=268&ent_id=37&idioma=1
- Endpoint JSON público consultado por el tablón: https://accede.dip-badajoz.es/sede/tablonElectronico.do?ent_id=37&idioma=1

La sede es una réplica oficial municipal alojada por la Diputación, no el BOP provincial general. El cliente obtiene `listaDocumentos`, `listaExpedientes` y `listaSubsecciones` mediante una petición pública de solo lectura y un token de sesión de la propia página. El 6 de diciembre de 2026 la respuesta expuso una sola sección (`TABLONVIRTUAL`), 31 documentos y 3 expedientes; no mostró subsecciones de archivo adicionales. El listado de documentos se presenta en cuatro páginas DataTables de 10, 10 y 10 y 1 registros; las tres filas de expedientes caben en una página. La aplicación recibe la lista íntegra en una respuesta JSON (no hay solicitudes de página posteriores), por lo que `clicks: 0` y no se perdió ninguna página.

La captura viva produjo 34 filas, sin truncamiento: 31 filas de documentos y 3 de expedientes. Las fechas de publicación explícitas abarcan del 2020-05-14 al 2026-11-19; las 34 filas tienen fecha de publicación documentada. Nueve documentos incluyen fecha de fin; el resto no la acredita. Se conservaron título, identificador, URL absoluta de verificación del documento, CSV, fecha de publicación/fin cuando la fuente la ofrece, y los campos originales del JSON. Los expedientes también conservan año/código, tipo/procedimiento, fechas y demás datos originales. La fuente no asigna categoría a las filas de documentos; no se ha inferido una.

Resultado guardado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: estado `complete: true`, 34 filas. No hubo fallos de página ni topes. Las clases permanecen `pendiente` para clasificación posterior.

Se revisó el sitio municipal y se encontraron también páginas temáticas de empleo, ordenanzas, consultas públicas y subvenciones, así como el servicio de avisos Bando Móvil. Son páginas/servicios temáticos y de comunicación, no una segunda lista general del tablón ni una réplica de este; no se mezclan con el tablón jurídico para no presentar avisos de comunicación como edictos oficiales. Enlaces útiles:

- Empleo municipal: https://granjadetorrehermosa.com/empleo-municipal/
- Consultas públicas: https://granjadetorrehermosa.com/ayuntamiento/consultas-publicas/
- Ordenanzas y reglamentos: https://granjadetorrehermosa.com/ayuntamiento/ordenanzas-reglamentos-municipales/
- Subvenciones: https://granjadetorrehermosa.com/subvenciones/
- Bando Móvil: https://www.bandomovil.com/granjadetorrehermosa
- Perfil del contratante: https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=271&ent_id=37&idioma=1 (servicio de contratación independiente; no es una lista del tablón)

El BOP general y la Plataforma de Contratación del Sector Público son fuentes independientes. El portal de la sede indica que la contratación nueva se publica en la plataforma estatal; no se incorpora aquí como tablón municipal. El propio tablón sí contiene algunos documentos que reproducen anuncios del BOP, y esos documentos se capturan por estar publicados dentro del tablón municipal.

## Planeamiento y proyectos

El Registro de Instrumentos de Planeamiento Urbanístico (RIPU) de SITEX es un feed oficial verificable y publica un inventario completo de sus filas registradas. El adaptador selecciona las siete filas cuyo ámbito es exactamente Granja de Torrehermosa: PDSU.M-006, PDSU.M-008, PDSU.M-009, PDSU.M-011, PDSU.M-012, PDSU.M-013 y PDSU.ED-005. Todas figuran vigentes. El campo de fecha expuesto por el inventario es la fecha de depósito, entre 2006-05-17 y 2021-06-28; se conserva como `fecha_deposito`, sin asignarle semántica de publicación o aprobación. Las páginas de cada instrumento exponen más trámites; no se atribuyen esas fechas a cada proyecto sin extraer su ficha. No se asigna geometría:

- Registro completo RIPU: https://sitex.juntaex.es/SITEX/ptofiguras/ripu
- Ficha de ejemplo, PDSU.M-011: https://sitex.juntaex.es/SITEX/ptofiguras/imprimirinfogeneral/36619
- Ficha navegable, PDSU.M-011: https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/36619
- Consulta general SITEX: https://sitex.juntaex.es/SITEX/planeamiento
- DOE de modificación PDSU.M-013 (2021): https://doe.juntaex.es/pdfs/doe/2021/1350o/21AC0044.pdf

La salida normal de proyectos está activada con esas siete filas registradas. El catálogo registra instrumentos depositados; no se presenta como inventario histórico completo de actuaciones que no consten en el RIPU. No se verificó un registro público municipal de licencias concedidas, por lo que licencias y calendario quedan desactivados; `geocode.jitter_missing` permanece en `false`.
