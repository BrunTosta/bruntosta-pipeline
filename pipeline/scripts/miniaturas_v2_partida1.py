"""Propostas de miniatura (14/11) para o longo 2.0 e os 2 Shorts da partida 1 de 10/11. Só gera arquivos em saida\\v2_partida1_2026-11-10\\miniaturas\\;
não altera capas existentes, não publica. Textos = dados reais (Riot) ou falas reais do Bruno (transcrição), conferidos por assert.
Longo: gramática "item neon" aprovada na F4 (splash + itens com borda neon + título gigante em gradiente).
Shorts: capa vertical 1080x1920 a partir de um quadro REAL do próprio Short + texto curto.
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import miniatura_item_neon as MN  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "saida" / "v2_partida1_2026-11-10" / "miniaturas"
PROJ = RAIZ / "trabalho" / "2026-11-10_23-42-43"


def longo(variante):
    import kit_hf
    riot, extra = MN.dados()
    _, _, icone = kit_hf._ddragon()
    et = json.loads((RAIZ / "config" / "etiquetas_itens.json").read_text(encoding="utf-8"))["itens"]
    splash = Image.open(RAIZ / "assets" / "lol" / "splash" / f"{riot['campeao']}_0.jpg")
    tela = MN.fundo(splash, (138, 77, 255) if variante != "virada" else (60, 200, 190))
    ch = MN.campeao(splash)
    tela.alpha_composite(ch, ((MN.L - ch.width) // 2, (MN.A - ch.height) // 2 - 30))
    v = Image.new("RGBA", (MN.L, MN.A), (0, 0, 0, 0))
    ImageDraw.Draw(v).rectangle([0, int(MN.A * 0.55), MN.L, MN.A], fill=(5, 1, 14, 160))
    tela.alpha_composite(v.filter(ImageFilter.GaussianBlur(70)))
    for iid, xy, cor in zip(MN.ITENS, [(40, 40), (1020, 40), (40, 340)], MN.CORES):
        MN.quadro_item(tela, Image.open(icone(iid)), xy, 220, cor, et[iid]["etiqueta"])
    pior, fim = MN.kfmt(extra["pior_momento"]["diff"]), MN.kfmt(extra["final"]["diff"])
    if variante == "virada":
        l1, l2, tam, base, gl = "OURO DO TIME", f"{pior} → {fim}", 126, (50, 235, 205), (40, 220, 200)
        assert pior == "-2,3K" and fim == "+5,5K"
    else:
        l1, l2, tam, base, gl = "VEIGAR ADC · 74K DE DANO", riot["kda"], 200, (150, 90, 255), (138, 77, 255)
        assert riot["kda"] == "13/10/14" and round(riot["dano_campeoes"] / 1000) == 74
    MN.texto_grad(tela, (MN.L // 2, 396), l1, 66, (255, 255, 255), (230, 220, 255), stroke=10, centro=True)
    MN.texto_grad(tela, (MN.L // 2, 478 if tam < 200 else 470), l2, tam, (255, 255, 255), base, stroke=16, centro=True, glow=gl)
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"longo_v2_miniatura_{variante}.jpg"
    tela.convert("RGB").save(dest, quality=93)
    return dest, (l1, l2)


def capa_short(video, t, linhas, dest):
    """Capa 1080x1920: quadro real do Short no instante t + faixa escura + 2 linhas de texto (Anton) com contorno."""
    from PIL import ImageFont
    tmp = OUT / "_quadro.jpg"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", str(tmp)], check=True)
    im = Image.open(tmp).convert("RGBA")
    tmp.unlink()
    v = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(v).rectangle([0, 560, im.width, 1060], fill=(8, 2, 20, 170))
    im.alpha_composite(v.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(im)
    y = 640
    for txt, tam, cor in linhas:
        f = ImageFont.truetype(str(MN.FONTE), tam)
        while d.textlength(txt, font=f) > 1000 and tam > 60:
            tam -= 6
            f = ImageFont.truetype(str(MN.FONTE), tam)
        d.text((540, y), txt, font=f, fill=cor, anchor="ma", stroke_width=10, stroke_fill=(7, 2, 15))
        y += int(tam * 1.12)
    im.convert("RGB").save(dest, quality=93)
    return dest


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for var in ("kda", "virada"):
        print(longo(var))
    V = RAIZ / "saida" / "v2_partida1_2026-11-10"
    if (V / "short_A_nao_apertei_o_R.mp4").exists():
        print(capa_short(V / "short_A_nao_apertei_o_R.mp4", 17.0, [("“NÃO CONSEGUI", 120, (255, 255, 255)), ("NEM APERTAR", 120, (255, 255, 255)),
                                                                     ("MEU R”", 150, (255, 216, 74))], OUT / "short_A_capa.jpg"))
    if (V / "short_B_conteudo_de_qualidade.mp4").exists():
        print(capa_short(V / "short_B_conteudo_de_qualidade.mp4", 35.5, [("“ISSO AQUI É", 116, (255, 255, 255)), ("CONTEÚDO DE", 116, (255, 255, 255)),
                                                                          ("QUALIDADE”", 150, (255, 216, 74))], OUT / "short_B_capa.jpg"))
