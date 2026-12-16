"""Banco de dados da loja de jogos (SQLite).

Este arquivo tem tudo que mexe no banco. A interface (app.py) só chama as
funções daqui. Quando algo está errado (campo vazio, estoque insuficiente...),
as funções levantam ValueError com uma mensagem pronta para mostrar na tela.

O arquivo tem 4 partes, de baixo nível para alto nível:
1. Conexão e funções auxiliares (conectar, executar, consultar)
2. Criação das tabelas
3. Jogos (cadastrar, listar, editar, excluir)
4. Vendas e indicadores do dashboard
"""
import sqlite3
from datetime import datetime
from pathlib import Path

# O banco fica na mesma pasta deste arquivo, não importa de onde o programa seja executado.
DB_PATH = Path(__file__).resolve().parent / "loja_jogos.db"

PLATAFORMAS = ["PC", "PlayStation", "Xbox", "Switch"]


# ------------------------------------------------------------ 1. Conexão
def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # permite ler a coluna pelo nome: linha["titulo"]
    conn.execute("PRAGMA foreign_keys = ON")  # sem isso o SQLite ignora a chave estrangeira
    return conn


def erro_de_banco(erro):
    """Transforma um erro do SQLite em ValueError, para a mensagem aparecer na janela."""
    return ValueError(
        f"Não foi possível usar o banco ({erro}). "
        "Feche outros programas que usem o arquivo e tente de novo."
    )


def executar(sql, parametros=()):
    """Roda um INSERT, UPDATE ou DELETE e salva a mudança no banco.

    Os ? do SQL são preenchidos pelos parametros. Nunca monte o SQL juntando
    texto do usuário: os ? evitam erros e o ataque chamado SQL injection.
    """
    conn = conectar()
    try:
        cursor = conn.execute(sql, parametros)
        conn.commit()  # commit = confirma a mudança no arquivo
        return cursor  # cursor.lastrowid = id criado; cursor.rowcount = linhas alteradas
    except sqlite3.OperationalError as erro:  # por exemplo: banco travado por outro programa
        raise erro_de_banco(erro)
    finally:
        conn.close()  # o finally roda sempre, mesmo se der erro


def consultar(sql, parametros=()):
    """Roda um SELECT e devolve a lista de linhas."""
    conn = conectar()
    try:
        return conn.execute(sql, parametros).fetchall()
    except sqlite3.OperationalError as erro:
        raise erro_de_banco(erro)
    finally:
        conn.close()


