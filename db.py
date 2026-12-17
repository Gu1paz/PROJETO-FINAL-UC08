"""Banco de dados da loja de jogos (SQLite).

Este arquivo tem tudo que mexe no banco. A interface (main.py) só chama as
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
from decimal import Decimal, InvalidOperation
from pathlib import Path

# O banco fica na mesma pasta deste arquivo, não importa de onde o programa seja executado.
DB_PATH = Path(__file__).resolve().parent / "loja_jogos.db"

PLATAFORMAS = ["PC", "PlayStation", "Xbox", "Switch"]

LIMITE_TEXTO = 100
LIMITE_QUANTIDADE = 1000000
LIMITE_PRECO = 100000


# ------------------------------------------------------------ 1. Conexão
def conectar():
    conn = sqlite3.connect(DB_PATH, timeout=10)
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
    except sqlite3.IntegrityError as erro:  # por exemplo: apagar jogo que tem vendas
        raise ValueError(f"O banco recusou a operação ({erro}).")
    except sqlite3.Error as erro:  # por exemplo: banco travado ou arquivo corrompido
        raise erro_de_banco(erro)
    finally:
        conn.close()  # o finally roda sempre, mesmo se der erro


def consultar(sql, parametros=()):
    """Roda um SELECT e devolve a lista de linhas."""
    conn = conectar()
    try:
        return conn.execute(sql, parametros).fetchall()
    except sqlite3.Error as erro:
        raise erro_de_banco(erro)
    finally:
        conn.close()


# ------------------------------------------------------------ 2. Tabelas
def criar_tabelas():
    conn = conectar()
    try:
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
            CREATE INDEX IF NOT EXISTS idx_vendas_jogo ON vendas (jogo_id);
            """
        )
    except sqlite3.Error as erro:
        raise erro_de_banco(erro)
    finally:
        conn.close()


# ------------------------------------------------------------ 3. Jogos
def converter_preco(valor):
    """Aceita 299,90 / 299.90 / 1.299,90 / R$ 50. Recusa NaN, infinito e mais de 2 casas."""
    texto = str(valor).strip().replace("R$", "").replace(" ", "")
    if "," in texto:  # formato brasileiro: o ponto separa milhar, a vírgula separa centavos
        texto = texto.replace(".", "").replace(",", ".")
    try:
        numero = Decimal(texto)
    except InvalidOperation:
        raise ValueError("O preço deve ser um número.")
    if not numero.is_finite():
        raise ValueError("O preço deve ser um número.")
    if numero.as_tuple().exponent < -2:
        raise ValueError(
            "O preço aceita no máximo 2 casas decimais. "
            "Use a vírgula só para os centavos (exemplo: 1299,90)."
        )
    return float(numero)


def converter_inteiro(valor, nome):
    try:
        return int(str(valor).strip())
    except ValueError:
        raise ValueError(f"{nome} deve ser um número inteiro.")


def validar_jogo(titulo, plataforma, genero, preco, quantidade, estoque_minimo):
    """Confere os campos. Devolve os valores já convertidos ou levanta ValueError."""
    titulo = str(titulo).strip()
    genero = str(genero or "").strip()
    if titulo == "":
        raise ValueError("Informe o título do jogo.")
    if len(titulo) > LIMITE_TEXTO or len(genero) > LIMITE_TEXTO:
        raise ValueError(f"Título e gênero aceitam no máximo {LIMITE_TEXTO} caracteres.")
    if plataforma not in PLATAFORMAS:
        raise ValueError("Escolha uma plataforma da lista.")
    preco = converter_preco(preco)
    if not (0 <= preco <= LIMITE_PRECO):
        raise ValueError(f"O preço deve ficar entre 0 e {LIMITE_PRECO}.")
    quantidade = converter_inteiro(quantidade, "A quantidade")
    estoque_minimo = converter_inteiro(estoque_minimo, "O estoque mínimo")
    if quantidade < 0 or estoque_minimo < 0:
        raise ValueError("Quantidade e estoque mínimo não podem ser negativos.")
    if quantidade > LIMITE_QUANTIDADE or estoque_minimo > LIMITE_QUANTIDADE:
        raise ValueError(f"Quantidade e estoque mínimo devem ser no máximo {LIMITE_QUANTIDADE}.")
    return titulo, genero, preco, quantidade, estoque_minimo


def titulo_ja_existe(titulo, plataforma, ignorar_id=None):
    """True se já há um jogo com o mesmo título e plataforma (sem diferenciar maiúsculas)."""
    for linha in consultar("SELECT id, titulo FROM jogos WHERE plataforma = ?", (plataforma,)):
        if linha["id"] != ignorar_id and linha["titulo"].casefold() == titulo.casefold():
            return True
    return False


