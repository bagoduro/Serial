#!/usr/bin/env python3
# -*- coding: utf-8 -*-

HEX = "123456789ABCDEF"


def gerar_vizinhos(serial_base):
    """
    Exemplo:

    Base:
        3H04197PAG

    Gera:
        3H04191PAG
        3H04192PAG
        ...
        3H04199PAG
        3H0419APAG
        ...
        3H0419FPAG
    """

    serial_base = serial_base.upper().strip()

    inicio = serial_base[:2]
    meio = serial_base[2:7]
    final = serial_base[7:]

    # mantém tudo menos último HEX
    fixo = meio[:-1]

    resultados = []

    for h in HEX:
        novo_meio = fixo + h
        novo_serial = f"{inicio}{novo_meio}{final}"

        resultados.append(novo_serial)

    return resultados


def main():
    print("=== GERADOR DE VIZINHOS HEX ===\n")

    serial = input("Serial base: ")

    resultados = gerar_vizinhos(serial)

    arquivo = "vizinhos.txt"

    with open(arquivo, "w") as f:
        for r in resultados:
            print(r)
            f.write(r + "\n")

    print(f"\n✅ {len(resultados)} combinações salvas em: {arquivo}")


if __name__ == "__main__":
    main()
