#!/bin/sh
# build_pdf.sh: REPORT.md -> REPORT.pdf (pandoc to HTML, Chromium to PDF), with one title block.
# Run from lab/science. Needs pandoc and Node with Playwright (Chromium).
set -eu
T="One network that lives: ten lives of a sound-only agent raised by a simulated family"
TMP="${TMPDIR:-/tmp}/living-net-pdf"; mkdir -p "$TMP"
sed '1{/^# /d}' REPORT.md | pandoc -s --metadata title="$T" --metadata author="Wesley van der Stoep" --metadata date="16 December 2026" -o "$TMP/report.html"
cat > "$TMP/pdf.js" <<JS
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://$TMP/report.html');
  await p.addStyleTag({ content: 'body{font-family:Georgia,serif;font-size:11pt;max-width:none;margin:0} header{text-align:center;margin-bottom:1.5em} h1.title{font-size:19pt;line-height:1.25} p.author{font-size:12pt;margin:.3em 0} p.date{font-size:11pt;margin:.2em 0} table{border-collapse:collapse;font-size:8.5pt} td,th{border:1px solid #999;padding:2px 5px} code{font-size:9pt}' });
  await p.pdf({ path: '$(pwd)/REPORT.pdf', format: 'A4', margin: { top: '18mm', bottom: '18mm', left: '16mm', right: '16mm' }, printBackground: true,
    displayHeaderFooter: true, headerTemplate: '<span></span>', footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#666">van der Stoep, One network that lives · doi:10.5281/zenodo.25306997 · page <span class="pageNumber"></span> of <span class="totalPages"></span></div>' });
  await b.close(); console.log('pdf ok'); })();
JS
node "$TMP/pdf.js"
