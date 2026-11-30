#!/bin/sh
# Regenerate the schematic, run ERC, check the netlist, export PDF + BOM.
set -e
cd "$(dirname "$0")"
OUT=${OUT:-../../.scratch/io24}
mkdir -p "$OUT"
KICAD_CLI=${KICAD_CLI:-kicad-cli}
command -v "$KICAD_CLI" >/dev/null 2>&1 || KICAD_CLI="flatpak run --command=kicad-cli org.kicad.kicad"
python3 gen_fp.py
python3 gen_sch.py
$KICAD_CLI sch erc --severity-error --exit-code-violations -o "$OUT/erc.rpt" zx-io24.kicad_sch \
    || { cat "$OUT/erc.rpt"; exit 1; }
$KICAD_CLI sch export netlist -o "$OUT/zx-io24.net" zx-io24.kicad_sch >/dev/null
python3 check.py "$OUT/zx-io24.net"
$KICAD_CLI sch export pdf -o zx-io24.pdf zx-io24.kicad_sch >/dev/null
$KICAD_CLI sch export bom -o bom.csv --fields 'Reference,Value,Footprint,${QUANTITY}' \
    --labels 'Refs,Value,Footprint,Qty' --group-by 'Value,Footprint' \
    --ref-range-delimiter '' --exclude-dnp zx-io24.kicad_sch >/dev/null
echo "OK: zx-io24.pdf, bom.csv"
