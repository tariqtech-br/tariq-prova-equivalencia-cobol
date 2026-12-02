"""Carrega as saídas do lançamento (versão moderna, equivalente ao legado) num banco consultável."""
import sqlite3, json, sys, re
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "moderno"))
from legacy_format import zoned_decode, fixed
ORIG = os.environ.get("ORIGEM_DADOS", os.path.join(HERE, "..", "origem", "app", "data", "ASCII"))
SRC = sys.argv[1]; RUN = sys.argv[2]; DB = sys.argv[3]
D = json.load(open(os.path.join(HERE, "dicionario.json")))
con = sqlite3.connect(DB); con.executescript(re.sub(r"COMMENT ON.*?;\n", "\n", open(os.path.join(HERE, "schema.sql")).read()))
def recs(p, n):
    b = open(p, encoding="latin-1").read(); return [b[i:i+n] for i in range(0, len(b), n)]
for r in recs(f"{RUN}/acct.dat", 300):
    con.execute("insert into conta values (?,?,?,?,?,?,?,?,?,?)", (int(r[0:11]), r[11]=="Y", float(zoned_decode(r[12:24],2)), float(zoned_decode(r[24:36],2)), float(zoned_decode(r[36:48],2)), r[48:58], r[58:68], float(zoned_decode(r[78:90],2)), float(zoned_decode(r[90:102],2)), r[112:122].strip()))
xref = {}
for l in open(f"{SRC}/cardxref.txt", encoding="latin-1"):
    r = fixed(l, 50); xref[r[0:16]] = int(r[25:36]); con.execute("insert into cartao values (?,?,?)", (r[0:16], int(r[16:25]), int(r[25:36])))
for l in open(f"{ORIG}/trantype.txt", encoding="latin-1"): con.execute("insert into tipo_transacao values (?,?)", (l[0:2], l[2:52].strip()))
for l in open(f"{ORIG}/trancatg.txt", encoding="latin-1"): con.execute("insert into categoria_transacao values (?,?,?)", (l[0:2], int(l[2:6]), l[6:56].strip()))
for r in recs(f"{RUN}/tcatbal.dat", 50): con.execute("insert into saldo_categoria values (?,?,?,?)", (int(r[0:11]), r[11:13], int(r[13:17]), float(zoned_decode(r[17:28],2))))
def tx(r): return (r[0:16], r[16:18], int(r[18:22]), r[22:32].strip(), r[32:132].strip(), float(zoned_decode(r[132:143],2)), int(r[143:152] or 0), r[152:202].strip(), r[202:252].strip(), r[252:262].strip(), r[262:278], xref.get(r[262:278]), r[278:304].strip(), r[304:330].strip())
for r in recs(f"{RUN}/tran.dat", 350): con.execute("insert into transacao values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", tx(r))
for r in recs(f"{RUN}/rejects.dat", 430):
    cd = int(r[350:354]); con.execute("insert into rejeicao values (?,?,?,?,?,?,?)", (r[0:16], float(zoned_decode(r[132:143],2)), r[262:278], r[278:304].strip(), cd, r[354:430].strip(), D["motivos_rejeicao"][str(cd)]))
con.commit(); print({t: con.execute(f"select count(*) from {t}").fetchone()[0] for t in ["conta","cartao","transacao","rejeicao","saldo_categoria","categoria_transacao"]})
