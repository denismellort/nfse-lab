"""Filtros de apresentação compartilhados pelas telas de solicitação.

``brl`` formata ``Decimal`` em pt-BR (milhar com ponto, centavos com vírgula,
prefixo ``R$``) sem nunca passar por ``float`` — a exibição não decide regra
de negócio.
"""
from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def brl(value):
    """Formata ``value`` (``Decimal`` ou equivalente) como moeda pt-BR.

    Valor ausente ou não numérico retorna "—" em vez de estourar ou exibir
    o valor bruto.
    """
    if value is None or value == "":
        return "—"
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return "—"

    quantized = amount.quantize(Decimal("0.01"))
    sign = "-" if quantized < 0 else ""
    integer_part, _, decimal_part = f"{abs(quantized):.2f}".partition(".")

    grouped = []
    while len(integer_part) > 3:
        grouped.insert(0, integer_part[-3:])
        integer_part = integer_part[:-3]
    grouped.insert(0, integer_part)

    return f"{sign}R$ {'.'.join(grouped)},{decimal_part}"
