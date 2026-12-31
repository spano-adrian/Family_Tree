# Offline chart libraries

The family atlas embeds these pinned browser distributions into its generated
HTML so charts work without a package manager, web server, or runtime network
request:

- `family-chart` 0.9.0, from the official npm distribution. Its dependency
  requires D3 `^7.9.0`.
- D3 7.9.0, from the official npm distribution.
- `world-map.json`, country shapes made from Natural Earth 5.1.2, which is in
  the public domain. Europe and Africa use the 1:50m data rounded to two
  decimals; other countries use 1:110m rounded to one. Antarctica is left out.
  The shapes carry no names and show present-day borders.

`family-chart` uses an SVG card renderer. Its card templates insert display
strings as markup, so the atlas escapes all person-controlled card text before
passing it to the renderer. No gender value is supplied; the runtime uses its
neutral card style. Placeholder parents are disabled. Cycles, repeated
ancestors, and branches with more than two recorded parents continue to use
the atlas's existing pedigree renderer.

The `family-chart` npm metadata declares ISC, while its published README and
`LICENSE.txt` identify MIT. The report includes the published MIT license text
and records this metadata discrepancy here. D3 is ISC-licensed. Preserve these
notices and verify upstream terms before changing either version.
