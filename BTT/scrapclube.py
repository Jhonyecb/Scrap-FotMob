#%%
import csv
import os
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# ==================== CONFIGURAÇÃO ====================
ID_TIME = 7877
NOME_TIME = "Bahia"
SLUG_TIME = "bahia"
COMPETICAO = "Série A"
ANOS = ["2026", "2025", "2024", "2023"]
NOME_ARQUIVO = "csv/bahia-stats-serie-a.csv"

URL = f"https://www.fotmob.com/pt-BR/teams/{ID_TIME}/stats/{SLUG_TIME}/teams"
CARD = "[class*='TLStatsTopThreeCSS']"                 # cada bloco de estatística
SELECT_TEMPORADA = "select[aria-label^='Selecionado']"  # <select> nativo de temporada
# =======================================================


def criar_driver():
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--lang=pt-BR")
    return webdriver.Chrome(options=opts)


def selecionar_temporada(driver, ano):
    nome = f"{COMPETICAO} {ano}"
    seletor = WebDriverWait(driver, 20).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, SELECT_TEMPORADA))
    )

    valor = None
    for op in seletor.find_elements(By.TAG_NAME, "option"):
        if op.get_attribute("textContent").strip() == nome:
            valor = op.get_attribute("value")
            break
    if valor is None:
        raise RuntimeError(f"Temporada '{nome}' não encontrada no seletor.")

    # Altera o <select> e dispara o evento 'change' que o React escuta
    driver.execute_script("""
        const s = arguments[0];
        s.value = arguments[1];
        s.dispatchEvent(new Event('change', {bubbles: true}));
    """, seletor, valor)

    # Aguarda o rótulo do seletor refletir a temporada escolhida
    WebDriverWait(driver, 20).until(
        lambda d: nome in d.find_element(By.CSS_SELECTOR, SELECT_TEMPORADA).get_attribute("aria-label")
    )
    time.sleep(2)  # tempo para os cards re-renderizarem
    print(f"Temporada selecionada: {nome}")


def extrair_temporada(driver, ano):
    WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.CSS_SELECTOR, CARD)))
    registros = []

    for card in driver.find_elements(By.CSS_SELECTOR, CARD):
        # O h3 contém o título e o texto oculto "Ver tudo"
        estatistica = (
            card.find_element(By.TAG_NAME, "h3")
            .get_attribute("textContent")
            .replace("Ver tudo", "")
            .strip()
        )

        links = card.find_elements(By.XPATH, f".//a[contains(@href,'/teams/{ID_TIME}/')]")
        if not links:
            print(f"  [{ano}] Bahia não aparece em: {estatistica}")
            continue

        for link in links:
            # Linha = elemento pai do bloco LeftContent (posição + nome)
            linha = link.find_element(
                By.XPATH, "./ancestor::div[contains(@class,'LeftContent')][1]/.."
            )
            posicao = linha.find_element(By.CSS_SELECTOR, "[class*='Rank']") \
                           .get_attribute("textContent").strip()
            valor = linha.find_element(By.CSS_SELECTOR, "[class*='PlayersStatCSS']") \
                         .get_attribute("textContent").strip()

            registros.append({
                "time": NOME_TIME,
                "ano": ano,
                "estatistica": estatistica,
                "valor": valor,
                "posicao": posicao,
            })
            print(f"  {ano} | {estatistica:40} | {valor:>8} | posição {posicao}")

    return registros


def main():
    driver = criar_driver()
    linhas = []
    try:
        driver.get(URL)
        WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.CSS_SELECTOR, CARD)))

        for ano in ANOS:
            selecionar_temporada(driver, ano)
            linhas.extend(extrair_temporada(driver, ano))
    finally:
        driver.quit()

    os.makedirs(os.path.dirname(NOME_ARQUIVO) or ".", exist_ok=True)
    with open(NOME_ARQUIVO, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["time", "ano", "estatistica", "valor", "posicao"])
        w.writeheader()
        w.writerows(linhas)

    print(f"{len(linhas)} linhas salvas em {NOME_ARQUIVO}")


if __name__ == "__main__":
    main()
#%%