"""Gera cenários adversariais a partir dos dados originais, roda legado e moderno e compara."""
import os, random, subprocess, json, shutil, sys
from legacy_format import zoned_encode, fixed
from decimal import Decimal
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("ORIGEM_DADOS", os.path.join(HERE, "..", "origem", "app", "data", "ASCII"))
BASE = os.path.join(HERE, "..", "execucoes", "cenarios")
def lines(f): return [l.rstrip("\r\n") for l in open(f"{SRC}/{f}", encoding="latin-1")]

def make(seed):
    rnd = random.Random(seed)
    acct = [fixed(l,300) for l in lines("acctdata.txt")]
    xref = [fixed(l,50) for l in lines("cardxref.txt")]
    daily = [fixed(l,350) for l in lines("dailytran.txt")]
    tags = {}
    # contas removidas -> código 101
    for i in rnd.sample(range(len(acct)), 2): acct[i] = None
    acct = [a for a in acct if a]
    # contas vencidas -> código 103 (algumas também estouram limite -> 103 sobrescreve 102)
    for i in rnd.sample(range(len(acct)), 5):
        acct[i] = acct[i][:58] + "2015-01-01" + acct[i][68:]
    # limites baixos -> mais 102
    for i in rnd.sample(range(len(acct)), 5):
        acct[i] = acct[i][:24] + zoned_encode(Decimal(rnd.randint(0,50000))/100, 10, 2) + acct[i][36:]
    # ciclo com crédito gigante -> estoura o campo intermediário de 9 dígitos (truncamento silencioso)
    for i in rnd.sample(range(len(acct)), 3):
        acct[i] = acct[i][:24] + zoned_encode(Decimal("9999999999.99"), 10, 2) + acct[i][36:]
        acct[i] = acct[i][:78] + zoned_encode(Decimal("9999990000.00"), 10, 2) + acct[i][90:]
    out = []
    for n, d in enumerate(daily):
        r = rnd.random()
        if r < 0.06:   # cartão inexistente -> 100
            d = d[:262] + str(rnd.randint(10**15, 10**16-1)) + d[278:]
        elif r < 0.25: # estorno/pagamento (valor negativo)
            d = d[:132] + zoned_encode(-Decimal(rnd.randint(1, 900000))/100, 9, 2) + d[143:]
        elif r < 0.30: # valor extremo -> testa truncamento do cálculo intermediário
            d = d[:132] + zoned_encode(Decimal(rnd.randint(10**9, 10**11-1))/100, 9, 2) + d[143:]
        elif r < 0.40: # centavos aleatórios
            d = d[:132] + zoned_encode(Decimal(rnd.randint(1, 10**7))/100, 9, 2) + d[143:]
        d = f"S{seed:03d}{n:012d}" + d[16:]  # IDs únicos por cenário
        out.append(d)
    rnd.shuffle(out)
    dd = f"{BASE}/{seed:03d}/in"; os.makedirs(dd, exist_ok=True)
    for f, data in (("acctdata.txt", acct), ("cardxref.txt", xref), ("dailytran.txt", out)):
        open(f"{dd}/{f}", "w", encoding="latin-1").write("\n".join(data) + "\n")
    shutil.copy(f"{SRC}/tcatbal.txt", dd)
    return dd

if __name__ == "__main__":
    shutil.rmtree(BASE, ignore_errors=True)
    N = int(sys.argv[1]); summary = []
    for s in range(1, N+1):
        dd = make(s); root = f"{BASE}/{s:03d}"
        subprocess.run(["bash", os.path.join(HERE, "..", "legado", "run_cobol.sh"), dd, f"{dd}/dailytran.txt", f"{root}/cobol"], check=True, capture_output=True)
        subprocess.run([sys.executable, os.path.join(HERE, "run_modern.py"), dd, f"{dd}/dailytran.txt", f"{root}/modern"], check=True, capture_output=True)
        from equivalence import compare
        rep = compare(f"{root}/cobol", f"{root}/modern")
        ev = json.load(open(f"{root}/modern/events.json"))
        reasons = {}
        for e in ev: reasons[e.get("reason") or "lançada"] = reasons.get(e.get("reason") or "lançada", 0) + 1
        rc = open(f"{root}/cobol/cobol_stdout.txt").read().split("RC=")[-1].strip()
        mrc = json.load(open(f"{root}/modern/summary.json"))["return_code"]
        summary.append({"cenario": s, "equivalente": rep["equivalente"] and str(mrc) == rc, "divergencias": len(rep["divergencias"]), "rc_legado": rc, "rc_moderno": mrc, "resultado": reasons, "exemplo": rep["divergencias"][:2]})
        print(s, "OK" if summary[-1]["equivalente"] else "DIVERGE", reasons, summary[-1]["exemplo"][:1])
    json.dump(summary, open(os.path.join(HERE, "..", "execucoes", "equivalencia_cenarios.json"),"w"), indent=1, ensure_ascii=False, default=str)
