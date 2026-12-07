"""Pure pricing, message formatting and local settings; no network dependencies."""
from __future__ import annotations

import json
import os
import re
import string
import sys
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import quote

CENT = Decimal("0.01")
MAX_MONEY = Decimal("999999999.99")
DEFAULT_RATES = {"debito": "1.03", **{str(n): v for a, b, v in (
    (1, 1, "1.068"), (2, 2, "1.085"), (3, 5, "1.095"), (6, 10, "1.13"), (11, 11, "1.15"),
    (12, 12, "1.155"), (13, 13, "1.17"), (14, 16, "1.20"), (17, 17, "1.24"), (18, 18, "1.25"),
)
    for n in range(a, b + 1)}}
DEFAULT_TEMPLATE = ("*AiTrend | Sua próxima conquista*\n\n*Modelo:* {venda_modelo}\nCapacidade: {venda_capacidade}\nCor: {venda_cor}\n"
    "Preço: {venda_preco}\n\n*Aparelho na troca:* {troca_modelo}\nCapacidade na troca: {troca_capacidade}\n"
    "Cor na troca: {troca_cor}\nValor na troca: {troca_valor}\n\n*PIX: {pix}*\nDébito: {debito}\n{pagamentos}\n\n"
    "Fale com a gente para fechar seu pedido!"
)
FIELDS = {
    "modelo", "capacidade", "cor", "preco_pix", "modelo_recebido", "capacidade_recebido", "cor_recebido",
    "desconto", "saldo", "pix", "debito", "pagamentos", "venda_modelo", "venda_capacidade", "venda_cor",
    "venda_preco", "troca_modelo", "troca_capacidade", "troca_cor", "troca_valor"}
TRADE_TEMPLATE = ("Aparelho na troca: {troca_modelo}\nCapacidade na troca: {troca_capacidade}\n"
    "Cor na troca: {troca_cor}\nValor na troca: {troca_valor}")


