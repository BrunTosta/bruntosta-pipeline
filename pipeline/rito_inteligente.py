"""Rito Inteligente v1 — leitor passivo de mensagens, seguro por padrão.

Não captura o cliente do League, não envia mensagens e não interage com o jogo.
O módulo LoL aceita somente mensagens simuladas até haver confirmação explícita de
compatibilidade para um método de captura passivo.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import queue
import re
import tempfile
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol


GLOSSARIO = {
    "gank": "gank", "jungle": "selva", "bot": "bot", "dive": "dive",
    "peel": "proteção", "push": "pressionar a rota", "play safe": "jogar safe",
}


def traduzir_lol(texto: str) -> str:
    """Traduz frases comuns sem descaracterizar termos úteis de LoL."""
    saida = texto.strip()
    pares = {
        "play safe": "joga safe", "be careful": "cuidado", "on my way": "estou indo",
        "need help": "preciso de ajuda", "good job": "boa", "well played": "bem jogado",
        "enemy missing": "inimigo sumiu", "push bot": "pressiona o bot",
        "fall back": "recua", "let's group": "vamos agrupar", "no flash": "sem flash",
    }
    for ingles, portugues in pares.items():
        saida = re.sub(r"\b" + re.escape(ingles) + r"\b", portugues, saida, flags=re.I)
    saida = re.sub(r"\bjungle\b", "selva", saida, flags=re.I)
    # Mantém nomes de rota e jargão; não há chamada a serviço externo nesta trilha de baixa latência.
    return saida


def sugestao_em_ingles(pedido: str) -> tuple[str, str] | None:
    """Sugestões curtas, faladas apenas sob pedido explícito do Bruno."""
    p = pedido.casefold()
    regras = [
        (("jogar recuado", "jogar safe", "seguro"), "I'll play safe.", "Vou jogar recuado."),
        (("preciso de ajuda", "ajuda"), "I need help.", "Preciso de ajuda."),
        (("estou indo", "a caminho"), "I'm on my way.", "Estou a caminho."),
        (("sem flash",), "No flash.", "Ele está sem flash."),
        (("vamos agrupar", "agrupar"), "Let's group.", "Vamos agrupar."),
    ]
    for chaves, ingles, significado in regras:
        if any(chave in p for chave in chaves):
            return ingles, significado
    return None


def relevante_youtube(texto: str) -> int:
    """Retorna 0 para spam e 2/3 para comentários que merecem voz."""
    normal = " ".join(texto.casefold().split())
    if len(normal) < 3 or len(normal) > 280 or re.search(r"(.)\1{7,}", normal):
        return 0
    if "?" in normal or any(x in normal for x in ("pergunta", "vai jogar", "quando", "veigar", "mf")):
        return 3
    return 2 if any(x in normal for x in ("boa", "gg", "salve", "oi rito")) else 0


@dataclass(frozen=True)
class Mensagem:
    origem: str
    autor: str
    texto: str
    recebida_em: float = field(default_factory=time.monotonic)
    privada: bool = False
    relevancia: int = 1

    @property
    def chave(self) -> str:
        bruto = f"{self.origem}|{self.autor.casefold()}|{self.texto.casefold()}"
        return hashlib.sha256(bruto.encode()).hexdigest()


class SaidaVoz(Protocol):
    def falar(self, texto: str) -> None: ...
    def parar(self) -> None: ...


class SaidaConsole:
    """Saída segura para teste: não usa dispositivo de áudio."""
    def __init__(self) -> None:
        self.falas: list[str] = []

    def falar(self, texto: str) -> None:
        self.falas.append(texto)
        print(f"[Rito] {texto}")

    def parar(self) -> None:
        pass


class SaidaEdgeTTS:
    """TTS localmente acionado. Usa o dispositivo padrão ou um nome pygame selecionado."""
    def __init__(self, dispositivo: str | None = None) -> None:
        self.dispositivo = dispositivo
        self._fila: queue.Queue[str | None] = queue.Queue(maxsize=8)
        self._parar = threading.Event()
        self._thread = threading.Thread(target=self._rodar, daemon=True)
        self._thread.start()

    def falar(self, texto: str) -> None:
        if not self._parar.is_set():
            try:
                self._fila.put_nowait(texto)
            except queue.Full:
                pass  # prioridade/cooldown impedem acúmulo e travamento durante a partida

    def parar(self) -> None:
        self._parar.set()
        try:
            self._fila.put_nowait(None)
        except queue.Full:
            pass

    def _rodar(self) -> None:
        try:
            import edge_tts
            import pygame
            pygame.mixer.init(devicename=self.dispositivo or None)
        except Exception as erro:
            print(f"Áudio Rito indisponível: {type(erro).__name__}")
            return
        while not self._parar.is_set():
            texto = self._fila.get()
            if texto is None:
                break
            try:
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as arquivo:
                    nome = arquivo.name
                asyncio.run(edge_tts.Communicate(texto, "pt-BR-AntonioNeural", rate="+8%").save(nome))
                pygame.mixer.music.load(nome)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy() and not self._parar.is_set():
                    time.sleep(.03)
                Path(nome).unlink(missing_ok=True)
            except Exception as erro:
                print(f"TTS Rito falhou: {type(erro).__name__}")


class FilaPrioritaria:
    def __init__(self, voz: SaidaVoz, intervalo_s: float = 2.5, maximo: int = 5) -> None:
        self.voz, self.intervalo_s, self.maximo = voz, intervalo_s, maximo
        self.pausada, self._ultima = False, 0.0
        self._itens: list[tuple[int, float, str]] = []

    def adicionar(self, texto: str, prioridade: int = 1) -> bool:
        agora = time.monotonic()
        if self.pausada or (prioridade < 3 and agora - self._ultima < self.intervalo_s):
            return False
        self._itens.append((prioridade, agora, texto))
        self._itens.sort(key=lambda item: (-item[0], item[1]))
        del self._itens[self.maximo:]
        prioridade, _, fala = self._itens.pop(0)
        self.voz.falar(fala)
        self._ultima = agora
        return True

    def pausar(self, valor: bool) -> None:
        self.pausada = valor
        if valor:
            self._itens.clear()
            self.voz.parar()


class RitoInteligente:
    """Núcleo independente: recebe mensagens, filtra e envia à voz/interface."""
    def __init__(self, voz: SaidaVoz | None = None, historico_max: int = 400) -> None:
        self.voz = voz or SaidaConsole()
        self.fila = FilaPrioritaria(self.voz)
        self.vistos: deque[str] = deque(maxlen=historico_max)
        self._vistos_set: set[str] = set()
        self.mensagens: deque[Mensagem] = deque(maxlen=100)
        self.modulos = {"lol": False, "youtube": False}

    def receber(self, mensagem: Mensagem) -> bool:
        if mensagem.privada or mensagem.chave in self._vistos_set:
            return False
        if len(self.vistos) == self.vistos.maxlen:
            self._vistos_set.discard(self.vistos[0])
        self.vistos.append(mensagem.chave)
        self._vistos_set.add(mensagem.chave)
        self.mensagens.append(mensagem)
        texto = traduzir_lol(mensagem.texto) if mensagem.origem in ("lol", "youtube") else mensagem.texto
        prefixo = "Chat do jogo" if mensagem.origem == "lol" else mensagem.autor
        return self.fila.adicionar(f"{prefixo}: {texto}", mensagem.relevancia)

    def pedido_de_resposta(self, pedido: str) -> str | None:
        sugestao = sugestao_em_ingles(pedido)
        if not sugestao:
            return None
        ingles, significado = sugestao
        self.fila.adicionar(f"Você pode dizer: {ingles}. Quer dizer: {significado}", prioridade=3)
        return ingles


class CapturaLoL:
    """Barreira de segurança para impedir captura real até aprovação de política."""
    METODO = "simulado"
    def iniciar(self) -> None:
        raise RuntimeError("Captura do LoL bloqueada: somente mensagens simuladas nesta versão.")


class LeitorYouTube:
    """Adaptador somente-leitura da API oficial; nenhum endpoint de escrita é exposto."""
    def __init__(self, cliente, *, max_resultados: int = 25) -> None:
        self.cliente, self.max_resultados = cliente, max_resultados
        self.live_chat_id: str | None = None
        self.page_token: str | None = None

    def descobrir_live(self) -> str | None:
        resposta = self.cliente.liveBroadcasts().list(
            part="snippet", broadcastStatus="active", broadcastType="all", mine=True
        ).execute()
        itens = resposta.get("items", [])
        self.live_chat_id = itens[0].get("snippet", {}).get("liveChatId") if itens else None
        return self.live_chat_id

    def ler_novas(self) -> list[Mensagem]:
        if not self.live_chat_id:
            return []
        resposta = self.cliente.liveChatMessages().list(
            liveChatId=self.live_chat_id, part="snippet,authorDetails", maxResults=self.max_resultados,
            pageToken=self.page_token
        ).execute()
        self.page_token = resposta.get("nextPageToken", self.page_token)
        retorno = []
        for item in resposta.get("items", []):
            snippet, autor = item.get("snippet", {}), item.get("authorDetails", {})
            texto = snippet.get("displayMessage", "").strip()
            nome = autor.get("displayName", "participante")
            prioridade = relevante_youtube(texto)
            if prioridade:
                retorno.append(Mensagem("youtube", nome, texto, relevancia=prioridade))
        return retorno


def criar_leitor_youtube_autorizado():
    """Abre apenas credencial `youtube.readonly`; não renova nem cria token automaticamente."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    token = Path(__file__).resolve().parent / "config" / "rito_youtube_readonly_token.json"
    if not token.exists():
        raise RuntimeError("OAuth não configurado. Execute scripts/auth_rito_youtube.py manualmente.")
    credenciais = Credentials.from_authorized_user_file(
        str(token), ["https://www.googleapis.com/auth/youtube.readonly"])
    return LeitorYouTube(build("youtube", "v3", credentials=credenciais))


