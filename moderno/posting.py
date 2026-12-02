"""Lançamento diário de transações de cartão (versão moderna do CBTRN02C).

Regras de negócio extraídas do programa legado e preservadas aqui, uma a uma:
  R1  O cartão precisa existir no cadastro cartão-conta; senão rejeita com código 100.
  R2  A conta do cartão precisa existir; senão rejeita com código 101.
  R3  Limite: (crédito do ciclo - débito do ciclo + valor) <= limite de crédito; senão código 102.
      O cálculo usa um campo intermediário de 9 dígitos inteiros: valores maiores são truncados
      sem aviso (comportamento herdado, preservado e sinalizado como risco).
  R4  Validade: a data de expiração da conta >= data da transação; senão código 103.
      R4 é avaliada depois de R3 e SOBRESCREVE o código 102 quando as duas falham.
  R5  Transação aceita soma o valor ao saldo da categoria (conta, tipo, categoria);
      se o saldo da categoria não existir, ele é criado.
  R5b Ao criar o saldo, a área livre (FILLER) herda o conteúdo do último saldo lido na execução
      (ou brancos, se nenhum foi lido). O INITIALIZE do legado não limpa FILLER: estado oculto.
  R6  Transação aceita soma o valor ao saldo atual da conta e, conforme o sinal,
      ao crédito do ciclo (valor >= 0) ou ao débito do ciclo (valor < 0).
  R7  Transação aceita é gravada no arquivo de transações com o carimbo de processamento.
  R8  Transação rejeitada é gravada no arquivo de rejeitos com código e descrição.
  R9  Se houver ao menos uma rejeição, o processamento termina com código de retorno 4.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from datetime import datetime
from legacy_format import zoned_decode, zoned_encode, truncate, fixed

REASONS = {
    100: "INVALID CARD NUMBER FOUND",
    101: "ACCOUNT RECORD NOT FOUND",
    102: "OVERLIMIT TRANSACTION",
    103: "TRANSACTION RECEIVED AFTER ACCT EXPIRATION",
}


@dataclass
class Account:
    raw: str                      # registro legado completo (300 posições)
    acct_id: str
    curr_bal: Decimal
    credit_limit: Decimal
    expiration_date: str
    cyc_credit: Decimal
    cyc_debit: Decimal

    @classmethod
    def parse(cls, line: str) -> "Account":
        r = fixed(line, 300)
        return cls(r, r[0:11], zoned_decode(r[12:24], 2), zoned_decode(r[24:36], 2),
                   r[58:68], zoned_decode(r[78:90], 2), zoned_decode(r[90:102], 2))

    def to_record(self) -> str:
        r = self.raw
        r = r[:12] + zoned_encode(self.curr_bal, 10, 2) + r[24:]
        r = r[:78] + zoned_encode(self.cyc_credit, 10, 2) + zoned_encode(self.cyc_debit, 10, 2) + r[102:]
        return r


@dataclass
class DailyTransaction:
    raw: str
    tran_id: str
    type_cd: str
    cat_cd: str
    amount: Decimal
    card_num: str
    orig_ts: str

    @classmethod
    def parse(cls, line: str) -> "DailyTransaction":
        r = fixed(line, 350)
        return cls(r, r[0:16], r[16:18], r[18:22], zoned_decode(r[132:143], 2), r[262:278], r[278:304])


@dataclass
class PostingResult:
    processed: int = 0
    rejected: int = 0
    transactions: dict = field(default_factory=dict)   # tran_id -> registro gravado
    rejects: list = field(default_factory=list)        # registros de rejeito (430 posições)
    events: list = field(default_factory=list)         # trilha de auditoria legível

    @property
    def return_code(self) -> int:
        return 4 if self.rejected else 0                # R9


def validate(t: DailyTransaction, xref: dict, accounts: dict) -> tuple[int, Account | None]:
    acct_id = xref.get(t.card_num)
    if acct_id is None:
        return 100, None                                 # R1
    acct = accounts.get(acct_id)
    if acct is None:
        return 101, None                                 # R2
    reason = 0
    temp = truncate(acct.cyc_credit - acct.cyc_debit + t.amount, 9, 2)
    if not acct.credit_limit >= temp:
        reason = 102                                     # R3
    if not acct.expiration_date >= t.orig_ts[:10]:
        reason = 103                                     # R4 (sobrescreve 102)
    return reason, acct


def post_daily(daily_lines, xref: dict, accounts: dict, tcatbal: dict, now: datetime | None = None) -> PostingResult:
    """Processa o arquivo diário. `accounts` e `tcatbal` são atualizados no lugar."""
    res = PostingResult()
    ws_tcat_filler = " " * 22   # R5b: memória de trabalho do legado (começa em branco)
    for line in daily_lines:
        t = DailyTransaction.parse(line)
        res.processed += 1
        reason, acct = validate(t, xref, accounts)
        if reason:
            res.rejected += 1
            trailer = str(reason).rjust(4, "0") + REASONS[reason].ljust(76)
            res.rejects.append(t.raw + trailer)          # R8
            res.events.append({"tran_id": t.tran_id, "status": "rejected", "reason": reason, "description": REASONS[reason]})
            continue
        key = acct.acct_id + t.type_cd + t.cat_cd        # R5
        if key in tcatbal:
            rec = tcatbal[key]
            ws_tcat_filler = rec[28:50]                  # leitura bem-sucedida sobrescreve a memória
            bal = zoned_decode(rec[17:28], 2) + t.amount
            tcatbal[key] = rec[:17] + zoned_encode(truncate(bal, 9, 2), 9, 2) + rec[28:]
        else:
            tcatbal[key] = key + zoned_encode(truncate(t.amount, 9, 2), 9, 2) + ws_tcat_filler   # R5b: herda a área livre do último saldo lido
        acct.curr_bal = truncate(acct.curr_bal + t.amount, 10, 2)   # R6
        if t.amount >= 0:
            acct.cyc_credit = truncate(acct.cyc_credit + t.amount, 10, 2)
        else:
            acct.cyc_debit = truncate(acct.cyc_debit + t.amount, 10, 2)
        ts = (now or datetime.now()).strftime("%Y-%m-%d-%H.%M.%S.%f")[:26]
        res.transactions[t.tran_id] = t.raw[:304] + ts.ljust(26) + t.raw[330:350]   # R7
        res.events.append({"tran_id": t.tran_id, "status": "posted", "account": acct.acct_id, "amount": str(t.amount)})
    return res


def load_inputs(data_dir: str):
    xref, accounts, tcatbal = {}, {}, {}
    for line in open(f"{data_dir}/cardxref.txt", encoding="latin-1"):
        r = fixed(line, 50)
        xref[r[0:16]] = r[25:36]
    for line in open(f"{data_dir}/acctdata.txt", encoding="latin-1"):
        a = Account.parse(line)
        accounts[a.acct_id] = a
    for line in open(f"{data_dir}/tcatbal.txt", encoding="latin-1"):
        r = fixed(line, 50)
        tcatbal[r[0:17]] = r
    return xref, accounts, tcatbal
