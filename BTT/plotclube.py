#%%
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.image import imread
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
import re
from matplotlib.ticker import FuncFormatter

# ==================== CONFIGURAÇÃO ====================
NOME_ARQUIVO = "csv/bahia-stats-serie-a.csv"
CAMINHO_ESCUDO = "escudo_bahia.png"
NOME_TIME = "Bahia"
NOME_PNG_PLOT = "xGxPosse.png"
ANOS = ["2026", "2025", "2024", "2023"]
ZOOM_ESCUDO = 0.15   # aumente ou diminua o tamanho do escudo

def configurar_nome_png(eixo_x, eixo_y, time=NOME_TIME):
    """Monta o nome do PNG: eixo Y + eixo X + time."""
    nome = f"{eixo_y}_{eixo_x}_{time}"
    nome = re.sub(r"[^\w\s-]", "", nome)   # remove %, /, :, parênteses etc.
    nome = re.sub(r"\s+", "_", nome.strip())
    return f"{nome}.png"
# =======================================================

df = pd.read_csv(NOME_ARQUIVO, dtype=str, encoding="utf-8-sig")
escudo = imread(CAMINHO_ESCUDO)


def converter(texto):
    """Converte '59,0%' -> 59.0, '1,4' -> 1.4, '1.000' -> 1000."""
    if texto is None:
        return None
    t = str(texto).replace("%", "").replace("\xa0", "").strip()
    if t in ("", "-", "nan", "None"):
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif t.count(".") == 1 and len(t.split(".")[1]) == 3:
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None
    
def eh_percentual(estatistica):
    valores = df[df["estatistica"] == estatistica]["valor"].dropna()
    return any("%" in v for v in valores)

def valor(estatistica, ano):
    linha = df[(df["estatistica"] == estatistica) & (df["ano"] == ano)]
    if linha.empty:
        return None
    return converter(linha.iloc[0]["valor"])


def escolher_estatistica(titulo):
    stats = sorted(df["estatistica"].dropna().unique())
    print(f"\n{titulo}")
    for i, nome in enumerate(stats, 1):
        print(f"{i:3}. {nome}")
    escolha = int(input("Digite o número: "))
    return stats[escolha - 1]


def escolher_eixo_x():
    return escolher_estatistica("Escolha a estatística do EIXO X:")


def escolher_eixo_y():
    return escolher_estatistica("Escolha a estatística do EIXO Y:")

def valor_bruto(estatistica, ano):
    """Retorna o valor exatamente como está no CSV (ex.: '59,0%')."""
    linha = df[(df["estatistica"] == estatistica) & (df["ano"] == ano)]
    if linha.empty:
        return None
    return linha.iloc[0]["valor"]

DIRECOES = [(70, 35), (-70, -35), (70, -35), (-70, 35)]  # deslocamentos em pontos

def calcular_deslocamentos(pontos, limiar=0.08):
    """Retorna um deslocamento (dx, dy) para cada ponto que cai perto de outro."""
    xs = [p[1] for p in pontos]
    ys = [p[2] for p in pontos]
    rx = (max(xs) - min(xs)) or 1
    ry = (max(ys) - min(ys)) or 1

    deslocs = []
    for i, p in enumerate(pontos):
        proximos = sum(
            1 for q in pontos[:i]
            if abs(p[1] - q[1]) / rx < limiar and abs(p[2] - q[2]) / ry < limiar
        )
        deslocs.append(DIRECOES[proximos % len(DIRECOES)] if proximos else (0, 0))
    return deslocs

def plotar_dispersao(eixo_x, eixo_y):
    pontos = []
    for ano in ANOS:
        x = valor(eixo_x, ano)
        y = valor(eixo_y, ano)
        if x is not None and y is not None:
            pontos.append((ano, x, y, valor_bruto(eixo_x, ano), valor_bruto(eixo_y, ano)))
        else:
            print(f"{ano}: sem dado para uma das estatísticas, ignorado.")

    if not pontos:
        raise RuntimeError("Nenhum ano tem dados para as duas estatísticas.")

    xs = [p[1] for p in pontos]
    ys = [p[2] for p in pontos]
    media_x = sum(xs) / len(xs)
    media_y = sum(ys) / len(ys)

    fig, ax = plt.subplots(figsize=(10, 7))

    # Linhas das médias: mesmo estilo, linewidth 0.8
    ax.axvline(media_x, color="#333333", linestyle="--", linewidth=1)
    ax.axhline(media_y, color="#333333", linestyle="--", linewidth=1)

    deslocs = calcular_deslocamentos(pontos)
    for (ano, x, y, x_txt, y_txt), (dx, dy) in zip(pontos, deslocs):
        # Marca o ponto real dos dados
        ax.plot(x, y, "o", color="#333333", markersize=3, zorder=3)

        # Escudo, deslocado quando houver sobreposição
        ax.add_artist(AnnotationBbox(
            OffsetImage(escudo, zoom=ZOOM_ESCUDO),
            (x, y), xybox=(dx, dy), xycoords="data", boxcoords="offset points",
            frameon=False,
            arrowprops=dict(arrowstyle="-", color="#999999", lw=0.8) if (dx or dy) else None,
        ))

        # Ano (fonte 10, negrito)
        ax.annotate(ano, (x, y), xytext=(dx, dy - 30), textcoords="offset points",
                    ha="center", va="top", fontsize=10, fontweight="bold")
        # Valores (fonte 9, negrito)
        ax.annotate(f"({x_txt} ; {y_txt})", (x, y), xytext=(dx, dy - 43),
                    textcoords="offset points", ha="center", va="top",
                    fontsize=9, fontweight="bold")

    pad_x = max((max(xs) - min(xs)) * 0.25, 1)
    pad_y = max((max(ys) - min(ys)) * 0.25, 1)
    ax.set_xlim(min(xs) - pad_x, max(xs) + pad_x)
    ax.set_ylim(min(ys) - pad_y, max(ys) + pad_y)

    if eh_percentual(eixo_y):
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}%"))
    if eh_percentual(eixo_x):
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}%"))

    # Grades discretas
    ax.grid(True, color="#e0e0e0", linewidth=0.7, alpha=0.6)
    ax.set_axisbelow(True)

    # Bordas finas e claras
    for borda in ax.spines.values():
        borda.set_linewidth(0.6)
        borda.set_color("#b0b0b0")

    # Números dos eixos mais claros
    ax.tick_params(axis="both", labelcolor="#555555")

    ax.set_xlabel(eixo_x)
    ax.set_ylabel(eixo_y)
    ax.set_title(f"{eixo_x} x {eixo_y} - {NOME_TIME}")

    fig.tight_layout()

    fig.text(0.99, 0.01, "Dados: FotMob | Gráfico: @FalandodeBahia",
         ha="right", va="bottom", fontsize=8, color="#888888")

    nome_png = configurar_nome_png(eixo_x, eixo_y)
    fig.savefig(nome_png, dpi=200, bbox_inches="tight")
    print(f"Plot salvo como: {nome_png}")

    plt.show()

eixo_x = escolher_eixo_x()
eixo_y = escolher_eixo_y()
plotar_dispersao(eixo_x, eixo_y)
# %%