# ------------------------------------------------------------ 2. Tabelas
def criar_tabelas():
    conn = conectar()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS jogos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            plataforma TEXT NOT NULL,
            genero TEXT,
            preco REAL NOT NULL,
            quantidade INTEGER NOT NULL,
            estoque_minimo INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS vendas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            jogo_id INTEGER NOT NULL,
            quantidade INTEGER NOT NULL,
            preco_unitario REAL NOT NULL,
            data TEXT NOT NULL,
            FOREIGN KEY (jogo_id) REFERENCES jogos (id)
        );
        """
    )
    conn.close()


# ------------------------------------------------------------ 3. Jogos
def validar_jogo(titulo, plataforma, preco, quantidade, estoque_minimo):
    """Confere os campos. Devolve os valores já convertidos ou levanta ValueError."""
    titulo = titulo.strip()
    if titulo == "":
        raise ValueError("Informe o título do jogo.")
    if plataforma not in PLATAFORMAS:
        raise ValueError("Escolha uma plataforma da lista.")
    try:
        preco = float(str(preco).replace(",", "."))  # aceita 299,90 e 299.90
    except ValueError:
        raise ValueError("O preço deve ser um número.")
    if not (0 <= preco <= 100000):
        raise ValueError("O preço deve ficar entre 0 e 100000.")
    try:
        quantidade = int(quantidade)
        estoque_minimo = int(estoque_minimo)
    except ValueError:
        raise ValueError("Quantidade e estoque mínimo devem ser números inteiros.")
    if quantidade < 0 or estoque_minimo < 0:
        raise ValueError("Quantidade e estoque mínimo não podem ser negativos.")
    if quantidade > 1000000 or estoque_minimo > 1000000:
        raise ValueError("Quantidade e estoque mínimo devem ser no máximo 1000000.")
    return titulo, preco, quantidade, estoque_minimo


def inserir_jogo(titulo, plataforma, genero, preco, quantidade, estoque_minimo=0):
    titulo, preco, quantidade, estoque_minimo = validar_jogo(
        titulo, plataforma, preco, quantidade, estoque_minimo
    )
    cursor = executar(
        "INSERT INTO jogos (titulo, plataforma, genero, preco, quantidade, estoque_minimo) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (titulo, plataforma, genero.strip(), preco, quantidade, estoque_minimo),
    )
    return cursor.lastrowid


def listar_jogos(busca="", plataforma="Todas"):
    """Lista os jogos. Cada linha tem estoque_baixo = 1 se quantidade <= estoque_minimo."""
    sql = (
        "SELECT *, (quantidade <= estoque_minimo) AS estoque_baixo "
        "FROM jogos WHERE titulo LIKE ?"
    )
    parametros = ["%" + busca.strip() + "%"]  # % = qualquer texto antes ou depois
    if plataforma != "Todas":
        sql += " AND plataforma = ?"
        parametros.append(plataforma)
    sql += " ORDER BY titulo COLLATE NOCASE"  # NOCASE = ordena sem separar maiúsculas
    return consultar(sql, parametros)


def buscar_jogo(jogo_id):
    """Devolve o jogo com esse id, ou None se não existir."""
    linhas = consultar("SELECT * FROM jogos WHERE id = ?", (jogo_id,))
    if len(linhas) == 0:
        return None
    return linhas[0]


def atualizar_jogo(jogo_id, titulo, plataforma, genero, preco, quantidade, estoque_minimo=0):
    titulo, preco, quantidade, estoque_minimo = validar_jogo(
        titulo, plataforma, preco, quantidade, estoque_minimo
    )
    cursor = executar(
        "UPDATE jogos SET titulo = ?, plataforma = ?, genero = ?, preco = ?, "
        "quantidade = ?, estoque_minimo = ? WHERE id = ?",
        (titulo, plataforma, genero.strip(), preco, quantidade, estoque_minimo, jogo_id),
    )
    if cursor.rowcount == 0:
        raise ValueError("Jogo não encontrado.")


def excluir_jogo(jogo_id):
    vendas = consultar("SELECT id FROM vendas WHERE jogo_id = ?", (jogo_id,))
    if len(vendas) > 0:
        raise ValueError("Este jogo tem vendas registradas e não pode ser excluído.")
    cursor = executar("DELETE FROM jogos WHERE id = ?", (jogo_id,))
    if cursor.rowcount == 0:
        raise ValueError("Jogo não encontrado.")


# ------------------------------------------------------------ 4. Vendas e dashboard
def registrar_venda(jogo_id, quantidade):
    """Grava a venda e baixa o estoque. O preço do dia fica guardado na venda."""
    try:
        quantidade = int(quantidade)
    except ValueError:
        raise ValueError("A quantidade deve ser um número inteiro.")
    if quantidade <= 0:
        raise ValueError("A quantidade deve ser maior que zero.")

    jogo = buscar_jogo(jogo_id)
    if jogo is None:
        raise ValueError("Jogo não encontrado.")
    if quantidade > jogo["quantidade"]:
        raise ValueError(f"Estoque insuficiente: restam {jogo['quantidade']} unidade(s).")

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # As duas mudanças usam a MESMA conexão e um único commit no fim:
    # ou as duas valem, ou nenhuma vale.
    conn = conectar()
    try:
        conn.execute(
            "INSERT INTO vendas (jogo_id, quantidade, preco_unitario, data) VALUES (?, ?, ?, ?)",
            (jogo_id, quantidade, jogo["preco"], agora),
        )
        conn.execute(
            "UPDATE jogos SET quantidade = quantidade - ? WHERE id = ?", (quantidade, jogo_id)
        )
        conn.commit()
    except sqlite3.OperationalError as erro:
        raise erro_de_banco(erro)
    finally:
        conn.close()


def listar_vendas():
    """Histórico de vendas, da mais recente para a mais antiga."""
    return consultar(
        "SELECT v.id, j.titulo, j.plataforma, v.quantidade, v.preco_unitario, "
        "v.quantidade * v.preco_unitario AS total, v.data "
        "FROM vendas v JOIN jogos j ON j.id = v.jogo_id "
        "ORDER BY v.data DESC, v.id DESC"
    )


def indicadores():
    """Números dos cards do dashboard."""
    jogos = consultar("SELECT preco, quantidade, estoque_minimo FROM jogos")
    total_titulos = len(jogos)
    estoque_baixo = 0
    valor_estoque = 0
    for jogo in jogos:
        if jogo["quantidade"] <= jogo["estoque_minimo"]:
            estoque_baixo += 1
        valor_estoque += jogo["preco"] * jogo["quantidade"]

    mes = datetime.now().strftime("%Y-%m")  # exemplo: 2026-12
    vendas_do_mes = consultar(
        "SELECT quantidade, preco_unitario FROM vendas WHERE data LIKE ?", (mes + "%",)
    )
    faturamento_mes = 0
    for venda in vendas_do_mes:
        faturamento_mes += venda["quantidade"] * venda["preco_unitario"]

    return {
        "total_titulos": total_titulos,
        "estoque_baixo": estoque_baixo,
        "valor_estoque": valor_estoque,
        "faturamento_mes": faturamento_mes,
    }