class JanelaRito:
    """Interface opcional, separada do jogo e utilizável em um segundo monitor."""
    def __init__(self, rito: RitoInteligente) -> None:
        import tkinter as tk
        from tkinter import ttk
        self.rito, self.tk = rito, tk
        self.raiz = tk.Tk()
        self.raiz.title("Rito Inteligente v1")
        self.raiz.geometry("720x480")
        topo = ttk.Frame(self.raiz, padding=10)
        topo.pack(fill="x")
        self.estado = tk.StringVar(value="LoL: simulação bloqueada | YouTube: não autorizado | Áudio: ativo")
        ttk.Label(topo, textvariable=self.estado).pack(anchor="w")
        self.lol = tk.BooleanVar(value=False)
        self.youtube = tk.BooleanVar(value=False)
        self.mudo = tk.BooleanVar(value=False)
        ttk.Checkbutton(topo, text="LoL (somente simulação)", variable=self.lol,
                        command=self._atualizar).pack(side="left", padx=(0, 8))
        ttk.Checkbutton(topo, text="YouTube", variable=self.youtube,
                        command=self._atualizar).pack(side="left", padx=8)
        ttk.Checkbutton(topo, text="Silenciar", variable=self.mudo,
                        command=self._atualizar).pack(side="left", padx=8)
        ttk.Button(topo, text="Testar mensagem", command=self._testar).pack(side="right")
        abas = ttk.Notebook(self.raiz)
        abas.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.lista = {}
        for chave, titulo in [("lol", "LoL / traduções"), ("youtube", "YouTube"), ("sugestoes", "Respostas em inglês")]:
            quadro = ttk.Frame(abas, padding=8)
            abas.add(quadro, text=titulo)
            caixa = tk.Listbox(quadro)
            caixa.pack(fill="both", expand=True)
            self.lista[chave] = caixa
        self._refrescar()

    def _atualizar(self) -> None:
        self.rito.modulos["lol"] = self.lol.get()
        self.rito.modulos["youtube"] = self.youtube.get()
        self.rito.fila.pausar(self.mudo.get())
        audio = "silenciado" if self.mudo.get() else "ativo"
        self.estado.set(f"LoL: {'simulação' if self.lol.get() else 'desligado'} | "
                        f"YouTube: {'ligado' if self.youtube.get() else 'desligado'} | Áudio: {audio}")

    def _testar(self) -> None:
        self.rito.receber(Mensagem("lol", "Ally", "Play safe, jungle is bot.", relevancia=2))
        self.rito.pedido_de_resposta("como digo que vou jogar recuado?")
        self._refrescar()

    def _refrescar(self) -> None:
        for caixa in self.lista.values():
            caixa.delete(0, self.tk.END)
        for msg in self.rito.mensagens:
            destino = "lol" if msg.origem == "lol" else "youtube"
            texto = traduzir_lol(msg.texto) if destino == "lol" else msg.texto
            self.lista[destino].insert(self.tk.END, f"{msg.autor}: {texto}")
        for fala in getattr(self.rito.voz, "falas", []):
            if "Você pode dizer:" in fala:
                self.lista["sugestoes"].insert(self.tk.END, fala)
        self.raiz.after(500, self._refrescar)

    def abrir(self) -> None:
        self.raiz.mainloop()


