# Módulo 2 (TP2) - Remoção de superfícies escondidas

# executar: python3 modulos/modulo2_2.py ../data/dados_modelos3D/tree3D_Nterm016.vtk(opcional)

import sys
import math
import time
from pathlib import Path

import numpy as np
import pyvista as pv

sys.path.append(str(Path(__file__).resolve().parent.parent))
from modulos.var_global import PATH_FILE_MOD2_2
from modulos.modulo1_2 import (criar_plotter, carregar_cena, botao_checkbox)

# constantes
TAMANHO_IMAGEM = 300
COR_FUNDO = (255, 255, 255)
INFINITO = 1.0e30
DISTANCIA_MIN = 1.0e-6



def cor_por_raio(raio, rmin, rmax):
    if rmax > rmin:
        t = (raio - rmin) / (rmax - rmin)
    else:
        t = 0.0
    return (t, 0.5, 1.0 - t)


def mostrar_imagem(plotter, imagem, nome, coluna, texto, primeira_vez):
    n = imagem.shape[0]
    plotter.subplot(0, coluna)
    try:
        grade = pv.ImageData(dimensions=(n + 1, n + 1, 1), spacing=(1.0, 1.0, 1.0), origin=(0.0, 0.0, 0.0))
    except AttributeError:
        grade = pv.UniformGrid(dims=(n + 1, n + 1, 1), spacing=(1.0, 1.0, 1.0), origin=(0.0, 0.0, 0.0))
    grade.cell_data["cor"] = imagem.reshape(-1, 3)

    kw = dict(scalars="cor", rgb=True, preference="cell", lighting=False,
              show_scalar_bar=False, name=nome)
    if not primeira_vez:
        kw["reset_camera"] = False
    plotter.add_mesh(grade, **kw)
    plotter.add_text(texto, position="upper_left", font_size=9, name="info_" + nome)
    if primeira_vez:
        plotter.view_xy()
        plotter.enable_parallel_projection()
    plotter.render()



# Câmera e projeção
def montar_camera(olho, alvo, up, fov, ortografica, escala_paralela):
    olho = np.array(olho, dtype=float)
    alvo = np.array(alvo, dtype=float)
    up = np.array(up, dtype=float)

    f = alvo - olho                        # direção para frente
    f = f / np.linalg.norm(f)
    s = np.cross(f, up)                    # direção para a direita
    s = s / np.linalg.norm(s)
    u = np.cross(s, f)                     # direção para cima (ortogonal)

    return {"olho": olho, "f": f, "s": s, "u": u, "fov": fov,
            "ortografica": ortografica, "escala_paralela": escala_paralela}


def obter_camera(plotter):
    renderer = plotter.renderers[0]
    posicao = renderer.camera_position
    camera = renderer.camera
    return montar_camera(posicao[0], posicao[1], posicao[2],
                         camera.view_angle, bool(camera.parallel_projection),
                         camera.parallel_scale)


def projetar_vertices(vertices, cam, n):
    relativo = vertices - cam["olho"]
    xe = relativo @ cam["s"]
    ye = relativo @ cam["u"]
    ze = relativo @ cam["f"]
    tg = math.tan(math.radians(cam["fov"]) / 2.0)

    if cam["ortografica"]:
        meia_altura = np.full(len(ze), cam["escala_paralela"])
        valido = np.ones(len(ze), dtype=bool)
    else:
        valido = ze > DISTANCIA_MIN
        meia_altura = np.where(valido, ze * tg, 1.0)

    px = (xe / meia_altura + 1.0) / 2.0 * n
    py = (ye / meia_altura + 1.0) / 2.0 * n
    return px, py, ze, valido


def vetor_visao(ponto, cam):
    if cam["ortografica"]:
        return -cam["f"]
    return cam["olho"] - ponto


