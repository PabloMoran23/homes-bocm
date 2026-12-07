# Belchite: fuentes y cobertura

Revisión y captura en 2026-12-06. Código INE `50045`; Zaragoza, Aragón.

## Tablón oficial

- Feed capturado: [Tablón de anuncios de la Sede Electrónica de Belchite](https://belchite.sedelectronica.es/board/).
- Plataforma Gestiona; manifest configurado con `anuncios.enabled: true`. Se usa `municipio.gestiona_board.read_board`, que conserva categoría, procedimiento, expediente, descripción y fechas, y sigue el botón «Mostrar más» cuando está presente. No se filtra por tema, categoría ni fecha.
- La captura en vivo consultó una página del tablón, obtuvo 6 avisos, hizo 0 peticiones de paginación y terminó sin truncamiento. Avisos de distintas materias observados en la captura: aviso municipal de agua, convocatoria de pleno y anuncio de trámite de información pública. La lista completa, con sus metadatos de origen, está en `evidence/anuncios.jsonl`; estado en `evidence/anuncios_state.json`.
- Los 6 registros tienen título, URL oficial de documento, fecha de publicación, expediente, categoría, procedimiento y descripción. Ninguno publica fecha de fin. Las fechas expresamente publicadas son 2026-02-23, 2026-11-11, 2026-11-18, 2026-11-24, 2026-12-03 y 2026-12-04. El lector deja vacías las fechas que el tablón no ofrece; no asigna fechas por inferencia.
- Categorías originales: Anuncios (4), Bandos (1), Órganos de gobierno (1). Procedimientos originales: Procedimiento Genérico (2), Certificados o Informes (1), Convocatoria de El Pleno (1), Acceso a la Información Pública (1), Otros (1).
- Inicio de la sede: [Sede Electrónica de Belchite](https://belchite.sedelectronica.es/info.0). La portada enlaza el mismo tablón y muestra una selección de avisos, no un segundo feed.
- La sede de Pueblo Viejo enlaza a la sede del Ayuntamiento y su propio tablón está vacío: [Sede Electrónica de Pueblo Viejo de Belchite](https://puebloviejodebelchite.sedelectronica.es/board/). No se trata como otra publicación municipal.
- El enlace de navegación «Archivo» de la sede conduce a una pantalla de identificación electrónica; no se encontró un archivo público de anuncios. El tablón accesible no ofrecía una lista de archivo o de anuncios retirados.
- No se capturaron el BOPZ general ni servicios de contratación independientes: no son tablones municipales dedicados.

## Planeamiento y proyectos

- Aragón publica el [visor SIUa de planeamiento urbanístico](https://idearagon.aragon.es/SIUa/visor) y la ficha [ICEARAGON de geodatos de Belchite](https://icearagon.aragon.es/fichaDescarga/fichaDescarga_50045.html). La ficha incluye geodatos de planeamiento con clasificación del suelo, uso global y figuras de planeamiento; la página indica actualización de datos en marzo de 2026 y fecha 2024 para el recurso municipal de planeamiento.
- Estos recursos son cartografía/información del planeamiento vigente, no un inventario temporal de proyectos o de anuncios de novedades municipales. Por ello `proyectos.enabled: false`; no se fabrican registros de proyectos a partir del mapa ni de avisos del boletín.
- Como referencias documentales oficiales, el PGOU de Belchite y sus modificaciones aparecen publicados en el [Boletín Oficial de Aragón](https://www.boa.aragon.es/) y en el [Boletín Oficial de la Provincia de Zaragoza](https://bop.dpz.es/). Son boletines generales y no se incorporan a la captura del tablón municipal.

## Alcance y resultados

- Fuente consultada en la captura: `https://belchite.sedelectronica.es/board/`.
- Páginas: 1; anuncios: 6; paginaciones: 0; `truncated: false`.
- Pruebas deterministas: se comprueba la conservación de un aviso de bandos (materia no urbanística) y la acumulación de resultados a través de páginas Gestiona simuladas.
