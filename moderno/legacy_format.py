"""Leitura e escrita dos registros de tamanho fixo do sistema legado.

Os números usam 'zoned decimal' com sinal embutido no último dígito
(convenção EBCDIC transposta para ASCII: '{'=+0, 'A'..'I'=+1..9, '}'=-0, 'J'..'R'=-1..9).
"""
from decimal import Decimal

_POS = "{ABCDEFGHI"
_NEG = "}JKLMNOPQR"


def zoned_decode(raw: str, decimals: int) -> Decimal:
    raw = raw.strip() or "0"
    last = raw[-1]
    if last in _POS:
        digits, sign = raw[:-1] + str(_POS.index(last)), 1
    elif last in _NEG:
        digits, sign = raw[:-1] + str(_NEG.index(last)), -1
    else:
        digits, sign = raw, 1
    return sign * Decimal(int(digits)).scaleb(-decimals)


def zoned_encode(value: Decimal, int_digits: int, decimals: int) -> str:
    n = int((abs(value).scaleb(decimals)).to_integral_value())
    s = str(n).rjust(int_digits + decimals, "0")[-(int_digits + decimals):]
    table = _NEG if value < 0 else _POS
    return s[:-1] + table[int(s[-1])]


def truncate(value: Decimal, int_digits: int, decimals: int) -> Decimal:
    """Truncamento silencioso de dígitos à esquerda, como no COBOL sem ON SIZE ERROR."""
    q = Decimal(1).scaleb(-decimals)
    v = value.quantize(q, rounding="ROUND_DOWN")
    mod = Decimal(10) ** int_digits
    sign = -1 if v < 0 else 1
    return sign * (abs(v) % mod)


def fixed(line: str, length: int) -> str:
    return line.rstrip("\r\n").ljust(length)[:length]
