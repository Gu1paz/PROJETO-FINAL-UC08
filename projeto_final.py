"""Loja de Jogos - Controle de Estoque (CustomTkinter + SQLite).

Passo 3: janela principal, menu lateral e troca de telas.
As telas ainda são marcadores; elas serão preenchidas nos próximos passos.
"""

import sys
sys.dont_write_bytecode = True
import customtkinter as ctk
from tkinter import messagebox, ttk
import db

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

COR_ATIVO = ("gray75", "gray25")  # botão do menu da tela que está aberta

def estilo_tabela():
    """Deixa o ttk.Treeview com as cores do tema escuro (o CustomTkinter não tem tabela própria)."""
    estilo = ttk.Style()
    estilo.theme_use("default")  # o tema padrão do Windows ignora as cores abaixo
    estilo.configure(
        "Treeview",
        background="#2b2b2b",
        foreground="white",
        fieldbackground="#2b2b2b",
        rowheight=28,
        borderwidth=0,
    )
    estilo.map("Treeview", background=[("selected", "#1f538d")])
    estilo.configure("Treeview.Heading", background="#333333", foreground="white", relief="flat")
    estilo.map("Treeview.Heading", background=[("active", "#3c3c3c")])

class TelaBase(ctk.CTkFrame):
    """Base de todas as telas: um título e um gancho para recarregar dados."""

    titulo = ""

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(
            self, text=self.titulo, font=ctk.CTkFont(size=24, weight="bold")
        ).pack(anchor="w", padx=24, pady=(24, 8))

    def ao_mostrar(self):
        """Chamado toda vez que a tela aparece. As telas reais recarregam os dados aqui."""


class TelaDashboard(TelaBase):
    titulo = "Dashboard"