def rounded(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def money(value: Decimal) -> str:
    return "R$ " + f"{rounded(value):,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def parse_money(text: str, *, optional: bool = False) -> Decimal:
    value = text.strip().replace("R$", "").strip()
    if not value and optional:
        return Decimal("0.00")

    if "," in value:
        if not re.fullmatch(r"(?:\d+|\d{1,3}(?:\.\d{3})+),\d{1,2}", value):
            raise ValueError("Use um valor como 4.500,00 ou 4500,00.")
        value = value.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+", value):
        value = value.replace(".", "")
    elif not re.fullmatch(r"\d+(?:\.\d{1,2})?", value):
        raise ValueError("Informe um valor positivo com até duas casas decimais.")
    result = Decimal(value)
    if result > MAX_MONEY:
        raise ValueError("Valor acima do limite de R$ 999.999.999,99.")
    return rounded(result)


def parse_rate(text: str) -> Decimal:
    try:
        value = Decimal(str(text).strip().replace(",", "."))
    except InvalidOperation:
        raise ValueError("Multiplicador inválido.") from None
    if not value.is_finite() or not Decimal("0") < value <= Decimal("100"):
        raise ValueError("Multiplicadores devem ser maiores que zero e no máximo 100.")
    if value.as_tuple().exponent < -6:
        raise ValueError("Use até seis casas decimais no multiplicador.")
    return value


def validate_template(template: str) -> None:
    if not template.strip() or len(template) > 10000:
        raise ValueError("O template deve ter entre 1 e 10.000 caracteres.")
    seen = set()
    try:
        for _, field, spec, conv in string.Formatter().parse(template):
            if field is None: continue
            if field not in FIELDS or spec or conv:
                raise ValueError("Use somente os campos listados, sem formatação extra.")
            seen.add(field)
    except ValueError as exc:
        raise ValueError(f"Template inválido: {exc}") from None
    if "pix" not in seen:
        raise ValueError("O template precisa conter {pix}, que é o valor PIX obrigatório.")


@dataclass(frozen=True)
class Payment:
    count: int
    total: Decimal
    installment: Decimal

    def line(self) -> str:
        if self.count == 0:
            return f"Débito: {money(self.total)}"
        return f"{self.count}x de {money(self.installment)} | total {money(self.total)}"


def calculate(price: Decimal, discount: Decimal, rates: dict, selected: list[int], debit: bool):
    if not (price.is_finite() and discount.is_finite()) or min(price, discount) < 0:
        raise ValueError("Preço e desconto devem ser valores não negativos.")
    if max(price, discount) > MAX_MONEY:
        raise ValueError("Valor acima do limite permitido.")
    balance = rounded(price - discount)
    if balance < 0:
        raise ValueError("O desconto não pode ser maior que o preço PIX.")
    rows = []
    keys = (["debito"] if debit else []) + [str(n) for n in sorted(set(selected))]
    for key in keys:
        if key not in DEFAULT_RATES:
            raise ValueError("Selecione parcelas entre 1x e 18x.")
        n = 0 if key == "debito" else int(key)
        installment = rounded(balance * parse_rate(rates[key]) / (n or 1))
        total = installment * (n or 1)
        rows.append(Payment(n, total, installment))
    return balance, rows


def message(model: str, capacity: str, received: str, price: Decimal, discount: Decimal, balance: Decimal,
            rows: list[Payment], template: str, received_capacity: str = "", color: str = "",
            received_color: str = "") -> str:
    if not model.strip():
        raise ValueError("Informe o modelo do aparelho.")
    validate_template(template)
    payments = "\n".join(r.line() for r in rows if r.count > 0)
    debit = next((money(r.total) for r in rows if r.count == 0), "")
    exchange_capacity = received_capacity.strip() if received.strip() else ""
    exchange_color = received_color.strip() if received.strip() else ""
    exchange_value = money(discount) if discount > 0 else ""
    values = dict(modelo=model.strip(), capacidade=capacity.strip(), cor=color.strip(), preco_pix=money(price),
                  modelo_recebido=received.strip(), capacidade_recebido=exchange_capacity, cor_recebido=exchange_color,
                  desconto=exchange_value, saldo=money(balance), pix=money(balance), debito=debit, pagamentos=payments,
                  venda_modelo=model.strip(), venda_capacidade=capacity.strip(), venda_cor=color.strip(), venda_preco=money(price),
                  troca_modelo=received.strip(), troca_capacidade=exchange_capacity, troca_cor=exchange_color, troca_valor=exchange_value)
    lines = []
    for line in template.split("\n"):
        fields = [field for _, field, _, _ in string.Formatter().parse(line) if field is not None]
        if fields and not any(values[field] for field in fields):
            continue
        lines.append(line.format(**values))
    result = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", result).strip()


def whatsapp_url(text: str) -> str:
    return "https://wa.me/?text=" + quote(text, safe="")


def defaults() -> dict:
    return {"version": 1, "template_version": 3, "rates": deepcopy(DEFAULT_RATES), "template": DEFAULT_TEMPLATE,
            "selection": {"debit": False, "installments": list(range(1, 19))},
            "last": {"model": "iPhone 16", "capacity": "128 GB", "color": "", "price": "", "discount": "",
                     "received": "", "received_capacity": "", "received_color": ""}}


def config_dir() -> Path:
    override = os.environ.get("AITREND_CONFIG_DIR")
    if override:
        return Path(override)
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "AiTrendCalculator"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "AiTrendCalculator"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "AiTrendCalculator"


class SettingsStore:
    def __init__(self, directory: Path | None = None):
        self.directory = directory or config_dir()
        self.path = self.directory / "settings.json"
        self.notice = ""

    def save(self, data: dict) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temp, self.path)

    def load(self) -> dict:
        if not self.path.exists():
            data = defaults()
            self.save(data)
            return data
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            data = defaults()
            if not isinstance(raw, dict) or raw.get("version") != 1:
                raise ValueError("Versão de configuração inválida.")
            for key in DEFAULT_RATES:
                data["rates"][key] = str(parse_rate(raw["rates"][key]))
            template = raw["template"]
            original_template = template
            if isinstance(template, str):
                if "{pix}" not in template and "{pagamentos}" in template:
                    template = template.replace("{pagamentos}", "*PIX: {pix}*\nDébito: {debito}\n{pagamentos}")
                template = template.replace("{troca}", TRADE_TEMPLATE)
                aliases = {"modelo": "venda_modelo", "capacidade": "venda_capacidade", "cor": "venda_cor",
                           "preco_pix": "venda_preco", "modelo_recebido": "troca_modelo",
                           "capacidade_recebido": "troca_capacidade", "cor_recebido": "troca_cor", "desconto": "troca_valor"}
                if raw.get("template_version", 1) < 3:
                    for old, new in aliases.items():
                        template = template.replace("{" + old + "}", "{" + new + "}")
                    template = re.sub(r"(?m)^([ \t]*)\{debito\}[ \t]*$", r"\1Débito: {debito}", template)
            validate_template(template)
            data["template"] = template
            selection = raw["selection"]
            if type(selection["debit"]) is not bool or not isinstance(selection["installments"], list):
                raise ValueError("Seleção inválida.")
            if any(type(n) is not int or not 1 <= n <= 18 for n in selection["installments"]):
                raise ValueError("Parcelas inválidas.")
            data["selection"] = {"debit": selection["debit"], "installments": sorted(set(selection["installments"]))}
            for key in data["last"]:
                val = raw.get("last", {}).get(key, "")
                if not isinstance(val, str) or len(val) > 500:
                    raise ValueError("Campo salvo inválido.")
                data["last"][key] = val
            if template != original_template or raw.get("template_version", 1) < 3:
                self.save(data)
            return data
        except (ValueError, KeyError, TypeError, AttributeError):
            backup = self.path.with_name(f"settings.invalid-{datetime.now():%Y%m%d-%H%M%S-%f}.json")
            self.path.replace(backup)
            self.notice = f"Configuração inválida. Padrões restaurados; cópia preservada em {backup.name}."
            data = defaults()
            self.save(data)
            return data
