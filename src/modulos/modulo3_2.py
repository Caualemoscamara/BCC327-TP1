# Módulo 3 (TP2) - Fontes de luz e sombreamento
#
# execução : python3 modulos/modulo3_2.py ../data/dados_modelos3D/tree3D_Nterm032.vtk

import sys
from pathlib import Path

import numpy as np
import pyvista as pv
from matplotlib.colors import ListedColormap

sys.path.append(str(Path(__file__).resolve().parent.parent))
from modulos.modulo1 import obter_raio
from modulos.var_global import PATH_FILE_MOD3_2

# constantes
N_LADOS = 8                 # lados de cada cilindro
FRACAO_RAIO_MAX = 0.015     # o maior vaso tem raio = 1,5% da diagonal do modelo
TITULO_BARRA = "Raio do Vaso"


# ler do arquivo
def ler_modelo(caminho):
    malha = pv.read(caminho)
    pontos = np.asarray(malha.points)

    nome_raio = None
    for nome in malha.array_names:
        if "raio" in nome.lower() or "radius" in nome.lower() or "radii" in nome.lower():
            nome_raio = nome
            break
    if nome_raio is None:
        print("ERRO: o arquivo não possui atributo de raio.")
        sys.exit(1)
    raios_celulas = malha.cell_data[nome_raio]

    segmentos = []
    raios = []
    for celula in range(malha.n_cells):
        ids = list(malha.get_cell(celula).point_ids)
        for i in range(len(ids) - 1):
            segmentos.append((ids[i], ids[i + 1]))
            raios.append(raios_celulas[celula])

    return pontos, segmentos, np.array(raios, dtype=float)


# Construção dos cilindros
def vetor_perpendicular(d):
    if abs(d[0]) <= abs(d[1]) and abs(d[0]) <= abs(d[2]):
        aux = np.array([1.0, 0.0, 0.0])
    elif abs(d[1]) <= abs(d[2]):
        aux = np.array([0.0, 1.0, 0.0])
    else:
        aux = np.array([0.0, 0.0, 1.0])
    u = np.cross(aux, d)
    return u / np.linalg.norm(u)


def construir_cilindros(pontos, segmentos, raios, n_lados=N_LADOS):
    minimo = pontos.min(axis=0)
    maximo = pontos.max(axis=0)
    diagonal = float(np.linalg.norm(maximo - minimo))
    centro = (minimo + maximo) / 2.0
    escala = FRACAO_RAIO_MAX * diagonal / float(raios.max())

    vertices = []
    triangulos = []
    raio_tri = []
    raio_vert = []

    for vaso in range(len(segmentos)):
        p1 = pontos[segmentos[vaso][0]]
        p2 = pontos[segmentos[vaso][1]]
        eixo = p2 - p1
        comprimento = np.linalg.norm(eixo)
        if comprimento < 1e-12:
            continue
        d = eixo / comprimento
        u = vetor_perpendicular(d)
        w = np.cross(d, u)
        r = raios[vaso] * escala
        raio_real = raios[vaso]

        base = len(vertices)
        for k in range(n_lados):
            ang = 2.0 * np.pi * k / n_lados
            direcao = np.cos(ang) * u + np.sin(ang) * w
            vertices.append(p1 + r * direcao)
            raio_vert.append(raio_real)
        for k in range(n_lados):
            ang = 2.0 * np.pi * k / n_lados
            direcao = np.cos(ang) * u + np.sin(ang) * w
            vertices.append(p2 + r * direcao)
            raio_vert.append(raio_real)

        for k in range(n_lados):
            k2 = (k + 1) % n_lados
            b0 = base + k
            b1 = base + k2
            t0 = base + n_lados + k
            t1 = base + n_lados + k2
            triangulos.append((b0, b1, t1))
            triangulos.append((b0, t1, t0))
            raio_tri.append(raio_real)
            raio_tri.append(raio_real)

        c_inf = len(vertices)
        vertices.append(p1)
        raio_vert.append(raio_real)
        for k in range(n_lados):
            ang = 2.0 * np.pi * k / n_lados
            vertices.append(p1 + r * (np.cos(ang) * u + np.sin(ang) * w))
            raio_vert.append(raio_real)
        for k in range(n_lados):
            k2 = (k + 1) % n_lados
            triangulos.append((c_inf, c_inf + 1 + k2, c_inf + 1 + k))
            raio_tri.append(raio_real)

        c_sup = len(vertices)
        vertices.append(p2)
        raio_vert.append(raio_real)
        for k in range(n_lados):
            ang = 2.0 * np.pi * k / n_lados
            vertices.append(p2 + r * (np.cos(ang) * u + np.sin(ang) * w))
            raio_vert.append(raio_real)
        for k in range(n_lados):
            k2 = (k + 1) % n_lados
            triangulos.append((c_sup, c_sup + 1 + k, c_sup + 1 + k2))
            raio_tri.append(raio_real)

    malha = {
        "vertices": np.array(vertices),
        "triangulos": np.array(triangulos, dtype=int),
        "raio_tri": np.array(raio_tri),
        "raio_vert": np.array(raio_vert),
        "rmin": float(raios.min()),
        "rmax": float(raios.max()),
        "centro": centro,
        "diagonal": diagonal,
        "n_vasos": len(segmentos),
    }
    return malha


