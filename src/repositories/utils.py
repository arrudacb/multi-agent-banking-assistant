import re
from datetime import date, datetime


def normalize_cpf(cpf: str) -> str:
    return re.sub(r"\D", "", cpf)


def format_cpf(cpf: str) -> str:
    digits = normalize_cpf(cpf)
    if len(digits) != 11:
        return cpf
    return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"


def parse_birth_date(value: str) -> date:
    value = value.strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Data inválida: {value}. Use DD/MM/AAAA.")
