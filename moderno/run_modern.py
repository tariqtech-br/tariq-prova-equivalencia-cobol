"""Roda a versão moderna e grava as saídas no mesmo formato do legado."""
import sys, os, json
from posting import load_inputs, post_daily
data_dir, daily, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
xref, accounts, tcatbal = load_inputs(data_dir)
res = post_daily(open(daily, encoding="latin-1"), xref, accounts, tcatbal)
open(f"{out}/acct.dat", "w", encoding="latin-1").write("".join(accounts[k].to_record() for k in sorted(accounts)))
open(f"{out}/tcatbal.dat", "w", encoding="latin-1").write("".join(tcatbal[k] for k in sorted(tcatbal)))
open(f"{out}/tran.dat", "w", encoding="latin-1").write("".join(res.transactions[k] for k in sorted(res.transactions)))
open(f"{out}/rejects.dat", "w", encoding="latin-1").write("".join(res.rejects))
json.dump({"processed": res.processed, "rejected": res.rejected, "return_code": res.return_code}, open(f"{out}/summary.json", "w"))
json.dump(res.events, open(f"{out}/events.json", "w"), indent=1)
print(f"processadas={res.processed} rejeitadas={res.rejected} rc={res.return_code}")