# 1) Back-Face Culling
def eh_face_frontal(v0, v1, v2, cam):
    u = v1 - v0
    w = v2 - v0
    N = np.cross(u, w)                          # normal da face (aponta para fora)
    centroide = (v0 + v1 + v2) / 3.0
    V = vetor_visao(centroide, cam)
    d = np.dot(N, V)
    return d > 0.0, N, V, d


def area_assinada_2d(x0, y0, x1, y1, x2, y2):
    return 0.5 * (x0 * (y1 - y2) + x1 * (y2 - y0) + x2 * (y0 - y1))



# 3) Algoritmo do Pintor
def ordenar_pintor(lista):
    lista.sort(key=lambda tri: tri["z_medio"], reverse=True)


# 2) Z-Buffer (rasterização)
def profundidade(alfa, beta, gama, z0, z1, z2, ortografica):
    if ortografica:
        return alfa * z0 + beta * z1 + gama * z2
    return 1.0 / (alfa / z0 + beta / z1 + gama / z2)


def rasterizar_triangulo(tri, zbuf, cbuf, opcoes, ortografica, stats):
    n = cbuf.shape[0]
    x0, y0, z0 = tri["p0"]
    x1, y1, z1 = tri["p1"]
    x2, y2, z2 = tri["p2"]
    cor = tri["cor"]

    x_min = max(0, int(math.floor(min(x0, x1, x2))))
    x_max = min(n - 1, int(math.ceil(max(x0, x1, x2))))
    y_min = max(0, int(math.floor(min(y0, y1, y2))))
    y_max = min(n - 1, int(math.ceil(max(y0, y1, y2))))

    det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(det) < 1e-12:
        return

    for y in range(y_min, y_max + 1):
        for x in range(x_min, x_max + 1):
            px = x + 0.5
            py = y + 0.5
            alfa = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / det
            beta = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / det
            gama = 1.0 - alfa - beta

            if alfa >= 0 and beta >= 0 and gama >= 0:
                stats["fragmentos"] += 1
                z = profundidade(alfa, beta, gama, z0, z1, z2, ortografica)
                if opcoes["zbuffer"]:
                    if z < zbuf[y, x]:
                        zbuf[y, x] = z
                        cbuf[y, x] = cor
                        stats["gravados"] += 1
                    else:
                        stats["rejeitados_z"] += 1
                else:
                    cbuf[y, x] = cor
                    stats["gravados"] += 1



#completo
def preparar_triangulos(malha, cam, px, py, pz, valido, opcoes, stats):
    vertices = malha["vertices"]
    lista = []

    for i in range(len(malha["triangulos"])):
        a, b, c = malha["triangulos"][i]
        if not (valido[a] and valido[b] and valido[c]):
            stats["fora_da_camera"] += 1
            continue

        frontal, N, V, d = eh_face_frontal(vertices[a], vertices[b], vertices[c], cam)

        area = area_assinada_2d(px[a], py[a], px[b], py[b], px[c], py[c])
        if (area > 0) != frontal:
            stats["divergencias_2d"] += 1

        if opcoes["culling"] and not frontal:
            stats["descartados"] += 1
            continue

        base = cor_por_raio(malha["raio_tri"][i], malha["rmin"], malha["rmax"])
        produto = np.linalg.norm(N) * np.linalg.norm(V)
        if produto > 0:
            cosseno = d / produto
        else:
            cosseno = 0.0

        if frontal:
            fator = 0.25 + 0.75 * cosseno 
        else:
            fator = 0.25 + 0.75 * (-cosseno)
            
        cor = (int(255 * base[0] * fator), int(255 * base[1] * fator), int(255 * base[2] * fator))

        lista.append({
            "p0": (px[a], py[a], pz[a]),
            "p1": (px[b], py[b], pz[b]),
            "p2": (px[c], py[c], pz[c]),
            "z_medio": (pz[a] + pz[b] + pz[c]) / 3.0,
            "cor": cor,
        })
    return lista


