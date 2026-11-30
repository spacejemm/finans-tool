from app.portfolio import normalize_symbol, parse_portfolio_md

SAMPLE = """# Portföy

Açıklama satırı, tablo dışı | yok sayılır

| Sembol | Adet | Ort. maliyet | Alt portföy |
|---|---|---|---|
| AAA | 10 | $12.50 | P1 |
| BRK.B | 1.5 | $1,234.56 | P2 |
| bad | 1 | $1 | P1 |
"""


def test_parse_portfolio_md(tmp_path):
    f = tmp_path / "portfolio.md"
    f.write_text(SAMPLE, encoding="utf-8")
    pos = {p.symbol: p for p in parse_portfolio_md(f)}
    assert set(pos) == {"AAA", "BRK.B"}
    assert pos["AAA"].shares == 10 and pos["AAA"].avg_cost == 12.5
    assert pos["BRK.B"].avg_cost == 1234.56 and pos["BRK.B"].sub_portfolio == "P2"


def test_normalize_symbol():
    assert normalize_symbol(" brk-b ") == "BRK.B"
    assert normalize_symbol("googl") == "GOOGL"
    assert normalize_symbol("12AB") is None
    assert normalize_symbol("A B") is None
    assert normalize_symbol("<script>") is None
