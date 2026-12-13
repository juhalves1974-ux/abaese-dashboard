import sqlite3
import pandas as pd

DB_NAME = "abaese_resultados.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sorteios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            dia_semana TEXT NOT NULL,
            horario TEXT NOT NULL,
            premio INTEGER NOT NULL,
            milhar TEXT NOT NULL,
            centena TEXT NOT NULL,
            dezena TEXT NOT NULL,
            grupo INTEGER NOT NULL,
            bicho TEXT NOT NULL,
            UNIQUE(data, horario, premio)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS apostas_pdv (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pule TEXT UNIQUE NOT NULL,
            emissao TEXT NOT NULL,
            data_jogo TEXT NOT NULL,
            data_jogo_iso TEXT NOT NULL,
            horario TEXT NOT NULL,
            modalidade TEXT NOT NULL,
            colocacao TEXT NOT NULL,
            palpites TEXT NOT NULL,
            valor REAL NOT NULL,
            cotacao REAL NOT NULL,
            retorno REAL NOT NULL,
            whatsapp TEXT,
            avisar_whatsapp INTEGER DEFAULT 1,
            status TEXT DEFAULT 'Aguardando Sorteio',
            detalhe_acerto TEXT DEFAULT '',
            notificado INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def get_ultima_data():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT MAX(data) FROM sorteios")
    res = cursor.fetchone()[0]
    conn.close()
    return res

def salvar_resultados(registros):
    if not registros:
        return
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.executemany('''
        INSERT OR IGNORE INTO sorteios 
        (data, dia_semana, horario, premio, milhar, centena, dezena, grupo, bicho)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', registros)
    conn.commit()
    conn.close()

def carregar_dados(data_inicio, data_fim):
    conn = sqlite3.connect(DB_NAME)
    query = '''
        SELECT * FROM sorteios 
        WHERE data BETWEEN ? AND ?
        ORDER BY data DESC, horario ASC, premio ASC
    '''
    df = pd.read_sql_query(query, conn, params=(data_inicio, data_fim))
    conn.close()
    return df

def salvar_aposta_pdv(b):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO apostas_pdv
        (pule, emissao, data_jogo, data_jogo_iso, horario, modalidade, colocacao, palpites, valor, cotacao, retorno, whatsapp, avisar_whatsapp, status, detalhe_acerto, notificado)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        b["pule"],
        b["emissao"],
        b["data_jogo"],
        b["data_jogo_iso"],
        b["horario"],
        b["modalidade"],
        b["colocacao"],
        b["palpites"],
        b["valor"],
        b["cotacao"],
        b["retorno"],
        b.get("whatsapp", ""),
        1 if b.get("avisar_whatsapp", True) else 0,
        b.get("status", "Aguardando Sorteio"),
        b.get("detalhe_acerto", ""),
        1 if b.get("notificado", False) else 0
    ))
    conn.commit()
    conn.close()

def carregar_apostas_pdv():
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query("SELECT * FROM apostas_pdv ORDER BY id DESC", conn)
    conn.close()
    return df

def atualizar_status_aposta(pule, status, detalhe_acerto, notificado=None):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    if notificado is None:
        cursor.execute(
            "UPDATE apostas_pdv SET status = ?, detalhe_acerto = ? WHERE pule = ?",
            (status, detalhe_acerto, pule)
        )
    else:
        cursor.execute(
            "UPDATE apostas_pdv SET status = ?, detalhe_acerto = ?, notificado = ? WHERE pule = ?",
            (status, detalhe_acerto, 1 if notificado else 0, pule)
        )
    conn.commit()
    conn.close()
