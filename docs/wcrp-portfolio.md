# WCRP investment review

Run `python tools/plans/portfolio.py --refresh` from the repository root to refresh OpenFEMA PA and HMA and USAspending HUD subawards for fiscal years 2018–2026. Omit the flag to reuse cached responses. Both modes check the live Vivienda directory before using indexed plans. The HUD municipal context uses spending_cdbgdr.json and its own fiscal years. Use a fresh output directory for each release to avoid retaining old optional tables.

Open cache/portfolio/Inversion.html locally. Acciones.csv preserves the indexed source text and PDF page. Minimum and maximum are simple matching USD amounts only. A title starting with an explicit construction verb is a preliminary physical works flag. An annual or unit cost requires scope and duration before estimating a project total. Check repeated values and shared estimates against the PDF before aggregation.

Mitigacion.csv lists approved or accepted single-municipality HMA references by topic. WCRP-programa.csv lists explicit WCRP descriptions for planning review. Neither establishes project implementation. No funding is deducted.

Use Cotejo-COR3.csv as a template. Save reviewed input separately in cache/cor3-review.csv, including COR3 ID and HTTPS evidence. The next build matches exact disaster, worksheet and FEMA project ID. Duplicates and unmatched references stop the build. The output keeps these notes separate from community financing pending documentary confirmation of the asset, scope and share. Never add duplicate award amounts across systems.
