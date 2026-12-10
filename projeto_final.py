"""Loja de Jogos - Controle de Estoque (CustomTkinter + SQLite).

Passo 3: janela principal, menu lateral e troca de telas.
As telas ainda são marcadores; elas serão preenchidas nos próximos passos.
"""

import sys
sys.dont_write_bytecode = True
import customtkinter as ctk
import db

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

COR_ATIVO = ("gray75", "gray25")  # botão do menu da tela que está aberta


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
        super()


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