from fpdf import FPDF
from datetime import datetime
import random

def gerar_comprovante_pdf(dados_aposta):
    # Suporta tanto um dicionário com lista 'itens' (múltiplas apostas) quanto aposta única legada
    itens = dados_aposta.get("itens")
    if not itens:
        itens = [{
            "modalidade": dados_aposta["modalidade"],
            "colocacao": dados_aposta["colocacao"],
            "palpites": dados_aposta["palpites"],
            "valor": float(dados_aposta["valor"]),
            "cotacao": float(dados_aposta["cotacao"]),
            "retorno": float(dados_aposta["retorno"]),
        }]

    altura_dinamica = max(165, 115 + len(itens) * 24)
    pdf = FPDF(orientation="P", unit="mm", format=(80, altura_dinamica))
    pdf.add_page()
    pdf.set_margins(4, 4, 4)
    pdf.set_auto_page_break(auto=True, margin=4)

    pdf.set_font("Courier", "B", 11)
    pdf.cell(0, 5, "BANCA ABAESE DIGITAL - SE", ln=True, align="C")
    pdf.set_font("Courier", "", 8)
    pdf.cell(0, 4, "TERMINAL POS: #SE-0791", ln=True, align="C")
    pdf.cell(0, 4, "CUPOM NAO FISCAL - SIMULADOR", ln=True, align="C")
    pdf.cell(0, 4, "-" * 38, ln=True, align="C")

    codigo_pule = dados_aposta.get("pule", f"{random.randint(100000, 999999)}-{random.randint(10, 99)}")
    agora = dados_aposta.get("emissao", datetime.now().strftime("%d/%m/%Y %H:%M:%S"))

    pdf.set_font("Courier", "B", 8)
    pdf.cell(0, 4, f"PULE / DOC: {codigo_pule}", ln=True)
    pdf.set_font("Courier", "", 8)
    pdf.cell(0, 4, f"EMISSAO   : {agora}", ln=True)
    pdf.cell(0, 4, f"DATA JOGO : {dados_aposta['data_jogo']}", ln=True)
    pdf.cell(0, 4, f"EXTRACAO  : {dados_aposta['horario']}", ln=True)
    if dados_aposta.get("whatsapp"):
        pdf.cell(0, 4, f"WHATSAPP  : {dados_aposta['whatsapp']}", ln=True)
    pdf.cell(0, 4, "-" * 38, ln=True, align="C")

    pdf.set_font("Courier", "B", 9)
    pdf.cell(0, 5, f"JOGOS DO BILHETE ({len(itens)}):", ln=True)
    pdf.ln(1)

    total_valor = 0.0
    total_retorno = 0.0

    for idx, it in enumerate(itens, start=1):
        v = float(it["valor"])
        r = float(it["retorno"])
        c = float(it["cotacao"])
        total_valor += v
        total_retorno += r

        pdf.set_font("Courier", "B", 8)
        pdf.cell(0, 4, f"#{idx:02d} {it['modalidade'].upper()} ({it['colocacao']})", ln=True)
        pdf.set_font("Courier", "B", 10)
        pdf.multi_cell(0, 5, f"   PALPITE: {it['palpites']}", align="L")
        pdf.set_font("Courier", "", 8)
        pdf.cell(0, 4, f"   VALOR: R$ {v:.2f} | COT: {c:.1f}x | PREV: R$ {r:.2f}", ln=True)
        pdf.ln(1)

    pdf.set_font("Courier", "", 8)
    pdf.cell(0, 4, "-" * 38, ln=True, align="C")

    pdf.set_font("Courier", "B", 9)
    pdf.cell(0, 5, f"TOTAL APOSTADO : R$ {total_valor:.2f}", ln=True)
    pdf.set_font("Courier", "B", 10)
    pdf.cell(0, 6, f"PREMIO MAX PREV: R$ {total_retorno:.2f}", ln=True)

    pdf.set_font("Courier", "", 8)
    pdf.cell(0, 4, "-" * 38, ln=True, align="C")
    pdf.cell(0, 4, "CONFERIR RESULTADO OFICIAL ABAESE", ln=True, align="C")
    pdf.cell(0, 4, "VALIDO POR 90 DIAS - BOA SORTE!", ln=True, align="C")

    return bytes(pdf.output())
