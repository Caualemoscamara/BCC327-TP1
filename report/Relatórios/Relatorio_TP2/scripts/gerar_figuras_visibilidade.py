import sys
sys.path.insert(0, '.')
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from modulos.modulo1_2 import ler_modelo, construir_cilindros
from modulos.modulo2_2 import montar_camera, renderizar

OUT = "/home/claude/relatorio_tp2/figures/"
caminho = "../data/dados_modelos3D/tree3D_Nterm064.vtk"
pontos, segs, raios = ler_modelo(caminho)
malha = construir_cilindros(pontos, segs, raios)
print("pontos", len(pontos), "vasos", len(segs), "verts", len(malha["vertices"]), "tris", len(malha["triangulos"]), "rmin", raios.min(), "rmax", raios.max())

c = malha["centro"]; dg = malha["diagonal"]
d = np.array((1,0.8,0.6)); d/=np.linalg.norm(d)
cam = montar_camera(c + d*dg*1.6, c, (0,0,1), 30.0, False, dg*0.65)

cfg = {
 "A": dict(culling=False, zbuffer=False, pintor=False),
 "B": dict(culling=False, zbuffer=True,  pintor=False),
 "C": dict(culling=True,  zbuffer=True,  pintor=False),
 "D": dict(culling=True,  zbuffer=False, pintor=True),
 "E": dict(culling=True,  zbuffer=False, pintor=False),
}
imgs = {}; sts = {}
for k,op in cfg.items():
    imgs[k], sts[k] = renderizar(malha, cam, op, 400)
    print(k, op, {a:(round(b,3) if isinstance(b,float) else b) for a,b in sts[k].items()})

# diferença D (pintor) vs C (z-buffer) em pixels
diff = np.any(imgs["D"] != imgs["C"], axis=2)
print("pixels diferentes pintor vs zbuffer:", int(diff.sum()), "de", int((np.any(imgs['C']!=255,axis=2)).sum()), "pixels cobertos (zbuffer)")
diffAB = np.any(imgs["E"] != imgs["C"], axis=2)
print("pixels diferentes culling-only vs culling+z:", int(diffAB.sum()))

fig, axs = plt.subplots(2,2, figsize=(8,8))
titles = ["(a) Sem culling, sem Z, sem Pintor","(b) Sem culling, com Z-Buffer","(c) Culling + Z-Buffer","(d) Culling + Pintor (sem Z)"]
for ax,k,t in zip(axs.ravel(), ["A","B","C","D"], titles):
    ax.imshow(imgs[k], origin="lower"); ax.set_title(t, fontsize=9); ax.axis("off")
plt.tight_layout(); plt.savefig(OUT+"visib_n064.png", dpi=150); plt.close()

# mapa de diferença
fig, axs = plt.subplots(1,2, figsize=(9,4.2))
axs[0].imshow(diff, origin="lower", cmap="gray_r"); axs[0].set_title("Pintor vs Z-Buffer (pixels diferentes)", fontsize=9); axs[0].axis("off")
axs[1].imshow(diffAB, origin="lower", cmap="gray_r"); axs[1].set_title("Culling sem Z vs Culling com Z", fontsize=9); axs[1].axis("off")
plt.tight_layout(); plt.savefig(OUT+"diff_visib.png", dpi=150); plt.close()
