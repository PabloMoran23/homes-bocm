# Bermillo de Sayago — fuentes y cobertura

## Tablón oficial

- Tablón Gestiona: <https://bermillodesayago.sedelectronica.es/board/>.
- Sede electrónica y entrada municipal: <https://bermillodesayago.sedelectronica.es/> y <https://bermillodesayago.sedelectronica.es/info.0>.
- Lectura de solo lectura ejecutada el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `_output_dir=evidence/`. El lector compartido Gestiona recibió una sola página (0 clics de «Mostrar más»), capturó 2 avisos y marcó `complete: true`, `truncated: false`.
- Avisos: «EDICTO INMATRICULACIÓN BERMILLO» (publicación 2026-11-12; expediente 11/2026; procedimiento «Certificados o Informes»; categoría «Anuncios») y «DECRETO 2026-0060 [Resolucion alcaldia]» (publicación 2026-11-09; expediente 155/2026; procedimiento «Juzgado de Paz»; categoría «Anuncios»). Ambos incluyen descripción y enlace de vista previa del documento. Los registros quedan con `clase: pendiente`.
- No se encontraron más páginas ni una réplica oficial municipal dedicada al tablón. La web municipal enlaza a la sede como su sede electrónica oficial. La plataforma general de contratación y el BOP de Zamora son enlaces útiles pero no se incorporan: no son espejos municipales dedicados.

## Planeamiento

- Fuente municipal: <https://aytobermillodesayago.es/urbanistica.html> (capturada en `evidence/urbanistica.html`). Lista una modificación puntual de las Normas Urbanísticas Municipales relativas a los artículos 8.4.2 y 8.4.3, con anuncio BOCYL, plan y Estudio Ambiental Estratégico, además de otra modificación relativa a la parcela 102 del polígono 3 con edicto, memoria y planos. Los documentos se conservan como adjuntos de los registros.
- Enlace oficial al inventario de la Junta de Castilla y León para Zamora / Bermillo: <http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=49&municipio=023>. Es un feed/inventario de planeamiento municipal, por eso `proyectos.enabled: true`. No se asignaron fechas o geometrías: la ficha municipal no ofrece fechas documentadas ni geometría verificable.
- Otras páginas oficiales consultadas: <https://aytobermillodesayago.es/ordenanzas.html> y <https://aytobermillodesayago.es/actualidad.html>. Actualidad enlaza documentos municipales heterogéneos, pero no presenta un listado identificado como tablón/archivo de anuncios. Se deja como enlace de contexto; no se atribuyen fechas sin comprobar el documento.

## Límites

- Cobertura de anuncios completa respecto al tablón Gestiona visible durante la lectura; es una captura del tablón vigente, no un archivo histórico de anuncios retirados.
- El BOP general de Zamora no se captura como feed separado. No se halló un archivo municipal dedicado alojado por la Diputación; el BOP general queda fuera del alcance especificado.
- No se verificó un registro público de licencias concedidas; licencias y schedule permanecen desactivados.
- La evidencia local de las páginas inspeccionadas y el resultado de captura (`anuncios.jsonl`, `anuncios_state.json`) se guardaron bajo `evidence/`.
