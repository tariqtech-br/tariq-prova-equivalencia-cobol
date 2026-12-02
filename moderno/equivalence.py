"""Prova de equivalência: compara campo a campo as saídas do legado e da versão moderna.
Único campo excluído: carimbo de processamento (TRAN-PROC-TS), que depende do relógio."""
import sys, json, re
from legacy_format import zoned_decode

def recs(path, n):
    b = open(path, encoding="latin-1").read()
    return [b[i:i+n] for i in range(0, len(b), n)]

LAYOUTS = {
 "contas":    ("acct.dat", 300, lambda r: r[0:11], {"saldo_atual":(12,24),"credito_ciclo":(78,90),"debito_ciclo":(90,102),"registro_completo":(0,300)}),
 "saldos_categoria": ("tcatbal.dat", 50, lambda r: r[0:17], {"saldo":(17,28),"registro_completo":(0,50)}),
 "transacoes_lancadas": ("tran.dat", 350, lambda r: r[0:16], {"registro_sem_carimbo":None}),
 "rejeitos": ("rejects.dat", 430, lambda r: r[0:16], {"codigo_motivo":(350,354),"registro_completo":(0,430)}),
}

def compare(a_dir, b_dir):
    report = {"conjuntos": {}, "divergencias": []}
    for name, (f, n, key, fields) in LAYOUTS.items():
        A = {key(r): r for r in recs(f"{a_dir}/{f}", n)}
        B = {key(r): r for r in recs(f"{b_dir}/{f}", n)}
        div = 0
        for k in sorted(set(A) | set(B)):
            if k not in A or k not in B:
                div += 1; report["divergencias"].append({"conjunto": name, "chave": k, "problema": "registro só em um lado"}); continue
            for fld, rng in fields.items():
                if rng is None:
                    a, b = A[k][:304] + A[k][330:], B[k][:304] + B[k][330:]
                else:
                    a, b = A[k][rng[0]:rng[1]], B[k][rng[0]:rng[1]]
                if a != b:
                    div += 1; report["divergencias"].append({"conjunto": name, "chave": k, "campo": fld, "legado": a.strip()[:60], "moderno": b.strip()[:60]})
        report["conjuntos"][name] = {"registros_legado": len(A), "registros_moderno": len(B), "divergencias": div}
    report["equivalente"] = not report["divergencias"]
    return report

if __name__ == "__main__":
    r = compare(sys.argv[1], sys.argv[2])
    json.dump(r, open(sys.argv[3], "w"), indent=1, ensure_ascii=False)
    for k, v in r["conjuntos"].items(): print(f"{k:22} legado={v['registros_legado']:4} moderno={v['registros_moderno']:4} divergências={v['divergencias']}")
    print("EQUIVALENTE" if r["equivalente"] else f"DIVERGENTE ({len(r['divergencias'])})")
    for d in r["divergencias"][:8]: print(d)
