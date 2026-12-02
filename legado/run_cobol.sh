#!/bin/bash
# Roda o CBTRN02C ORIGINAL (GnuCOBOL) sobre um conjunto de dados.
# uso: run_cobol.sh <pasta-dados-ascii> <arquivo-dailytran.txt> <pasta-saida>
set -e
DATA=$(realpath $1); DAILY=$(realpath $2); mkdir -p $3; OUT=$(realpath $3); T=/home/claude/carddemo-case/tools
rm -rf "$OUT"; mkdir -p "$OUT/work"; W="$OUT/work"
pad(){ python3 -c "import sys;L=int(sys.argv[3]);open(sys.argv[2],'wb').write(b''.join(l.rstrip(b'\r\n').ljust(L)[:L] for l in open(sys.argv[1],'rb')))" "$1" "$2" "$3"; }
pad "$DATA/acctdata.txt" $W/inacct 300; pad "$DATA/cardxref.txt" $W/inxref 50; pad "$DATA/tcatbal.txt" $W/intcat 50; pad "$DAILY" $W/dalytran 350
export DD_INACCT=$W/inacct DD_INXREF=$W/inxref DD_INTCAT=$W/intcat DD_ACCTFILE=$W/acctfile DD_XREFFILE=$W/xreffile DD_TCATBALF=$W/tcatbalf
(cd $W && $T/LOADIDX)
export DD_DALYTRAN=$W/dalytran DD_TRANFILE=$W/tranfile DD_DALYREJS=$W/dalyrejs
(cd $W && $T/CBTRN02C > "$OUT/cobol_stdout.txt"; echo "RC=$?" >> "$OUT/cobol_stdout.txt") || true
export DD_OUTACCT=$OUT/acct.dat DD_OUTTCAT=$OUT/tcatbal.dat DD_OUTTRAN=$OUT/tran.dat
(cd $W && $T/DUMPIDX)
cp $W/dalyrejs $OUT/rejects.dat
