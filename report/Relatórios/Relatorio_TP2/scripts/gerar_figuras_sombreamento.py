import sys
sys.path.insert(0, '.')
import numpy as np
import pyvista as pv
from modulos.modulo3_2 import ler_modelo, construir_cilindros, criar_polydata, mapa_rgb
OUT = "/home/claude/relatorio_tp2/figures/"
pontos, segs, raios = ler_modelo("../data/dados_modelos3D/tree3D_Nterm016.vtk")
malha = construir_cilindros(pontos, segs, raios)
poly = criar_polydata(malha)

def render(modo, nome, zoom=1.0, foco=None, mostrar_arestas=False, spec=1.0):
    p = pv.Plotter(off_screen=True, window_size=[700,700], lighting="none")
    p.remove_all_lights()
    luz = pv.Light(position=(0.25,0.25,1), focal_point=(0,0,0), color="white", light_type="camera light")
    luz.intensity = 1.2
    p.add_light(luz)
    a = p.add_mesh(poly, scalars="raio", cmap=mapa_rgb(), clim=(malha["rmin"], malha["rmax"]),
                   smooth_shading=True, show_edges=mostrar_arestas, show_scalar_bar=False)
    a.prop.interpolation = modo
    a.prop.ambient = 0.1; a.prop.diffuse = 0.4; a.prop.specular = spec; a.prop.specular_power = 128
    p.set_background("white")
    p.camera_position = "yz"
    if foco is not None:
        p.camera.focal_point = foco
    if zoom != 1.0:
        p.camera.zoom(zoom)
    p.screenshot(OUT + nome)
    p.close()

# foco na raiz (segmento 0)
foco = (pontos[segs[0][0]] + pontos[segs[0][1]]) / 2
for modo in ["flat", "gouraud", "phong"]:
    render(modo, f"shade_{modo}_zoom.png", zoom=5.0, foco=foco)
    render(modo, f"shade_{modo}_full.png")
print("ok", foco)