def inserir_jogo(titulo, plataforma, genero, preco, quantidade, estoque_minimo=0):
    titulo, genero, preco, quantidade, estoque_minimo = validar_jogo(
        titulo, plataforma, genero, preco, quantidade, estoque_minimo
    )
    if titulo_ja_existe(titulo, plataforma):
        raise ValueError("Já existe um jogo com esse título nessa plataforma.")
    cursor = executar(
        "INSERT INTO jogos (titulo, plataforma, genero, preco, quantidade, estoque_minimo) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (titulo, plataforma, genero, preco, quantidade, estoque_minimo),
    )
    return cursor.lastrowid


def listar_jogos(busca="", plataforma="Todas"):
    """Lista os jogos. Cada linha tem estoque_baixo = 1 se quantidade <= estoque_minimo."""
    # % e _ digitados pelo usuário viram texto comum, não curinga
    busca = busca.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    sql = (
        "SELECT *, (quantidade <= estoque_minimo) AS estoque_baixo "
        "FROM jogos WHERE titulo LIKE ? ESCAPE '\\'"
    )
    parametros = ["%" + busca + "%"]  # % = qualquer texto antes ou depois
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
    titulo, genero, preco, quantidade, estoque_minimo = validar_jogo(
        titulo, plataforma, genero, preco, quantidade, estoque_minimo
    )
    if titulo_ja_existe(titulo, plataforma, ignorar_id=jogo_id):
        raise ValueError("Já existe um jogo com esse título nessa plataforma.")
    cursor = executar(
        "UPDATE jogos SET titulo = ?, plataforma = ?, genero = ?, preco = ?, "
        "quantidade = ?, estoque_minimo = ? WHERE id = ?",
        (titulo, plataforma, genero, preco, quantidade, estoque_minimo, jogo_id),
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
    """Baixa o estoque e grava a venda. O preço do dia fica guardado na venda.

    Tudo na MESMA conexão e com um único commit no fim: ou as duas mudanças
    valem, ou nenhuma vale. A checagem de estoque está dentro do próprio UPDATE
    (AND quantidade >= ?), então o estoque nunca fica negativo, mesmo que outra
    janela tenha vendido o mesmo jogo um instante antes.
    """
    quantidade = converter_inteiro(quantidade, "A quantidade")
    if quantidade <= 0:
        raise ValueError("A quantidade deve ser maior que zero.")
    if quantidade > LIMITE_QUANTIDADE:
        raise ValueError(f"A quantidade deve ser no máximo {LIMITE_QUANTIDADE}.")

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = conectar()
    try:
        baixou = conn.execute(
            "UPDATE jogos SET quantidade = quantidade - ? WHERE id = ? AND quantidade >= ?",
            (quantidade, jogo_id, quantidade),
        )
        if baixou.rowcount == 0:
            jogo = conn.execute("SELECT quantidade FROM jogos WHERE id = ?", (jogo_id,)).fetchone()
            if jogo is None:
                raise ValueError("Jogo não encontrado.")
            raise ValueError(f"Estoque insuficiente: restam {jogo['quantidade']} unidade(s).")
        # O preço é lido aqui dentro, na mesma transação do UPDATE
        conn.execute(
            "INSERT INTO vendas (jogo_id, quantidade, preco_unitario, data) "
            "SELECT id, ?, preco, ? FROM jogos WHERE id = ?",
            (quantidade, agora, jogo_id),
        )
        conn.commit()
    except sqlite3.IntegrityError as erro:
        raise ValueError(f"O banco recusou a venda ({erro}).")
    except sqlite3.Error as erro:
        raise erro_de_banco(erro)
    finally:
        conn.close()  # sem commit, o close descarta qualquer mudança pela metade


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
    estoque = consultar(
        "SELECT COUNT(*) AS titulos, "
        "COALESCE(SUM(quantidade <= estoque_minimo), 0) AS baixo, "
        "COALESCE(SUM(preco * quantidade), 0) AS valor "
        "FROM jogos"
    )[0]
    mes = datetime.now().strftime("%Y-%m")  # exemplo: 2026-12
    faturamento = consultar(
        "SELECT COALESCE(SUM(quantidade * preco_unitario), 0) AS total "
        "FROM vendas WHERE substr(data, 1, 7) = ?",
        (mes,),
    )[0]
    return {
        "total_titulos": estoque["titulos"],
        "estoque_baixo": estoque["baixo"],
        "valor_estoque": estoque["valor"],
        "faturamento_mes": faturamento["total"],
    }