# Cores
def mapa_rgb(n=256):
    t = np.linspace(0.0, 1.0, n)
    vermelho = t
    verde = np.full(n, 0.5)
    azul = 1.0 - t
    return ListedColormap(np.column_stack([vermelho, verde, azul]))


def criar_plotter(n_colunas=1):
    if n_colunas == 1:
        tamanho = [1100, 800]
    elif n_colunas == 2:
        tamanho = [1500, 800]
    else:
        tamanho = [1920, 1000]
    plotter = pv.Plotter(shape=(1, n_colunas), window_size=tamanho, lighting = "none")
    return plotter, tamanho


def criar_polydata(malha):
    n_tri = len(malha["triangulos"])
    faces = np.hstack([np.full((n_tri, 1), 3), malha["triangulos"]]).ravel()
    poly = pv.PolyData(malha["vertices"], faces)
    poly.cell_data["raio"] = malha["raio_tri"]
    return poly


def desenhar_arvore(plotter, estado, primeira_vez=False):
    plotter.subplot(0, 0)
    kw = dict(name="Arvore_CCO", smooth_shading=True, show_edges=estado["arestas"])
    if not primeira_vez:
        kw["reset_camera"] = False

    if estado["cor"]:
        plotter.add_mesh(estado["poly"], scalars="raio", cmap=mapa_rgb(),
                         clim=(estado["malha"]["rmin"], estado["malha"]["rmax"]),
                         scalar_bar_args={"title": TITULO_BARRA, "fmt": "%.4f"}, **kw)
    else:
        try:
            plotter.remove_scalar_bar(TITULO_BARRA)
        except Exception:
            pass
        plotter.add_mesh(estado["poly"], color="firebrick", show_scalar_bar=False, **kw)
    plotter.render()


def botao_checkbox(plotter, rotulo, valor, callback, x, y):
    plotter.subplot(0, 0)
    plotter.add_checkbox_button_widget(callback, value=valor, position=(x, y),
                                       size=28, color_on="green", color_off="grey")
    plotter.add_text(rotulo, position=(x + 38, y + 5), font_size=7, name="rot_" + rotulo)


def botao_radio(plotter, titulo, grupo, valor, acao, x, y):
    plotter.subplot(0, 0)
    plotter.add_radio_button_widget(callback=acao, radio_button_group=grupo, position=(x, y), value=valor, size=22)
    plotter.add_text(titulo, position=(x + 32, y + 2), font_size=7, name="rot_" + titulo)



def notificar_camera(estado):
    if estado["ocupado"]:
        return
    estado["ocupado"] = True
    for gancho in estado["ganchos"]:
        gancho()
    estado["ocupado"] = False


def ir_para_vista(plotter, estado, nome):
    plotter.subplot(0, 0)
    
    plotter.camera_position = nome
    plotter.render()
    notificar_camera(estado)


def widgets_modulo1(plotter, estado, x0, y0):
    y = y0

    def ao_cor(valor):
        estado["cor"] = bool(valor)
        desenhar_arvore(plotter, estado)

    def ao_arestas(valor):
        estado["arestas"] = bool(valor)
        desenhar_arvore(plotter, estado)

    botao_checkbox(plotter, "Cor em função do raio", True, ao_cor, x0, y)
    y -= 38


def configurar_eventos_camera(plotter, estado):
    def ao_terminar_interacao(obj, evento):
        if estado["auto"]:
            notificar_camera(estado)

    try:
        plotter.iren.add_observer("EndInteractionEvent", ao_terminar_interacao)
    except Exception:
        print("Aviso: atualização automática ao girar indisponível; use a tecla U.")

    def atualizar_agora():
        notificar_camera(estado)

    def alternar_auto():
        estado["auto"] = not estado["auto"]
        print("Atualização automática ao girar a câmera:", "ligada" if estado["auto"] else "desligada")

    plotter.add_key_event("u", atualizar_agora)
    plotter.add_key_event("k", alternar_auto)


