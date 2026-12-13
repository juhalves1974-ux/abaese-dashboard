import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import re
from database import get_ultima_data, salvar_resultados

BICHOS = {
    1: "Avestruz", 2: "Águia", 3: "Burro", 4: "Borboleta", 5: "Cachorro",
    6: "Cabra", 7: "Carneiro", 8: "Camelo", 9: "Cobra", 10: "Coelho",
    11: "Cavalo", 12: "Elefante", 13: "Galo", 14: "Gato", 15: "Jacaré",
    16: "Leão", 17: "Macaco", 18: "Porco", 19: "Pavão", 20: "Peru",
    21: "Touro", 22: "Tigre", 23: "Urso", 24: "Veado", 25: "Vaca"
}

DIAS_SEMANA = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]

HORARIOS_ABAESE_PADRAO = ["10:00", "13:00", "16:00", "19:00"]

def horarios_por_dia_semana(weekday_idx):
    """
    Retorna os horários/extrações válidas para o dia da semana:
    - Quarta (weekday == 2): 10:00, 13:00, 16:00 e 19:00 (FEDERAL)
    - Domingo (weekday == 6): 14:00 e 19:00 (FEDERAL)
    - Demais dias: 10:00, 13:00, 16:00 e 19:00
    """
    if weekday_idx == 2:
        return ["10:00", "13:00", "16:00", "19:00 (FEDERAL)"]
    elif weekday_idx == 6:
        return ["14:00", "19:00 (FEDERAL)"]
    else:
        return ["10:00", "13:00", "16:00", "19:00"]

def opcoes_horario_pdv_por_data(data_obj):
    """Retorna rótulos formatados para o seletor de horário da maquininha PDV conforme o dia."""
    return horarios_por_dia_semana(data_obj.weekday())

def _normalizar_horario_abaese(texto_titulo, weekday_idx):
    """
    Mapeia o horário extraído para o padrão ABAESE do dia:
    - Domingo: '14:00' e '19:00 (FEDERAL)'
    - Quarta às 19h: '19:00 (FEDERAL)'
    - Demais dias: '10:00', '13:00', '16:00', '19:00'
    """
    match_hora = re.search(r"(\d{1,2})[:hH](\d{2})?", texto_titulo)
    if not match_hora:
        return None
    hora = int(match_hora.group(1))

    if weekday_idx == 6:  # Domingo: apenas 14:00 e 19:00 (FEDERAL)
        if hora >= 17 or "FEDERAL" in texto_titulo.upper():
            return "19:00 (FEDERAL)"
        return "14:00"

    if weekday_idx == 2 and hora in (18, 19) and ("FEDERAL" in texto_titulo.upper() or hora == 19):
        return "19:00 (FEDERAL)"

    if hora <= 11:
        base_hora = "10:00"
    elif hora <= 14:
        base_hora = "13:00"
    elif hora <= 17:
        base_hora = "16:00"
    else:
        base_hora = "19:00"

    if weekday_idx == 2 and base_hora == "19:00":
        return "19:00 (FEDERAL)"
    return base_hora

def calcular_grupo_bicho(milhar_str):
    dezena = int(milhar_str[-2:])
    grupo = 25 if dezena == 0 else ((dezena - 1) // 4) + 1
    return dezena, grupo, BICHOS[grupo]

def _extrair_tabelas_html(soup, data_str, dia_sem, weekday_idx, filtrar_abaese=True):
    registros = []
    horarios_validos = set(horarios_por_dia_semana(weekday_idx))
    horarios_vistos = set()
    tabelas = soup.find_all("table")
    
    for tab in tabelas:
        titulo_anterior = tab.find_previous(["h2", "h3", "h4", "strong", "caption"])
        texto_titulo = titulo_anterior.get_text(" ", strip=True).upper() if titulo_anterior else ""
        
        if filtrar_abaese and "ABAESE" not in texto_titulo and "SERGIPE" not in texto_titulo and "PARATODOS" not in texto_titulo:
            parent_txt = tab.parent.get_text(" ", strip=True).upper() if tab.parent else ""
            if "ABAESE" not in parent_txt and "SERGIPE" not in parent_txt:
                continue

        contexto_hora = texto_titulo
        if not re.search(r"\d{1,2}[:hH]\d{0,2}", contexto_hora) and tab.parent:
            contexto_hora = tab.parent.get_text(" ", strip=True).upper()[:140]
            
        horario = _normalizar_horario_abaese(contexto_hora, weekday_idx)
        if not horario or horario not in horarios_validos:
            continue
        if horario in horarios_vistos:
            continue

        linhas = tab.find_all("tr")
        premio_idx = 1
        regs_tabela = []
        for tr in linhas:
            cols = [td.get_text(strip=True) for td in tr.find_all("td")]
            milhar_match = next((c for c in cols if re.fullmatch(r"\d{4}", c)), None)
            if milhar_match and premio_idx <= 7:
                dezena_num, grupo, bicho = calcular_grupo_bicho(milhar_match)
                regs_tabela.append((
                    data_str,
                    dia_sem,
                    horario,
                    premio_idx,
                    milhar_match,
                    milhar_match[-3:],
                    f"{dezena_num:02d}",
                    grupo,
                    bicho
                ))
                premio_idx += 1

        if regs_tabela:
            horarios_vistos.add(horario)
            registros.extend(regs_tabela)

    return registros

def buscar_dia_web(data_obj):
    data_str = data_obj.strftime("%Y-%m-%d")
    dia_sem = DIAS_SEMANA[data_obj.weekday()]
    weekday_idx = data_obj.weekday()
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    
    urls_candidatas = [
        (f"https://www.resultadofacil.com.br/resultado-do-jogo-do-bicho/SE/do-dia/{data_str}", True),
        (f"https://www.resultadofacil.com.br/resultados-abaese-do-dia-{data_str}", False),
    ]
    
    for url, filtrar in urls_candidatas:
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                regs = _extrair_tabelas_html(soup, data_str, dia_sem, weekday_idx, filtrar_abaese=filtrar)
                if not regs and filtrar:
                    regs = _extrair_tabelas_html(soup, data_str, dia_sem, weekday_idx, filtrar_abaese=False)
                if regs:
                    return regs
        except Exception:
            continue
            
    return []

def sincronizar_base(callback_progresso=None):
    data_inicio = datetime(2026, 8, 1)
    hoje = datetime.now()
    
    ultima_salva = get_ultima_data()
    if ultima_salva:
        dt_banco = datetime.strptime(ultima_salva, "%Y-%m-%d") - timedelta(days=1)
        if dt_banco > data_inicio:
            data_inicio = dt_banco

    total_dias = (hoje - data_inicio).days + 1
    if total_dias <= 0:
        return 0

    novos = 0
    for i in range(total_dias):
        dia_atual = data_inicio + timedelta(days=i)
        regs = buscar_dia_web(dia_atual)
        if regs:
            salvar_resultados(regs)
            novos += len(regs)
        if callback_progresso:
            callback_progresso((i + 1) / total_dias, dia_atual.strftime("%d/%m/%Y"))
            
    return novos
