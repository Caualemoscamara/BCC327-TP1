import sys
sys.path.insert(0, '.')
import numpy as np
import pyvista as pv
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from modulos.modulo1_2 import ler_modelo, construir_cilindros, criar_polydata, mapa_rgb
from modulos.modulo2_2 import montar_camera, renderizar
OUT = "/home/claude/apresentacao_tp2/figures/"

# ---------- malha: árvore colorida + zoom com arestas ----------
pontos, segs, raios = ler_modelo("../data/dados_modelos3D/tree3D_Nterm016.vtk")
malha = construir_cilindros(pontos, segs, raios)
poly = criar_polydata(malha)

def shot(nome, arestas, zoom=1.0, foco=None, size=(800, 800)):
    p = pv.Plotter(off_screen=True, window_size=list(size))
    p.add_mesh(poly, scalars="raio", cmap=mapa_rgb(), clim=(malha["rmin"], malha["rmax"]),
               smooth_shading=True, show_edges=arestas, show_scalar_bar=False, edge_color="black", line_width=1)
    p.set_background("white")
    p.camera_position = "yz"
    if foco is not None: p.camera.focal_point = foco
    if zoom != 1.0: p.camera.zoom(zoom)
    p.screenshot(OUT + nome); p.close()

shot("arvore_cor.png", False)
foco = (pontos[segs[0][0]] + pontos[segs[0][1]]) / 2
shot("malha_arestas.png", True, zoom=5.0, foco=foco)

# ---------- visibilidade: recorte (zoom) no tronco, n064 ----------
p64, s64, r64 = ler_modelo("../data/dados_modelos3D/tree3D_Nterm064.vtk")
m64 = construir_cilindros(p64, s64, r64)
c = m64["centro"]; dg = m64["diagonal"]
d = np.array((1, 0.8, 0.6)); d /= np.linalg.norm(d)
cam = montar_camera(c + d*dg*1.6, c, (0, 0, 1), 30.0, False, dg*0.65)
N = 800
cfgs = [("Sem culling, sem Z, sem Pintor", dict(culling=False, zbuffer=False, pintor=False)),
        ("Culling + Z-Buffer",             dict(culling=True,  zbuffer=True,  pintor=False)),
        ("Culling + Pintor (sem Z)",       dict(culling=True,  zbuffer=False, pintor=True))]
imgs = [renderizar(m64, cam, op, N)[0] for _, op in cfgs]
dif = (np.any(imgs[0] != imgs[1], axis=2) | np.any(imgs[2] != imgs[1], axis=2)).astype(float)
H, W = 220, 300
ii = dif.cumsum(0).cumsum(1)
best = (-1, 0, 0)
for yy in range(0, N-H, 5):
    for xx in range(0, N-W, 5):
        v = ii[yy+H-1, xx+W-1] - (ii[yy-1, xx+W-1] if yy else 0) - (ii[yy+H-1, xx-1] if xx else 0) + (ii[yy-1, xx-1] if yy and xx else 0)
        if v > best[0]: best = (v, yy, xx)
print("janela", best)
_, y0, x0 = best; y1, x1 = y0+H, x0+W
fig, axs = plt.subplots(1, 3, figsize=(12, 3.6))
for ax, (t, _), im in zip(axs, cfgs, imgs):
    ax.imshow(im[y0:y1, x0:x1], origin="lower", interpolation="nearest"); ax.set_title(t, fontsize=11); ax.axis("off")
plt.tight_layout(); plt.savefig(OUT + "visib_zoom.png", dpi=150); plt.close()