def carregar_cena(plotter, caminho, tamanho_janela, x0=10, y0=700):
    mesh = pv.read(caminho)

    pontos, segmentos, raios = ler_modelo(caminho)
    _, _, raio_min, raio_max = obter_raio(mesh)

    malha = construir_cilindros(pontos, segmentos, raios)

    print(f"MODELO CARREGADO: {Path(caminho).name}")
    print(f"Número de pontos (vértices do CCO): {len(pontos)}")
    print(f"Número de segmentos (vasos): {len(segmentos)}")
    print(f"Raio mínimo: {raio_min:.7f} | Raio máximo: {raio_max:.7f}")
    print(f"Malha 3D: {len(malha['vertices'])} vértices e {len(malha['triangulos'])} triângulos "
          f"({N_LADOS} lados por cilindro)")

    estado = {
        "plotter": plotter, "caminho": caminho, "malha": malha,
        "poly": criar_polydata(malha),
        "cor": True, "arestas": False,
        "ganchos": [], "auto": True, "ocupado": False,
        "tamanho_janela": tamanho_janela,
    }

    desenhar_arvore(plotter, estado, primeira_vez=True)
    plotter.subplot(0, 0)
    plotter.add_text(f"{Path(caminho).name}\nvasos: {len(segmentos)} | triângulos: {len(malha['triangulos'])}\n"
                     f"raio: [{malha['rmin']:.4f}, {malha['rmax']:.4f}]",
                     position="upper_left", font_size=9, name="info_modulo1_2")
    plotter.add_axes()

    if np.ptp(pontos[:, 2]) < 1e-9 * max(malha["diagonal"], 1e-12):
        plotter.view_xy()
    else:
        plotter.camera_position = "yz"

    widgets_modulo1(plotter, estado, x0, y0)
    configurar_eventos_camera(plotter, estado)
    return estado


def add_luz(plotter):
    plotter.remove_all_lights()

    luz_camera = pv.Light(
        position=(0.25,0.25,1),
        focal_point=(0, 0, 0),
        color="white",
        light_type = "camera light",
    )
    luz_camera.intensity= 1.2


    pos = [5.0, 5.0, 5.0]
    focal = [0.0, 0.0, 0.0]

    luz_local = pv.Light(
        position=pos,
        focal_point=focal,
        color = "white",
        light_type= "scene light"
    )

    plotter.add_light(luz_camera)
    plotter.add_light(luz_local)
    luz_local.switch_off()

    def sombreamento(modo): 
        for ator in plotter.actors.values():
            if hasattr(ator, "prop") and hasattr(ator.prop, "interpolation"):
                ator.prop.interpolation = modo
                ator.prop.ambient = 0.1
                ator.prop.diffuse = 0.4
                ator.prop.specular = 1.0
                ator.prop.specular_power = 128

    def criar_callback(modo):
        def callback():
            sombreamento(modo)

        return callback

    sombreamento("flat")

    modos = ["flat", "gouraud", "phong"]

    for i, modo in enumerate(modos):
        plotter.add_radio_button_widget(
            callback=criar_callback(modo),
            radio_button_group = "sombreamento",
            value = (modo == "flat"),
            title=modo.capitalize(),
            position=(800.0, 200.0 + i * 35.0),
            size = 25,
            border_size = 4,
        )

    def switch_light(value):
        if value:
            luz_local.switch_off()
            luz_camera.switch_on()
        else:
            luz_camera.switch_off()
            luz_local.switch_on()
        return

    plotter.add_radio_button_widget(
        callback= lambda: switch_light(True),
        radio_button_group = "luzes",
        value = True,
        title = "Camera",
        position = (800, 700),
        size = 25,
        border_size = 4,
    )

    plotter.add_radio_button_widget(
        callback= lambda: switch_light(False),
        radio_button_group = "luzes",
        value = False,
        title = "Scene",
        position = (800, 700 - 35),
        size = 25,
        border_size = 4,
    )

    def atualiza_pos(eixo):
        def callback(valor):
            pos[eixo] = valor
            luz_local.position = tuple(pos)
        return callback

    def atualiza_focal(eixo):
        def callback(valor):
            focal[eixo] = valor
            luz_local.focal_point = tuple(focal)
        return callback

    eixos = ["X", "Y", "Z"]

    for i, eixo in enumerate(eixos):
        y_pos = 0.80 - (i * 0.08)
        plotter.add_slider_widget(
            callback=atualiza_pos(i),
            rng = [-10.0, 10.0],
            value = pos[i],
            title=f"Pos {eixo}",
            pointa=(0.02, y_pos),
            pointb=(0.25, y_pos),
            tube_width = 0.005,
            title_height= 0.02,
            slider_width= 0.02,
            style="modern",
        )

    for i, eixo in enumerate(eixos):
        y_pos = 0.45 - (i * 0.08)
        plotter.add_slider_widget(
            callback=atualiza_focal(i),
            rng = [-5.0, 5.0],
            value = focal[i],
            title=f"Focal {eixo}",
            pointa=(0.02, y_pos),
            pointb=(0.25, y_pos),
            tube_width = 0.005,
            title_height= 0.02,
            slider_width= 0.02,
            style="modern",
        )

def executar(caminho):
    plotter, tamanho = criar_plotter()
    carregar_cena(plotter, caminho, tamanho)
    add_luz(plotter)
    plotter.show()
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        caminho = sys.argv[1]
    else:
        caminho = PATH_FILE_MOD3_2
    executar(caminho)