class TelaJogos(TelaBase):
    titulo = "Jogos"

    def __init__(self, master):
        super().__init__(master)
        self.id_selecionado = None  # id do jogo escolhido na tabela (None = nenhum)

        form = ctk.CTkFrame(self)
        form.pack(fill="x", padx=24, pady=8)

        ctk.CTkLabel(form, text="Nome do jogo:").grid(row=0, column=0, padx=8, pady=4, sticky="w")
        self.entry_titulo = ctk.CTkEntry(form, width=260)
        self.entry_titulo.grid(row=0, column=1, padx=8, pady=4)

        ctk.CTkLabel(form, text="Plataforma").grid(row=1, column=0, padx=8, pady=4, sticky="w")
        self.combo_plataforma = ctk.CTkComboBox(form, values=db.PLATAFORMAS, state="readonly")
        self.combo_plataforma.grid(row=1, column=1, padx=8, pady=4, sticky="w")

        ctk.CTkLabel(form, text="Gênero").grid(row=2, column=0, padx=8, pady=4, sticky="w")
        self.entry_genero = ctk.CTkEntry(form, width=260)
        self.entry_genero.grid(row=2, column=1, padx=8, pady=4)

        ctk.CTkLabel(form, text="Preço R$").grid(row=3, column=0, padx=8, pady=4, sticky="w")
        self.entry_preco = ctk.CTkEntry(form, width=260)
        self.entry_preco.grid(row=3, column=1, padx=8, pady=4)

        ctk.CTkLabel(form, text="Estoque atual").grid(row=4, column=0, padx=8, pady=4, sticky="w")
        self.entry_quantidade = ctk.CTkEntry(form, width=260)
        self.entry_quantidade.grid(row=4, column=1, padx=8, pady=4)

        ctk.CTkLabel(form, text="Estoque mínimo").grid(row=5, column=0, padx=8, pady=4, sticky="w")
        self.entry_minimo = ctk.CTkEntry(form, width=260)
        self.entry_minimo.grid(row=5, column=1, padx=8, pady=4)
        self.entry_minimo.insert(0, "0")

        # Quatro botões lado a lado, dentro de uma caixa só deles
        botoes = ctk.CTkFrame(self, fg_color="transparent")
        botoes.pack(anchor="w", padx=24, pady=8)
        ctk.CTkButton(botoes, text="Cadastrar", command=self.cadastrar).pack(side="left", padx=(0, 8))
        ctk.CTkButton(botoes, text="Editar", command=self.editar).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            botoes, text="Excluir", command=self.excluir, fg_color="#a83232", hover_color="#7d2424"
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            botoes, text="Limpar", command=self.limpar, fg_color="gray40", hover_color="gray30"
        ).pack(side="left")

        # Tabela com os jogos cadastrados
        estilo_tabela()
        colunas = ("titulo", "plataforma", "genero", "preco", "estoque", "minimo")
        cabecalhos = {
            "titulo": "Título",
            "plataforma": "Plataforma",
            "genero": "Gênero",
            "preco": "Preço (R$)",
            "estoque": "Estoque",
            "minimo": "Mínimo",
        }
        larguras = {"titulo": 260, "plataforma": 110, "genero": 160, "preco": 90, "estoque": 80, "minimo": 80}

        self.tabela = ttk.Treeview(self, columns=colunas, show="headings")
        for coluna in colunas:
            self.tabela.heading(coluna, text=cabecalhos[coluna], anchor="w")
            self.tabela.column(coluna, width=larguras[coluna], anchor="w")
        self.tabela.tag_configure("baixo", foreground="#ff6b6b")  # estoque baixo fica vermelho
        self.tabela.pack(fill="both", expand=True, padx=24, pady=(8, 24))
        self.tabela.bind("<<TreeviewSelect>>", self.ao_selecionar)

    def ao_mostrar(self):
        self.carregar()

    def carregar(self):
        """Apaga as linhas da tabela e desenha de novo o que está no banco."""
        for linha in self.tabela.get_children():
            self.tabela.delete(linha)
        for jogo in db.listar_jogos():
            tags = ("baixo",) if jogo["estoque_baixo"] else ()
            self.tabela.insert(
                "",
                "end",
                iid=str(jogo["id"]),  # guarda o id do banco; é com ele que editamos e excluímos
                values=(
                    jogo["titulo"],
                    jogo["plataforma"],
                    jogo["genero"],
                    f"{jogo['preco']:.2f}",
                    jogo["quantidade"],
                    jogo["estoque_minimo"],
                ),
                tags=tags,
            )

    def ao_selecionar(self, evento):
        """Clicou numa linha da tabela: coloca os dados dela no formulário."""
        escolhidos = self.tabela.selection()
        if len(escolhidos) == 0:
            return
        jogo = db.buscar_jogo(int(escolhidos[0]))
        if jogo is None:
            return
        self.limpar_campos()
        self.id_selecionado = jogo["id"]
        self.entry_titulo.insert(0, jogo["titulo"])
        self.combo_plataforma.set(jogo["plataforma"])
        self.entry_genero.insert(0, jogo["genero"] or "")
        self.entry_preco.insert(0, f"{jogo['preco']:.2f}")
        self.entry_quantidade.insert(0, str(jogo["quantidade"]))
        self.entry_minimo.delete(0, "end")
        self.entry_minimo.insert(0, str(jogo["estoque_minimo"]))

    def cadastrar(self):
        try:
            db.inserir_jogo(
                self.entry_titulo.get(),
                self.combo_plataforma.get(),
                self.entry_genero.get(),
                self.entry_preco.get(),
                self.entry_quantidade.get(),
                self.entry_minimo.get(),
            )
        except ValueError as erro:
            messagebox.showerror("Erro de validação", str(erro))
            return
        except Exception as erro:
            messagebox.showerror("Erro inesperado", str(erro))
            return
        messagebox.showinfo("Sucesso", "Jogo cadastrado com sucesso!")
        self.limpar()
        self.carregar()

    def editar(self):
        if self.id_selecionado is None:
            messagebox.showwarning("Atenção", "Clique em um jogo da tabela para editar.")
            return
        try:
            db.atualizar_jogo(
                self.id_selecionado,
                self.entry_titulo.get(),
                self.combo_plataforma.get(),
                self.entry_genero.get(),
                self.entry_preco.get(),
                self.entry_quantidade.get(),
                self.entry_minimo.get(),
            )
        except ValueError as erro:
            messagebox.showerror("Erro de validação", str(erro))
            return
        except Exception as erro:
            messagebox.showerror("Erro inesperado", str(erro))
            return
        messagebox.showinfo("Sucesso", "Jogo atualizado com sucesso!")
        self.limpar()
        self.carregar()

    def excluir(self):
        if self.id_selecionado is None:
            messagebox.showwarning("Atenção", "Clique em um jogo da tabela para excluir.")
            return
        jogo = db.buscar_jogo(self.id_selecionado)
        nome = jogo["titulo"] if jogo else "este jogo"
        if not messagebox.askyesno("Confirmar exclusão", f"Excluir {nome}?"):
            return
        try:
            db.excluir_jogo(self.id_selecionado)
        except ValueError as erro:
            messagebox.showerror("Não foi possível excluir", str(erro))
            return
        except Exception as erro:
            messagebox.showerror("Erro inesperado", str(erro))
            return
        self.limpar()
        self.carregar()

    def limpar_campos(self):
        self.entry_titulo.delete(0, "end")
        self.combo_plataforma.set("")
        self.entry_genero.delete(0, "end")
        self.entry_preco.delete(0, "end")
        self.entry_quantidade.delete(0, "end")
        self.entry_minimo.delete(0, "end")
        self.entry_minimo.insert(0, "0")

    def limpar(self):
        """Botão Limpar: esvazia o formulário e tira a seleção da tabela."""
        self.limpar_campos()
        self.id_selecionado = None
        for item in self.tabela.selection():
            self.tabela.selection_remove(item)