def renderizar(malha, cam, opcoes, n=TAMANHO_IMAGEM):
    inicio = time.time()
    stats = {"total": len(malha["triangulos"]), "descartados": 0, "fora_da_camera": 0,
             "divergencias_2d": 0, "fragmentos": 0, "gravados": 0, "rejeitados_z": 0}

    px, py, pz, valido = projetar_vertices(malha["vertices"], cam, n)
    lista = preparar_triangulos(malha, cam, px, py, pz, valido, opcoes, stats)

    if opcoes["pintor"]:
        ordenar_pintor(lista)

    cbuf = np.zeros((n, n, 3), dtype=np.uint8)
    cbuf[:, :] = COR_FUNDO
    zbuf = np.full((n, n), INFINITO)

    for tri in lista:
        rasterizar_triangulo(tri, zbuf, cbuf, opcoes, cam["ortografica"], stats)

    stats["processados"] = len(lista)
    stats["tempo"] = time.time() - inicio #tempo de execução de cada
    return cbuf, stats


def texto_estatisticas(stats, opcoes, cam):
    projecao = "paralela" if cam["ortografica"] else "perspectiva"
    return (f"Módulo 2 | projeção {projecao}\n"
            f"Back-Face Culling: {'ON' if opcoes['culling'] else 'OFF'} | "
            f"Z-Buffer: {'ON' if opcoes['zbuffer'] else 'OFF'} | "
            f"Algoritmo do Pintor: {'ON' if opcoes['pintor'] else 'OFF'}\n"
            f"triângulos: {stats['total']} | descartados (back-face): {stats['descartados']} | "
            f"rasterizados: {stats['processados']}\n"
            f"fragmentos: {stats['fragmentos']} | gravados: {stats['gravados']} | "
            f"rejeitados pelo Z: {stats['rejeitados_z']}\n"
            f"tempo: {stats['tempo']:.2f} s")



# Interface
def configurar_modulo2(plotter, estado, coluna_imagem=1, x0=350, y0=740):
    opcoes = {"culling": True, "zbuffer": True, "pintor": False}
    controle = {"primeira_vez": True}
    estado["opcoes_visibilidade"] = opcoes

    plotter.add_text(
        "Algoritmos de Remoção de Superficie",
        position=(x0, y0 + 45),  #em cima do priemrio botao
        font_size=7,            
        name="titulo_modulo2"
    )

    def atualizar():
        cam = obter_camera(plotter)
        imagem, stats = renderizar(estado["malha"], cam, opcoes, TAMANHO_IMAGEM)
        texto = texto_estatisticas(stats, opcoes, cam)
        mostrar_imagem(plotter, imagem, "m2_imagem", coluna_imagem, texto, controle["primeira_vez"])
        controle["primeira_vez"] = False
        print(texto.replace("\n", " | "))

    def ao_culling(valor):
        opcoes["culling"] = bool(valor)
        atualizar()

    def ao_zbuffer(valor):
        opcoes["zbuffer"] = bool(valor)
        atualizar()

    botao_checkbox(plotter, "Back-Face Culling (N.V > 0)", True, ao_culling, x0, y0)
    botao_checkbox(plotter, "Z-Buffer (teste de profundidade)", True, ao_zbuffer, x0, y0 - 38)

    def ao_pintor(valor):
        opcoes["pintor"] = bool(valor)
        atualizar()

    plotter.add_checkbox_button_widget(
        ao_pintor,
        value=False,
        position=(x0, y0 - 76),
        size=28,
        color_on='green',
        color_off='grey'
    )
    plotter.add_text("Algoritmo do Pintor (ordena z)", position=(x0 + 32, y0 - 76 + 2), font_size=7, name="txt_painter")

    estado["ganchos"].append(atualizar)
    atualizar()


def executar(caminho):
    plotter, tamanho = criar_plotter(2)
    estado = carregar_cena(plotter, caminho, tamanho)
    configurar_modulo2(plotter, estado, coluna_imagem=1, x0=350, y0=600)
    plotter.show()
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        caminho = sys.argv[1]
    else:
        caminho = PATH_FILE_MOD2_2
    executar(caminho)