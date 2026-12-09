# Integração final do TP2
# Uso: python3 integracao.py
# Opções do menu:
#   1) Módulo 1 - Geometria 3D (cilindros triangulados, vistas, projeção)
#   2) Módulo 2 - Back-Face Culling, Z-Buffer e Painter's
#   3) Módulo 3 - Fontes de luz e somberamento
#   4) Trocar o modelo VTK
#   0) Sair

import sys
import pyvista as pv
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from modulos import modulo1, modulo4, modulo6, modulo7, modulo1_2, modulo2_2, modulo3_2

#Tp1:
from modulos.modulo1 import executar
from modulos.modulo4 import executar
from modulos.modulo5 import aliasing_widgets
from modulos.modulo6 import executar
from modulos.modulo7 import recorte_interativo
import main

#Tp2:
from modulos.modulo1_2 import criar_plotter, carregar_cena
from modulos.modulo2_2 import configurar_modulo2
from modulos.modulo3_2 import executar
import modulos.var_global


def listar_modelos():
    pasta = Path(__file__).resolve().parent.parent / "data" / "dados_modelos3D"
    return sorted(pasta.glob("*.vtk"))


def escolher_modelo(atual):
    modelos = listar_modelos()
    if len(modelos) == 0:
        print("Nenhum modelo encontrado em ../data/dados_modelos3D")
        return atual
    print("\nModelos disponíveis:")
    for i in range(len(modelos)):
        print(f"  {i + 1}) {modelos[i].name}")
    escolha = input("Número do modelo (Enter mantém o atual): ").strip()
    if escolha.isdigit() and 1 <= int(escolha) <= len(modelos):
        return str(modelos[int(escolha) - 1])
    return atual


def menu(caminho):
    while True:
        print(f"Modelo atual: {caminho}")
        print("\nTP1 - Árvores CCO:")
        print("1) Módulo 1 - Leitura, primitivas e atributos")
        print("2) Módulo 4 - Rasterização de polígonos")
        print("3) Módulos: 1, 2, 3 e 5 - Integração de modelos")
        print("4) Módulo 6 - Recorte de segmentos de reta")
        print("5) Módulo 7 - Recorte de polígonos")
        print("\nTP2 - Árvores CCO:")
        print("6) Módulo 1 - Geometria 3D e cena")
        print("7) Módulo 2 - Remoção de superfícies escondidas")
        print("8) Módulo 3 - Iluminação e sombreamento")
        print("9) Trocar modelo")
        print("X) Sair")
        opcao = input("Opção: ").strip()
        
        #tp 1
        if opcao == "1": #modulo 1
            modulo1.executar(caminho)
        elif opcao == "2": #modulo 4
            modulo4.executar(caminho)
        elif opcao == "3": #modulo 1,2,3 e 5 juntos
            main.executar(caminho)
        elif opcao == "4": #modulo 6
            modulo6.executar(caminho)
        elif opcao == "5": #modulo 7
            modulo7.recorte_interativo()
        elif opcao == "6":
            modulo1_2.executar(caminho)
        elif opcao == "7":
            modulo2_2.executar(caminho)
        elif opcao == "8":
            modulo3_2.executar(caminho)
        elif opcao == "9":
            caminho = escolher_modelo(caminho)
        elif opcao == "X":
            print("Encerrando.")
            break
        else:
            print("Opção inválida.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        caminho = sys.argv[1]
    else:
        caminho = modulos.var_global.PATH_FILE_DEFAULT
    menu(caminho)