from __future__ import annotations


def digito_verificador(clave_sin_digito: str) -> int:
    """Digito verificador (modulo 11) de los 48 primeros digitos de una clave de acceso del SRI."""
    total = 0
    mult = 7
    for d in clave_sin_digito:
        total += int(d) * mult
        mult -= 1
        if mult < 2:
            mult = 7
    resultado = 11 - (total % 11)
    if resultado == 10:
        return 1
    if resultado == 11:
        return 0
    return resultado


def clave_acceso_valida(clave: str) -> bool:
    """49 digitos con el digito verificador correcto."""
    return isinstance(clave, str) and len(clave) == 49 and clave.isdigit() and int(clave[48]) == digito_verificador(clave[:48])
