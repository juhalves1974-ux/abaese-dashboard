import pandas as pd
from itertools import combinations
from collections import Counter
from datetime import datetime
from scraper import DIAS_SEMANA, BICHOS, horarios_por_dia_semana

def _dezena_para_bicho(dez_str):
    dez = int(dez_str)
    grp = 25 if dez == 0 else ((dez - 1) // 4) + 1
    return grp, BICHOS[grp]

def gerar_matriz_dezenas(df):
    """Cria a matriz 10x10 (00 a 99) com contagem, dia da semana e horário de pico no hover."""
    contagem = df["dezena"].value_counts()
    matriz = []
    annot = []
    hover_info = []
    
    for linha in range(10):
        row_vals = []
        row_text = []
        row_hover = []
        for col in range(10):
            dez = f"{linha * 10 + col:02d}"
            qtd = int(contagem.get(dez, 0))
            row_vals.append(qtd)
            
            if qtd > 0:
                sub = df[df["dezena"] == dez]
                dia_top = sub["dia_semana"].mode()[0]
                qtd_dia = int((sub["dia_semana"] == dia_top).sum())
                hora_top = sub["horario"].mode()[0]
                qtd_hora = int((sub["horario"] == hora_top).sum())
                bicho = sub["bicho"].iloc[0]
                
                row_text.append(f"{dez}<br>({qtd}x)<br>{dia_top[:3]}")
                row_hover.append(
                    f"<b>Dezena {dez} ({bicho})</b><br>"
                    f"Total: {qtd}x<br>"
                    f"Dia mais quente: <b>{dia_top}</b> ({qtd_dia}x)<br>"
                    f"Horário mais quente: <b>{hora_top}</b> ({qtd_hora}x)"
                )
            else:
                row_text.append(f"{dez}<br>(0x)")
                row_hover.append(f"<b>Dezena {dez}</b><br>Nenhuma saída no filtro")
                
        matriz.append(row_vals)
        annot.append(row_text)
        hover_info.append(row_hover)
        
    return matriz, annot, hover_info

def top_dezenas_horario_dia(df, top_n=15):
    """Retorna as dezenas mais sorteadas com seu horário e dia de pico."""
    if df.empty:
        return pd.DataFrame()
        
    resumo = []
    top_dez = df["dezena"].value_counts().head(top_n)
    
    for dez, total in top_dez.items():
        sub = df[df["dezena"] == dez]
        hora_top = sub["horario"].mode()[0]
        qtd_hora = (sub["horario"] == hora_top).sum()
        dia_top = sub["dia_semana"].mode()[0]
        qtd_dia = (sub["dia_semana"] == dia_top).sum()
        bicho = sub["bicho"].iloc[0]
        
        resumo.append({
            "Dezena": dez,
            "Bicho": bicho,
            "Total Saídas": total,
            "Horário Mais Quente": f"{hora_top} ({qtd_hora}x)",
            "Dia Mais Quente": f"{dia_top} ({qtd_dia}x)"
        })
    return pd.DataFrame(resumo)

def calcular_duques_dezena(df, apenas_1_ao_5=True, top_n=20):
    """Calcula os pares (Duques) de dezenas que mais saíram juntos no mesmo sorteio."""
    if df.empty:
        return pd.DataFrame()
        
    base = df[df["premio"] <= 5] if apenas_1_ao_5 else df
    contador_pares = Counter()
    
    for _, grupo_sorteio in base.groupby(["data", "horario"]):
        dezenas_unicas = sorted(grupo_sorteio["dezena"].unique())
        if len(dezenas_unicas) >= 2:
            for par in combinations(dezenas_unicas, 2):
                contador_pares[par] += 1
                
    dados = [
        {"Duque": f"{p[0]} - {p[1]}", "Dezena 1": p[0], "Dezena 2": p[1], "Ocorrências": qtd}
        for p, qtd in contador_pares.most_common(top_n)
    ]
    return pd.DataFrame(dados)

def top5_bichos_por_dia_semana(df, apenas_1_ao_5=False):
    """Retorna os 5 bichos mais sorteados em cada dia da semana e a dezena mais forte de cada bicho."""
    if df.empty:
        return {}
        
    base = df[df["premio"] <= 5] if apenas_1_ao_5 else df
    resultado_dias = {}
    
    for dia in DIAS_SEMANA:
        sub_dia = base[base["dia_semana"] == dia]
        if sub_dia.empty:
            resultado_dias[dia] = pd.DataFrame()
            continue
            
        top_grupos = sub_dia["grupo"].value_counts().head(5)
        linhas = []
        for rank, (grp, total_bicho) in enumerate(top_grupos.items(), start=1):
            sub_bicho = sub_dia[sub_dia["grupo"] == grp]
            dez_top = sub_bicho["dezena"].mode()[0]
            qtd_dez = int((sub_bicho["dezena"] == dez_top).sum())
            hora_top = sub_bicho["horario"].mode()[0]
            
            linhas.append({
                "Posição": f"{rank}º",
                "Grupo": f"{int(grp):02d}",
                "Bicho": BICHOS[int(grp)],
                "Saídas Bicho": int(total_bicho),
                "Dezena Principal": f"{dez_top} ({qtd_dez}x)",
                "Horário Forte": hora_top
            })
        resultado_dias[dia] = pd.DataFrame(linhas)
        
    return resultado_dias

def gerar_palpites_do_dia(df, data_alvo=None):
    """
    Gera 5 palpites de bichos/grupos para o dia atual na ABAESE combinando:
    1. Frequência histórica no mesmo dia da semana (peso 45%)
    2. Frequência geral recente no período filtrado (peso 25%)
    3. Fator de atraso / ciclo de ausência (peso 30%)
    """
    if df.empty:
        return pd.DataFrame(), ""
        
    if data_alvo is None:
        data_alvo = datetime.now()
        
    dia_hoje = DIAS_SEMANA[data_alvo.weekday()]
    sub_dia = df[df["dia_semana"] == dia_hoje]
    
    datas_ordenadas = sorted(df["data"].unique())
    total_datas = len(datas_ordenadas)
    mapa_recencia = {dt: idx for idx, dt in enumerate(datas_ordenadas)}
    
    scores = []
    max_dia = max(sub_dia["grupo"].value_counts().max() if not sub_dia.empty else 1, 1)
    max_geral = max(df["grupo"].value_counts().max(), 1)
    
    horario_padrao_dia = "19:00 (FEDERAL)" if dia_hoje in ("Quarta", "Domingo") else "13:00"
    
    for grp in range(1, 26):
        bicho_nome = BICHOS[grp]
        
        qtd_dia = int((sub_dia["grupo"] == grp).sum()) if not sub_dia.empty else 0
        norm_dia = qtd_dia / max_dia
        
        sub_geral = df[df["grupo"] == grp]
        qtd_geral = len(sub_geral)
        norm_geral = qtd_geral / max_geral
        
        if not sub_geral.empty:
            ultima_aparicao = sub_geral["data"].max()
            dias_atraso = (total_datas - 1) - mapa_recencia[ultima_aparicao]
        else:
            dias_atraso = total_datas
        norm_atraso = min(dias_atraso / max(total_datas, 1), 1.0)
        
        indice = (norm_dia * 0.45) + (norm_geral * 0.25) + (norm_atraso * 0.30)
        
        fonte_dez = sub_dia[sub_dia["grupo"] == grp] if (not sub_dia.empty and qtd_dia > 0) else sub_geral
        if not fonte_dez.empty:
            dez_forte = fonte_dez["dezena"].mode()[0]
            cent_forte = fonte_dez["centena"].mode()[0]
            milhar_sug = fonte_dez["milhar"].mode()[0]
            hora_sug = fonte_dez["horario"].mode()[0]
        else:
            dez_forte = f"{(grp * 4) % 100:02d}"
            cent_forte = f"1{dez_forte}"
            milhar_sug = f"12{dez_forte}"
            hora_sug = horario_padrao_dia
            
        scores.append({
            "Grupo": f"{grp:02d}",
            "Bicho": bicho_nome,
            "Score": indice,
            "Dezena Forte": dez_forte,
            "Centena": cent_forte,
            "Milhar": milhar_sug,
            "Horário Alvo": hora_sug,
            "Saídas no Dia": f"{qtd_dia}x ({dia_hoje[:3]})",
            "Atraso (dias)": dias_atraso
        })
        
    df_scores = pd.DataFrame(scores).sort_values(by="Score", ascending=False).head(5).reset_index(drop=True)
    
    soma_top = df_scores["Score"].sum()
    if soma_top > 0:
        df_scores["Força Relativa (%)"] = (df_scores["Score"] / soma_top * 100).round(1)
    else:
        df_scores["Força Relativa (%)"] = 20.0
        
    df_scores["Rank"] = [f"{i+1}º Palpite" for i in range(len(df_scores))]
    colunas_finais = [
        "Rank", "Grupo", "Bicho", "Dezena Forte", "Centena", "Milhar",
        "Horário Alvo", "Saídas no Dia", "Atraso (dias)", "Força Relativa (%)"
    ]
    return df_scores[colunas_finais], dia_hoje

def gerar_palpites_4_dezenas_por_dia_semana(df, data_conferencia=None):
    """
    Gera um palpite de 4 dezenas para CADA dia da semana levando em conta toda a análise do período
    (1º ao 5º prêmio: frequência no dia da semana 45%, frequência geral no período 25% e atraso 30%).
    Também realiza a conferência automática em todas as extrações da data selecionada (1º ao 5º prêmio),
    identificando se alguma das 4 dezenas saiu, em qual horário/extração, e marcando cada linha sorteada.
    """
    if df.empty:
        return {}, pd.DataFrame(), pd.DataFrame()

    base_1a5 = df[df["premio"] <= 5].copy()
    if base_1a5.empty:
        base_1a5 = df.copy()

    datas_ordenadas = sorted(base_1a5["data"].unique())
    total_datas = len(datas_ordenadas)
    mapa_recencia = {dt: idx for idx, dt in enumerate(datas_ordenadas)}
    max_geral = max(base_1a5["dezena"].value_counts().max(), 1)

    palpites_semana = {}

    for dia in DIAS_SEMANA:
        sub_dia = base_1a5[base_1a5["dia_semana"] == dia]
        max_dia = max(sub_dia["dezena"].value_counts().max() if not sub_dia.empty else 1, 1)

        ranking_dez = []
        for d in range(100):
            dez_str = f"{d:02d}"
            qtd_dia = int((sub_dia["dezena"] == dez_str).sum()) if not sub_dia.empty else 0
            norm_dia = qtd_dia / max_dia

            sub_geral = base_1a5[base_1a5["dezena"] == dez_str]
            qtd_geral = len(sub_geral)
            norm_geral = qtd_geral / max_geral

            if not sub_geral.empty:
                ultima_dt = sub_geral["data"].max()
                atraso = (total_datas - 1) - mapa_recencia[ultima_dt]
            else:
                atraso = total_datas
            norm_atraso = min(atraso / max(total_datas, 1), 1.0)

            score = (norm_dia * 0.45) + (norm_geral * 0.25) + (norm_atraso * 0.30)
            grp, bicho = _dezena_para_bicho(dez_str)

            ranking_dez.append({
                "Dezena": dez_str,
                "Grupo": f"{grp:02d}",
                "Bicho": bicho,
                "Score": score,
                "Saídas no Dia (1º-5º)": qtd_dia,
                "Saídas Período (1º-5º)": qtd_geral,
                "Atraso (dias)": atraso
            })

        df_top4 = (
            pd.DataFrame(ranking_dez)
            .sort_values(by=["Score", "Saídas no Dia (1º-5º)", "Saídas Período (1º-5º)"], ascending=False)
            .head(4)
            .reset_index(drop=True)
        )
        df_top4["Score (%)"] = (df_top4["Score"] * 100).round(1)
        palpites_semana[dia] = df_top4

    # Conferência para a data selecionada
    if data_conferencia is None:
        data_conf_str = datas_ordenadas[-1]
    else:
        data_conf_str = data_conferencia.strftime("%Y-%m-%d")

    dt_obj = datetime.strptime(data_conf_str, "%Y-%m-%d")
    weekday_idx = dt_obj.weekday()
    dia_conf_nome = DIAS_SEMANA[weekday_idx]
    horarios_esperados = horarios_por_dia_semana(weekday_idx)

    df_palpite_dia = palpites_semana[dia_conf_nome].copy()
    dezenas_palpite = set(df_palpite_dia["Dezena"].tolist())

    df_extracao_data = df[(df["data"] == data_conf_str) & (df["premio"] <= 5)].copy()

    # Mapa de acertos por dezena
    acertos_por_dezena = {dez: [] for dez in df_palpite_dia["Dezena"]}
    if not df_extracao_data.empty:
        for _, r in df_extracao_data.iterrows():
            if r["dezena"] in dezenas_palpite:
                acertos_por_dezena[r["dezena"]].append(f"{r['horario']} ({r['premio']}º Prêmio)")

    resumo_conferencia = []
    for _, row in df_palpite_dia.iterrows():
        dez = row["Dezena"]
        hits = acertos_por_dezena.get(dez, [])
        resumo_conferencia.append({
            "Dezena Palpite": dez,
            "Grupo / Bicho": f"{row['Grupo']} - {row['Bicho']}",
            "Saídas Hist. Dia": f"{row['Saídas no Dia (1º-5º)']}x",
            "Saídas Período": f"{row['Saídas Período (1º-5º)']}x",
            "Atraso": f"{row['Atraso (dias)']}d",
            "Status na Data": f"✅ SORTEADA ({len(hits)}x)" if hits else "⏳ Não saiu (1º ao 5º)",
            "Horário & Prêmio Sorteado": " | ".join(hits) if hits else "—"
        })
    df_resumo_conf = pd.DataFrame(resumo_conferencia)

    # Tabela detalhada de todas as extrações do dia com marcação nas linhas sorteadas
    linhas_extracoes = []
    for hr in horarios_esperados:
        sub_hr = df_extracao_data[df_extracao_data["horario"] == hr].sort_values("premio")
        if sub_hr.empty:
            for p_idx in range(1, 6):
                linhas_extracoes.append({
                    "Extração / Horário": hr,
                    "Prêmio": f"{p_idx}º Prêmio",
                    "Milhar": "----",
                    "Dezena": "--",
                    "Grupo / Bicho": "Aguardando resultado",
                    "Conferência Palpite": "⚪ Sem extração"
                })
        else:
            for _, r in sub_hr.iterrows():
                acertou = r["dezena"] in dezenas_palpite
                linhas_extracoes.append({
                    "Extração / Horário": hr,
                    "Prêmio": f"{int(r['premio'])}º Prêmio",
                    "Milhar": r["milhar"],
                    "Dezena": r["dezena"],
                    "Grupo / Bicho": f"{int(r['grupo']):02d} - {r['bicho']}",
                    "Conferência Palpite": f"🎯 ACERTOU DEZENA {r['dezena']}!" if acertou else "—"
                })

    df_extracoes_marcadas = pd.DataFrame(linhas_extracoes)
    return palpites_semana, df_resumo_conf, df_extracoes_marcadas


def _verificar_acerto_aposta_unica(aposta_row, df_sorteios_extracao):
    """
    Confere uma aposta registrada no PDV contra os resultados da extração correspondente.
    Retorna (acertou: bool, detalhe: str).
    """
    if df_sorteios_extracao.empty:
        return False, "Aguardando resultado da extração"

    coloc = aposta_row["colocacao"]
    if coloc == "1º Prêmio (Cabeça)":
        sub = df_sorteios_extracao[df_sorteios_extracao["premio"] == 1]
    else:
        sub = df_sorteios_extracao[df_sorteios_extracao["premio"] <= 5]

    if sub.empty:
        return False, "Aguardando resultado da extração"

    mod = aposta_row["modalidade"]
    palp = str(aposta_row["palpites"]).strip()
    acertos = []

    if mod == "Grupo":
        grp_alvo = int(palp.split(" - ")[0])
        hits = sub[sub["grupo"] == grp_alvo]
        for _, r in hits.iterrows():
            acertos.append(f"{int(r['premio'])}º Prêmio (Milhar {r['milhar']} - {r['bicho']})")

    elif mod == "Dezena":
        hits = sub[sub["dezena"] == palp.zfill(2)]
        for _, r in hits.iterrows():
            acertos.append(f"{int(r['premio'])}º Prêmio (Milhar {r['milhar']})")

    elif mod == "Centena":
        hits = sub[sub["centena"] == palp.zfill(3)]
        for _, r in hits.iterrows():
            acertos.append(f"{int(r['premio'])}º Prêmio (Milhar {r['milhar']})")

    elif mod == "Milhar":
        hits = sub[sub["milhar"] == palp.zfill(4)]
        for _, r in hits.iterrows():
            acertos.append(f"{int(r['premio'])}º Prêmio (Milhar {r['milhar']})")

    elif mod == "Duque de Dezena":
        dezs = [d.strip().zfill(2) for d in palp.split("-")]
        sorteadas = set(sub["dezena"].tolist())
        if all(d in sorteadas for d in dezs):
            acertos.append(f"Duque {' - '.join(dezs)} sorteado no 1º ao 5º")

    elif mod == "Terno de Dezena":
        dezs = [d.strip().zfill(2) for d in palp.split("-")]
        sorteadas = set(sub["dezena"].tolist())
        if all(d in sorteadas for d in dezs):
            acertos.append(f"Terno {' - '.join(dezs)} sorteado no 1º ao 5º")

    if acertos:
        return True, " | ".join(acertos)
    return False, "Não premiado nesta extração"

def conferir_todas_apostas_pdv(df_apostas, df_sorteios):
    """
    Confere todas as apostas salvas no banco contra os sorteios disponíveis.
    Retorna lista de dicionários atualizados e lista de apostas recém-premiadas.
    """
    from database import atualizar_status_aposta
    premiadas = []
    if df_apostas.empty:
        return premiadas

    for _, ap in df_apostas.iterrows():
        sub_ext = df_sorteios[
            (df_sorteios["data"] == ap["data_jogo_iso"]) &
            (df_sorteios["horario"] == ap["horario"])
        ]
        if sub_ext.empty:
            continue

        acertou, detalhe = _verificar_acerto_aposta_unica(ap, sub_ext)
        novo_status = "🏆 PREMIADA!" if acertou else "Finalizada (Não premiada)"
        if ap["status"] != novo_status or ap["detalhe_acerto"] != detalhe:
            atualizar_status_aposta(ap["pule"], novo_status, detalhe)

        if acertou:
            ap_dict = ap.to_dict()
            ap_dict["status"] = novo_status
            ap_dict["detalhe_acerto"] = detalhe
            premiadas.append(ap_dict)

    return premiadas


def gerar_palpites_cruz_dia(data_alvo=None):
    """
    Calcula o palpite no método CRUZ a partir do dia do mês:
    1. Pega o dia (ex: 11) e soma +3 quatro vezes seguidas (14, 17, 20, 23).
    2. Extrai o último dígito de cada resultado (ex: 4, 7, 0, 3 -> '4703').
    3. Gera a combinação completa de valor (4 dígitos -> até 256 combinações de milhar)
       formando milhares únicas e eliminando dezenas repetidas (a dezena final
       de cada milhar só entra uma única vez no conjunto).
    4. Para cada milhar única, calcula Dezena, Grupo (01 a 25) e Bicho.
    """
    from itertools import product

    if data_alvo is None:
        data_alvo = datetime.now()

    dia_int = int(data_alvo.day)
    passos = []
    digitos_finais = []
    atual = dia_int

    for _ in range(4):
        atual += 3
        passos.append(atual)
        digitos_finais.append(str(atual)[-1])

    chave_cruz = "".join(digitos_finais)

    dezenas_vistas = set()
    linhas = []
    total_combinacoes_brutas = 0
    descartadas_dezena_repetida = 0

    for d1, d2, d3, d4 in product(chave_cruz, repeat=4):
        total_combinacoes_brutas += 1
        milhar = f"{d1}{d2}{d3}{d4}"
        dezena = f"{d3}{d4}"
        if dezena in dezenas_vistas:
            descartadas_dezena_repetida += 1
            continue
        dezenas_vistas.add(dezena)
        grupo_int, bicho = _dezena_para_bicho(dezena)
        linhas.append({
            "Ordem": len(linhas) + 1,
            "Milhar": milhar,
            "Dezena": dezena,
            "Grupo": f"{grupo_int:02d}",
            "Bicho": bicho
        })

    df_cruz = pd.DataFrame(linhas)
    meta = {
        "dia_ref": dia_int,
        "passos": passos,
        "digitos_finais": digitos_finais,
        "chave_cruz": chave_cruz,
        "total_brutas": total_combinacoes_brutas,
        "descartadas_repetidas": descartadas_dezena_repetida,
        "total_unicas": len(df_cruz)
    }
    return df_cruz, meta
