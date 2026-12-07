# Horcajo de Santiago: sources and capture

## Official notices

- Primary feed: [Gestiona municipal notice board](https://horcajodesantiago.sedelectronica.es/board/).
  The manifest configures `anuncios.enabled: true` and this exact `board_url`;
  `municipio.gestiona_board` reads the whole listing without filtering and marks
  every new record `pendiente` through the shared runner.
- Municipal mirror/navigation: the [Horcajo de Santiago portal hosted by the
  Diputación de Cuenca](https://horcajodesantiago.dipucuenca.es/) links its
  “Tablón de anuncios” directly to the same e-sede, so it is not a separate
  feed. Its separate profile-of-contractor link goes to the national
  procurement platform and is outside this municipal-board capture.
- The [municipal website's BOP access link](https://horcajodesantiago.es/el-ayuntamiento-organo-de-gobierno/)
  points to the general Boletín Oficial de la Provincia de Cuenca. That general
  gazette is not a dedicated municipal issue archive and is outside scope.

## Live capture

Ran `municipio.anuncios_runner.update` with the loaded manifest's
`_output_dir=evidence/` against the official board on 2026-12-07. The capture
returned `status: ok`, 4 records, 0 “Mostrar más” AJAX clicks, and
`truncated: false` (`complete: true`). The live board response contained one
listing page and no further-page control; no public archive control or separate
municipal gazette was exposed on that board. The linked Diputación portal
provided no distinct notice list.

Captured publication dates span 2026-11-12 to 2026-11-30. Available source
metadata includes title, expediente, procedure, original category, description,
publication date, document UUID and official preview URL. The four live records
are: two budget-modification notices (category “Anuncios”, procedure
“Modificaciones Presupuestarias”, expedientes 1576/2026 and 1516/2026, both
2026-11-30); an RPT modification notice (category “Empleo Público”, procedure
“Planificación y Ordenación de Personal”, expediente 1526/2026, 2026-11-30); and
a notarial heir-declaration edict for public display (category “Anuncios”,
procedure “Certificados o Informes”, expediente 1484/2026, 2026-11-12). The
individual official document previews are linked in [evidence/anuncios.jsonl](../../../evidence/anuncios.jsonl);
the capture completeness and count are in [evidence/anuncios_state.json](../../../evidence/anuncios_state.json).

## Planning and other project output

The official [Castilla-La Mancha urban-planning archive](https://urbanismo.castillalamancha.es/)
contains historical regional records for Horcajo de Santiago, including the
municipal POM and a 2015 amendment, but no verified current feed of municipal
planning projects or proceedings was found. This historical documentation is
not treated as a current project inventory. `proyectos.enabled` is therefore
false. No public register of granted licences was verified; `licencias.enabled`
is false. The manifest keeps `schedule.enabled: false` and
`geocode.jitter_missing: false`.