def executar_simulacao(com_audio: bool = False, dispositivo: str | None = None) -> RitoInteligente:
    rito = RitoInteligente(SaidaEdgeTTS(dispositivo) if com_audio else SaidaConsole())
    rito.modulos["lol"] = True
    for autor, texto in [("Ally", "Play safe, jungle is bot."), ("Ally", "Play safe, jungle is bot."),
                         ("Pedro", "Você vai jogar de Veigar na próxima?")]:
        rito.receber(Mensagem("lol" if autor == "Ally" else "youtube", autor, texto,
                              relevancia=3 if autor == "Pedro" else 2))
    rito.pedido_de_resposta("Rito, como digo que vou jogar recuado?")
    return rito


def main() -> None:
    parser = argparse.ArgumentParser(description="Rito Inteligente v1 (seguro por padrão)")
    parser.add_argument("--simular", action="store_true", help="roda mensagens simuladas; não acessa LoL/YouTube")
    parser.add_argument("--audio", action="store_true", help="fala a simulação no dispositivo padrão")
    parser.add_argument("--dispositivo", help="nome do dispositivo de saída reconhecido pelo pygame/SDL")
    parser.add_argument("--interface", action="store_true", help="abre a janela independente do Rito")
    args = parser.parse_args()
    if not args.simular:
        parser.error("use --simular; integrações reais exigem configuração e autorização explícita")
    rito = executar_simulacao(args.audio, args.dispositivo)
    if args.interface:
        JanelaRito(rito).abrir()


if __name__ == "__main__":
    main()
