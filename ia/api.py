"""API somente-leitura sobre os dados migrados: a porta de entrada para assistentes de IA.
Sem dependências externas. Uso: python3 api.py carddemo.db 8077"""
import json, sqlite3, sys, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
DB = sys.argv[1] if len(sys.argv) > 1 else "carddemo.db"
import os
DIC = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dicionario.json")))

def q(sql, *a):
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    return [dict(r) for r in con.execute(sql, a)]

def conta(cid):
    r = q("select * from conta where conta_id=?", int(cid))
    if not r: return None
    c = r[0]; uso = c["credito_ciclo"] - c["debito_ciclo"]
    c["uso_ciclo_para_limite"] = round(uso, 2)
    c["percentual_limite"] = round(100 * uso / c["limite_credito"], 1) if c["limite_credito"] else None
    c["saldos_por_categoria"] = q("""select s.tipo_cd, s.categoria_cd, c.descricao, s.saldo from saldo_categoria s
        left join categoria_transacao c using (tipo_cd, categoria_cd) where conta_id=? order by 1,2""", int(cid))
    return c

def status_transacao(tid):
    t = q("select * from transacao where transacao_id=?", tid)
    if t: return {"status": "lancada", **t[0]}
    r = q("select * from rejeicao where transacao_id=?", tid)
    if r: return {"status": "rejeitada", **r[0], "regra": {100:"R1",101:"R2",102:"R3",103:"R4"}[r[0]["motivo_cd"]]}
    return None

ROUTES = [
    (r"^/contas/(\d+)$", lambda m, p: conta(m[1])),
    (r"^/contas/(\d+)/transacoes$", lambda m, p: q("select * from transacao where conta_id=? order by criada_em desc limit ?", int(m[1]), int(p.get("limite", ["50"])[0]))),
    (r"^/transacoes/(\w+)$", lambda m, p: status_transacao(m[1])),
    (r"^/rejeicoes$", lambda m, p: q("select * from rejeicao where (? is null or motivo_cd=?) limit ?", p.get("motivo", [None])[0], p.get("motivo", [None])[0], int(p.get("limite", ["50"])[0]))),
    (r"^/resumo$", lambda m, p: {"lancadas": q("select count(*) n, round(sum(valor),2) total from transacao")[0],
        "rejeicoes_por_motivo": q("select motivo_cd, explicacao, count(*) n, round(sum(valor),2) total from rejeicao group by 1,2 order by 1"),
        "contas_acima_de_90pct": q("select conta_id, limite_credito, round(credito_ciclo-debito_ciclo,2) uso from conta where limite_credito>0 and (credito_ciclo-debito_ciclo) > 0.9*limite_credito order by uso desc limit 10")}),
    (r"^/dicionario$", lambda m, p: DIC),
]

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        for pat, fn in ROUTES:
            m = re.match(pat, u.path)
            if m:
                data = fn(m, parse_qs(u.query)); code = 200 if data is not None else 404
                body = json.dumps(data if data is not None else {"erro": "não encontrado"}, ensure_ascii=False, default=str).encode()
                self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
        self.send_response(404); self.end_headers()
    def log_message(self, *a): pass

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2]) if len(sys.argv) > 2 else 8077), H).serve_forever()