class TelaVendas(TelaBase):
    titulo = "Vendas"


class App(ctk.CTk):
    TELAS = {"Dashboard": TelaDashboard, "Jogos": TelaJogos, "Vendas": TelaVendas}

    def __init__(self):
        super().__init__()
        self.title("Loja de Jogos - Controle de Estoque")
        self.geometry("1100x650")
        self.minsize(900, 550)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._criar_menu()
        self._criar_area_principal()    
        self.mostrar("Dashboard")

    def _criar_menu(self):
        menu = ctk.CTkFrame(self, width=200, corner_radius=0)
        menu.grid(row=0, column=0, sticky="nsw")
        menu.grid_propagate(False)

        ctk.CTkLabel(
            menu, text="Loja de Jogos", font=ctk.CTkFont(size=20, weight="bold")
        ).pack(padx=20, pady=(24, 24))

        self.botoes = {}
        for nome in self.TELAS:
            botao = ctk.CTkButton(
                menu,
                text=nome,
                anchor="w",
                height=40,
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray70", "gray30"),
                command=lambda n=nome: self.mostrar(n),
            )
            botao.pack(fill="x", padx=12, pady=4)
            self.botoes[nome] = botao

    def _criar_area_principal(self):
        direita = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        direita.grid(row=0, column=1, sticky="nsew")
        direita.grid_columnconfigure(0, weight=1)
        direita.grid_rowconfigure(1, weight=1)

        cabecalho = ctk.CTkFrame(direita, height=56, corner_radius=0)
        cabecalho.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            cabecalho,
            text="Sistema de Controle de Estoque - Loja de Jogos",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left", padx=24, pady=14)

        area = ctk.CTkFrame(direita, corner_radius=0, fg_color="transparent")
        area.grid(row=1, column=0, sticky="nsew")
        area.grid_columnconfigure(0, weight=1)
        area.grid_rowconfigure(0, weight=1)

        # Uma tela por frame, todas empilhadas no mesmo lugar; tkraise traz uma para frente.
        self.telas = {}
        for nome, classe in self.TELAS.items():
            tela = classe(area)
            tela.grid(row=0, column=0, sticky="nsew")
            self.telas[nome] = tela

    def mostrar(self, nome):
        for n, botao in self.botoes.items():
            botao.configure(fg_color=COR_ATIVO if n == nome else "transparent")
        tela = self.telas[nome]
        tela.tkraise()
        tela.ao_mostrar()


def main():
    db.criar_tabelas()
    App().mainloop()


if __name__ == "__main__":
    main()