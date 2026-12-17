#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
extrair_precos.py — Leitor de tabela de preços em PDF
===================================================
Lê uma tabela de preços de fornecedor em PDF e gera uma planilha normalizada
(produto, variação, preço) em CSV e XLSX, SEM ajuste manual.

O PDF de exemplo mistura de propósito três formatos na mesma tabela:
  • páginas 2–3: tabela em grade, texto digital (uma coluna de preço por grade de tecido);
  • página 4:    duas colunas com "linha pontilhada" (rótulo .... R$ valor);
  • página 5:    página ESCANEADA (imagem, sem texto) → exige OCR.

A ideia central é separar o que a máquina extrai do que uma pessoa confere.
Por isso o programa não tenta "adivinhar" preço duvidoso: ele extrai tudo e MARCA
cada valor com um status (ok / revisar / indisponivel / sob_consulta), deixando a
conferência humana explícita na própria planilha.

Uso:
    python extrair_precos.py [caminho_do_pdf] [pasta_de_saida]

Sem argumentos, usa o PDF de exemplo ao lado do script e grava em ../saida.
"""
from __future__ import annotations

import csv
import os
import re
import sys
import unicodedata
from dataclasses import dataclass, asdict
from datetime import date

import pdfplumber

# ----------------------------------------------------------------------------
# Modelo de dados
# ----------------------------------------------------------------------------

STATUS_OK = "ok"
STATUS_REVISAR = "revisar"
STATUS_INDISPONIVEL = "indisponivel"
STATUS_SOB_CONSULTA = "sob_consulta"


@dataclass
class Linha:
    pagina: int
    secao: str
    codigo: str
    produto: str
    variacao: str
    medidas_cm: str
    preco_rs: float | None
    preco_texto: str
    status: str
    origem: str              # "texto_digital" ou "ocr_scan"
    confianca: float         # 1.0 para texto digital; score do OCR para scan
    observacao: str = ""

    def add_obs(self, msg: str) -> None:
        self.observacao = (self.observacao + " | " + msg).strip(" |") if self.observacao else msg


# ----------------------------------------------------------------------------
# Utilidades de texto e de dinheiro
# ----------------------------------------------------------------------------

def sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


MOEDA_RE = re.compile(r"\d[\d.\s,]*\d|\d")


def parse_preco(texto: str):
    """Interpreta um valor de preço vindo do PDF ou do OCR.

    Retorna (valor_float_ou_None, status, flag_obs).
    Trata formato brasileiro (9.870,00), ausência de centavos (2.350) e o
    deslize típico de OCR que troca a vírgula decimal por ponto (5.640.00).
    """
    t = texto.strip()
    tl = sem_acento(t)
    if t in ("—", "-", "–", "") or tl in ("", "-"):
        return None, STATUS_INDISPONIVEL, "grade/variação não disponível (—)"
    if "sob consulta" in tl:
        return None, STATUS_SOB_CONSULTA, "preço sob consulta"

    m = MOEDA_RE.search(t.replace("R$", ""))
    if not m:
        return None, STATUS_REVISAR, f"preço não reconhecido: {t!r}"

    bruto = m.group(0)
    partes = [p for p in re.split(r"[.,\s]+", bruto.strip()) if p != ""]
    if not partes:
        return None, STATUS_REVISAR, f"preço não reconhecido: {t!r}"

    # Regra geral: o último grupo, se tiver 2 dígitos, são os centavos.
    if len(partes) > 1 and len(partes[-1]) == 2:
        inteiro = "".join(partes[:-1])
        centavos = partes[-1]
        return float(f"{inteiro}.{centavos}"), STATUS_OK, ""
    else:
        # Sem centavos explícitos (ex.: "2.350"): assume .00 e pede conferência.
        return float("".join(partes)), STATUS_REVISAR, "valor sem centavos no documento — confirmar se é inteiro"


def is_bold(w: dict) -> bool:
    return "bold" in w.get("fontname", "").lower()


def agrupar_linhas(words, tol: float = 3.0):
    """Agrupa palavras em linhas visuais pela coordenada vertical `top`."""
    ws = sorted(words, key=lambda w: (round(w["top"], 1), w["x0"]))
    linhas, atual, base = [], [], None
    for w in ws:
        if base is None or abs(w["top"] - base) <= tol:
            atual.append(w)
            base = w["top"] if base is None else base
        else:
            linhas.append(sorted(atual, key=lambda x: x["x0"]))
            atual, base = [w], w["top"]
    if atual:
        linhas.append(sorted(atual, key=lambda x: x["x0"]))
    return linhas


# ----------------------------------------------------------------------------
# Parser A — Estofados (páginas 2 e 3): grade digital
# ----------------------------------------------------------------------------

CODIGO_RE = re.compile(r"^[A-Z]{2,4}-\d{2,3}$")
MEDIDA_RE = re.compile(r"\d+\s*[×x]\s*\d+\s*[×x]\s*\d+")

GRADES = ["Grade 1", "Grade 2", "Grade 3", "Grade 4", "Couro"]
# bandas de x0 dos valores de preço (observadas no layout do PDF, página paisagem)
BANDAS_GRADE = [(470, 540), (540, 610), (610, 680), (680, 752), (752, 820)]


def _valor_por_banda(words):
    """Distribui as palavras de preço de uma linha nas 5 colunas de grade por x0."""
    celulas = ["" for _ in GRADES]
    for w in words:
        x = w["x0"]
        for i, (a, b) in enumerate(BANDAS_GRADE):
            if a <= x < b:
                celulas[i] = (celulas[i] + " " + w["text"]).strip()
                break
    return celulas


def parse_estofados(pdf) -> list[Linha]:
    linhas_out: list[Linha] = []
    produto_atual = ""
    for pno in (1, 2):  # páginas 2 e 3 (0-based)
        page = pdf.pages[pno]
        words = page.extract_words(extra_attrs=["fontname"], use_text_flow=False)
        for linha in agrupar_linhas(words):
            if not linha:
                continue
            prim = linha[0]
            if not CODIGO_RE.match(prim["text"]):
                continue  # não é linha de produto (cabeçalho, descrição, rodapé)
            codigo = prim["text"]
            nome_bold = " ".join(w["text"] for w in linha if is_bold(w) and 90 <= w["x0"] < 252)
            produto = nome_bold or produto_atual
            produto_atual = produto
            config = " ".join(w["text"] for w in linha if 252 <= w["x0"] < 374)
            medidas = " ".join(w["text"] for w in linha if 374 <= w["x0"] < 470)
            precos_words = [w for w in linha if w["x0"] >= 470]
            celulas = _valor_por_banda(precos_words)
            for grade, texto in zip(GRADES, celulas):
                if texto == "":
                    linhas_out.append(Linha(
                        pagina=pno + 1, secao="Estofados", codigo=codigo, produto=produto,
                        variacao=f"{config} · {grade}".strip(" ·"), medidas_cm=medidas,
                        preco_rs=None, preco_texto="", status=STATUS_INDISPONIVEL,
                        origem="texto_digital", confianca=1.0,
                        observacao="coluna vazia no documento"))
                    continue
                valor, status, flag = parse_preco(texto)
                linhas_out.append(Linha(
                    pagina=pno + 1, secao="Estofados", codigo=codigo, produto=produto,
                    variacao=f"{config} · {grade}".strip(" ·"), medidas_cm=medidas,
                    preco_rs=valor, preco_texto=texto, status=status,
                    origem="texto_digital", confianca=1.0, observacao=flag))
    return linhas_out


# ----------------------------------------------------------------------------
# Parser B — Mesas, cadeiras e aparadores (página 4): duas colunas, linha pontilhada
# ----------------------------------------------------------------------------

LEADER_RE = re.compile(r"^[.·]{2,}$")
SECAO_MESAS = "Mesas, cadeiras e aparadores"


def _tokens_preco(words):
    """Dos tokens após o rótulo, devolve lista de (texto, bold) que são preço/estado."""
    out = []
    buffer_sob = []
    for w in words:
        t = w["text"]
        if t == "R$" or LEADER_RE.match(t):
            continue
        if sem_acento(t) in ("sob", "consulta"):
            buffer_sob.append(t)
            continue
        if re.search(r"\d", t) or t in ("—", "-", "–"):
            out.append((t, is_bold(w)))
    if buffer_sob:
        out.append(("sob consulta", False))
    return out


def parse_mesas(pdf):
    page = pdf.pages[3]  # página 4
    words = page.extract_words(extra_attrs=["fontname"], use_text_flow=False)
    corpo = [w for w in words if 100 <= w["top"] < 505]
    bloco_corr = [w for w in words if 505 <= w["top"] < 575]

    linhas_out: list[Linha] = []
    for lado in ("esq", "dir"):
        col = [w for w in corpo if (w["x0"] < 300 if lado == "esq" else w["x0"] >= 300)]
        produto = ""
        codigo = ""
        medidas = ""
        for linha in agrupar_linhas(col):
            txt = " ".join(w["text"] for w in linha)
            m_cod = re.match(r"^([A-Z]{2,4}-\d{2,3})\b", txt)
            todas_bold = bool(linha) and all(is_bold(w) for w in linha)
            tem_leader = any(LEADER_RE.match(w["text"]) for w in linha)
            tem_rs = any(w["text"] == "R$" for w in linha)
            # linha de código (negrito, começa com código): "BAS-180 · 180 × 90 × 76 cm"
            if todas_bold and m_cod:
                codigo = m_cod.group(1)
                mm = MEDIDA_RE.search(txt)
                medidas = mm.group(0) if mm else txt.split("·", 1)[-1].strip()
                continue
            # cabeçalho de produto (negrito, sem código): "Mesa de jantar Basalto"
            if todas_bold and not m_cod:
                produto, codigo, medidas = txt, "", ""
                continue
            # linha de opção: só vale se tiver pontilhado ou "R$" (descarta nota de rodapé)
            if not (tem_leader or tem_rs):
                continue
            # separa rótulo do preço no primeiro pontilhado/"R$": evita pegar o
            # dígito de "Grade 1" dentro do rótulo como se fosse valor
            idx = next((k for k, w in enumerate(linha)
                        if LEADER_RE.match(w["text"]) or w["text"] == "R$"), None)
            rotulo_words = linha[:idx] if idx is not None else linha
            preco_words = linha[idx:] if idx is not None else []
            rotulo = " ".join(w["text"] for w in rotulo_words).rstrip("*").strip()
            precos = _tokens_preco(preco_words)
            if not rotulo or not precos:
                continue
            promo = len(precos) >= 2 and any(b for _, b in precos)
            if promo:
                vigente = next((t for t, b in precos if b), precos[-1][0])
                cheio = next((t for t, b in precos if not b), None)
                valor, _st, flag = parse_preco(vigente)
                obs = "preço promocional vigente"
                if cheio:
                    obs += f"; preço cheio {cheio}"
                if flag:
                    obs += f"; {flag}"
                ln = Linha(pagina=4, secao=SECAO_MESAS, codigo=codigo, produto=produto,
                           variacao=rotulo, medidas_cm=medidas, preco_rs=valor,
                           preco_texto=vigente, status=STATUS_REVISAR, origem="texto_digital",
                           confianca=1.0, observacao=obs)
            else:
                texto_preco = precos[0][0]
                valor, status, flag = parse_preco(texto_preco)
                ln = Linha(pagina=4, secao=SECAO_MESAS, codigo=codigo, produto=produto,
                           variacao=rotulo, medidas_cm=medidas, preco_rs=valor,
                           preco_texto=texto_preco, status=status, origem="texto_digital",
                           confianca=1.0, observacao=flag)
            linhas_out.append(ln)

    erratas = parse_erratas(bloco_corr)
    return linhas_out, erratas


def parse_erratas(words):
    """Lê o bloco 'Correções desta edição' e devolve uma lista de correções.

    Cada correção: {codigo, atributo, valor_novo, texto}. Quando há código +
    atributo + preço, o valor é aplicado sobre a linha correspondente.
    """
    txt = " ".join(w["text"] for w in sorted(words, key=lambda w: (round(w["top"], 1), w["x0"])))
    txt = txt.replace("(cid:127)", "•")
    itens = [p.strip() for p in txt.split("•") if p.strip() and "Correções" not in p]
    corr = []
    for it in itens:
        m_cod = re.search(r"\(([A-Z]{2,4}-\d{2,3})\)", it)
        if not m_cod:
            continue
        codigo = m_cod.group(1)
        atributo = None
        valor = None
        m_val = re.search(r"R\$\s*([\d.]+,\d{2})", it)
        if m_val:
            v, _, _ = parse_preco(m_val.group(1))
            valor = v
            m_atr = re.search(r",\s*([A-Za-zçãéêíóôõ ]+?):\s*R\$", it)
            if m_atr:
                atributo = sem_acento(m_atr.group(1).strip())
        corr.append({"codigo": codigo, "atributo": atributo, "valor": valor, "texto": it.strip()})
    return corr


def fmt_brl(v: float) -> str:
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def aplicar_erratas(linhas: list[Linha], erratas) -> None:
    """Aplica a errata de forma dirigida: uma correção de valor só mexe na
    variação citada (ex.: CAM-01 couro), e um aviso só marca as linhas cuja
    variação é mencionada no texto (ex.: QUA-45 Travertino)."""
    for c in erratas:
        rows = [ln for ln in linhas if ln.codigo == c["codigo"]]
        if not rows:
            continue
        if c["valor"] is not None and c["atributo"]:
            alvos = [ln for ln in rows if sem_acento(c["atributo"]) in sem_acento(ln.variacao)]
            for ln in alvos:
                antigo = ln.preco_texto
                ln.preco_rs = c["valor"]
                ln.preco_texto = fmt_brl(c["valor"])
                ln.status = STATUS_REVISAR
                ln.add_obs(f"corrigido pela errata (pág. 4): valor impresso era {antigo}")
        else:
            txt = sem_acento(c["texto"])

            def termo(ln):
                return sem_acento(ln.variacao.split("·")[0].split(",")[0].strip())

            alvos = [ln for ln in rows if termo(ln) and termo(ln) in txt] or rows
            for ln in alvos:
                ln.add_obs(f"errata pág. 4: {c['texto']}")
                if ln.status == STATUS_OK:
                    ln.status = STATUS_REVISAR


# ----------------------------------------------------------------------------
# Parser C — Lançamentos 2027 (página 5): PÁGINA ESCANEADA → OCR
# ----------------------------------------------------------------------------

def _ocr_pagina5(pdf_path):
    import fitz
    from rapidocr_onnxruntime import RapidOCR
    doc = fitz.open(pdf_path)
    pix = doc[4].get_pixmap(dpi=300)
    img_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_render", "pagina5.png")
    os.makedirs(os.path.dirname(img_path), exist_ok=True)
    pix.save(img_path)
    engine = RapidOCR()
    result, _ = engine(img_path)
    itens = []
    for box, text, score in (result or []):
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        itens.append({"text": text, "cx": sum(xs) / 4, "cy": sum(ys) / 4,
                      "x0": min(xs), "score": float(score)})
    return itens


def _linhas_ocr(itens, tol=25):
    itens = sorted(itens, key=lambda i: (round(i["cy"]), i["cx"]))
    linhas, atual, base = [], [], None
    for it in itens:
        if base is None or abs(it["cy"] - base) <= tol:
            atual.append(it)
            base = it["cy"] if base is None else base
        else:
            linhas.append(sorted(atual, key=lambda i: i["cx"]))
            atual, base = [it], it["cy"]
    if atual:
        linhas.append(sorted(atual, key=lambda i: i["cx"]))
    return linhas


NOMES_GRADE = {"grade1": "Grade 1", "grade2": "Grade 2", "grade3": "Grade 3",
               "grade4": "Grade 4", "couro": "Couro"}


def _eh_preco(texto: str) -> bool:
    return bool(re.search(r"\d\.\d{3}", texto) or re.search(r"\d,\d{2}", texto))


def parse_lancamentos(pdf_path):
    itens = _ocr_pagina5(pdf_path)
    linhas = _linhas_ocr(itens)
    saida: list[Linha] = []

    # cabeçalho de grades → centros de coluna por x
    col_centros = {}
    for ln in linhas:
        tl_join = sem_acento(" ".join(i["text"] for i in ln)).replace(" ", "")
        if "grade1" in tl_join and "couro" in tl_join:
            for i in ln:
                tl = sem_acento(i["text"]).replace(" ", "")
                for g in NOMES_GRADE:
                    if g in tl:
                        col_centros[g] = i["cx"]
            break

    def achar_codigo(perto_cy, prefixo=None):
        for i in itens:
            s = i["text"].strip()
            if CODIGO_RE.match(s) and abs(i["cy"] - perto_cy) < 130:
                if prefixo is None or s.startswith(prefixo):
                    return s
        return ""

    # Tabela 1 (grades)
    if col_centros:
        for ln in linhas:
            txt = " ".join(i["text"] for i in ln).replace("�", "×")
            med = MEDIDA_RE.search(txt)
            valores = [i for i in ln if _eh_preco(i["text"])]
            if med and len(valores) >= 2:
                nome = " ".join(i["text"] for i in ln
                                if not re.search(r"\d", i["text"])).strip()
                # OCR às vezes cola palavras: reinsere espaço em camelCase (sem inventar texto)
                nome = re.sub(r"(?<=[a-zç])(?=[A-Z])", " ", nome)
                cy = ln[0]["cy"]
                codigo = achar_codigo(cy, prefixo="JUC") or achar_codigo(cy)
                mapa = {}
                for v in valores:
                    g = min(col_centros, key=lambda k: abs(col_centros[k] - v["cx"]))
                    mapa[g] = v
                for gk, gnome in NOMES_GRADE.items():
                    if gk not in col_centros:
                        continue
                    if gk in mapa:
                        v = mapa[gk]
                        valor, status, flag = parse_preco(v["text"])
                        obs = "extraído por OCR de página escaneada — conferir"
                        if flag:
                            obs = flag + "; " + obs
                        saida.append(Linha(
                            pagina=5, secao="Lançamentos 2027", codigo=codigo, produto=nome,
                            variacao=gnome, medidas_cm=med.group(0), preco_rs=valor,
                            preco_texto=v["text"],
                            status=STATUS_REVISAR if status == STATUS_OK else status,
                            origem="ocr_scan", confianca=round(v["score"], 2), observacao=obs))
                    else:
                        saida.append(Linha(
                            pagina=5, secao="Lançamentos 2027", codigo=codigo, produto=nome,
                            variacao=gnome, medidas_cm=med.group(0), preco_rs=None,
                            preco_texto="", status=STATUS_INDISPONIVEL, origem="ocr_scan",
                            confianca=0.0,
                            observacao="coluna sem valor no OCR (possível '—') — conferir"))
                break

    # Tabela 2 (acabamento + preço)
    nome2, med2 = "", ""
    for i in itens:
        if "calcario" in sem_acento(i["text"]):
            nome2 = i["text"]
            mesma = " ".join(x["text"] for x in itens if abs(x["cy"] - i["cy"]) < 20).replace("�", "×")
            mm = MEDIDA_RE.search(mesma)
            med2 = mm.group(0) if mm else ""
    cod2 = next((i["text"].strip() for i in itens if i["text"].strip().startswith("CAL")), "")
    for ln in linhas:
        for i in ln:
            if sem_acento(i["text"]) in ("freijo", "travertino"):
                precos = [x for x in ln if _eh_preco(x["text"])]
                if precos:
                    v = precos[0]
                    valor, status, flag = parse_preco(v["text"])
                    obs = "extraído por OCR de página escaneada — conferir"
                    if flag:
                        obs = flag + "; " + obs
                    saida.append(Linha(
                        pagina=5, secao="Lançamentos 2027", codigo=cod2,
                        produto=nome2 or "Mesa de centro Calcário", variacao=i["text"],
                        medidas_cm=med2, preco_rs=valor, preco_texto=v["text"],
                        status=STATUS_REVISAR if status == STATUS_OK else status,
                        origem="ocr_scan", confianca=round(v["score"], 2), observacao=obs))
    return saida


# ----------------------------------------------------------------------------
# Verificações pós-extração
# ----------------------------------------------------------------------------

def detectar_outliers(linhas: list[Linha]) -> None:
    """Dentro de cada código, a sequência de grades deve crescer. Um valor que é
    mínimo local (menor que o vizinho da esquerda E da direita) é marcado."""
    por_codigo: dict[str, list[Linha]] = {}
    for ln in linhas:
        if ln.secao == "Estofados" and ln.preco_rs is not None:
            por_codigo.setdefault(ln.codigo, []).append(ln)
    for grupo in por_codigo.values():
        grupo = sorted(
            grupo,
            key=lambda l: GRADES.index(l.variacao.split("·")[-1].strip())
            if l.variacao.split("·")[-1].strip() in GRADES else 99)
        vals = [g.preco_rs for g in grupo]
        for i in range(1, len(vals) - 1):
            v, esq, direita = vals[i], vals[i - 1], vals[i + 1]
            if v is None or esq is None or direita is None:
                continue
            if v < esq and v < direita and v < 0.6 * min(esq, direita):
                grupo[i].status = STATUS_REVISAR
                grupo[i].add_obs(
                    f"valor fora do padrão crescente das grades "
                    f"(vizinhos {esq:.0f} e {direita:.0f}) — possível erro de digitação")


# ----------------------------------------------------------------------------
# Saída: CSV + XLSX
# ----------------------------------------------------------------------------

COLUNAS = ["pagina", "secao", "codigo", "produto", "variacao", "medidas_cm",
           "preco_rs", "preco_texto", "status", "origem", "confianca", "observacao"]

CABECALHO_PT = {
    "pagina": "Página", "secao": "Seção", "codigo": "Código", "produto": "Produto",
    "variacao": "Variação", "medidas_cm": "Medidas (cm)", "preco_rs": "Preço (R$)",
    "preco_texto": "Preço (texto original)", "status": "Status",
    "origem": "Origem", "confianca": "Confiança", "observacao": "Observação",
}


def gravar_csv(linhas: list[Linha], caminho: str) -> None:
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow([CABECALHO_PT[c] for c in COLUNAS])
        for ln in linhas:
            d = asdict(ln)
            preco = "" if d["preco_rs"] is None else f"{d['preco_rs']:.2f}".replace(".", ",")
            w.writerow([d["pagina"], d["secao"], d["codigo"], d["produto"], d["variacao"],
                        d["medidas_cm"], preco, d["preco_texto"], d["status"], d["origem"],
                        d["confianca"], d["observacao"]])


def gravar_xlsx(linhas: list[Linha], caminho: str, meta: dict) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Preços"
    verde = "1F4D3F"
    header_fill = PatternFill("solid", fgColor=verde)
    header_font = Font(color="FFFFFF", bold=True)
    fills = {
        STATUS_REVISAR: PatternFill("solid", fgColor="FFF3CD"),
        STATUS_INDISPONIVEL: PatternFill("solid", fgColor="F0F0F0"),
        STATUS_SOB_CONSULTA: PatternFill("solid", fgColor="E2ECF7"),
    }
    thin = Side(style="thin", color="DDDDDD")
    borda = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.append([CABECALHO_PT[c] for c in COLUNAS])
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(vertical="center")
    for ln in linhas:
        d = asdict(ln)
        ws.append([d["pagina"], d["secao"], d["codigo"], d["produto"], d["variacao"],
                   d["medidas_cm"], d["preco_rs"], d["preco_texto"], d["status"],
                   d["origem"], d["confianca"], d["observacao"]])
        r = ws.max_row
        fill = fills.get(ln.status)
        for c in range(1, len(COLUNAS) + 1):
            cel = ws.cell(row=r, column=c)
            cel.border = borda
            if fill:
                cel.fill = fill
        if ln.preco_rs is not None:
            ws.cell(row=r, column=COLUNAS.index("preco_rs") + 1).number_format = u'#,##0.00'

    for i, w in enumerate([8, 28, 10, 20, 26, 16, 12, 18, 14, 14, 10, 52], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUNAS))}{ws.max_row}"

    wc = wb.create_sheet("Conferência")
    wc.append(["Itens marcados para conferência humana (status = revisar)"])
    wc["A1"].font = Font(bold=True, size=12)
    wc.append([])
    wc.append([CABECALHO_PT[c] for c in ("codigo", "produto", "variacao", "preco_rs",
                                          "preco_texto", "origem", "observacao")])
    for cell in wc[3]:
        cell.fill = header_fill
        cell.font = header_font
    for ln in linhas:
        if ln.status == STATUS_REVISAR:
            wc.append([ln.codigo, ln.produto, ln.variacao, ln.preco_rs, ln.preco_texto,
                       ln.origem, ln.observacao])
            wc.cell(row=wc.max_row, column=4).number_format = u'#,##0.00'
    for i, w in enumerate([10, 22, 26, 12, 18, 14, 60], start=1):
        wc.column_dimensions[get_column_letter(i)].width = w
    wc.freeze_panes = "A4"

    wl = wb.create_sheet("Leia-me")
    linhas_leiame = [
        ("Planilha gerada automaticamente pelo protótipo extrair_precos.py", True),
        (f"PDF de origem: {meta['pdf']}", False),
        (f"Gerado em: {meta['data']}", False),
        ("", False),
        ("Como ler o status:", True),
        ("ok — valor numérico limpo, sem anomalia detectada.", False),
        ("revisar — precisa de conferência humana (ver Observação e a aba Conferência).", False),
        ("indisponivel — a variação não é ofertada (— no documento).", False),
        ("sob_consulta — preço sob consulta no documento.", False),
        ("", False),
        ("Origem:", True),
        ("texto_digital — páginas 2 a 4, texto nativo do PDF (extração exata).", False),
        ("ocr_scan — página 5, imagem escaneada lida por OCR (confiança < 100%, sempre revisar).", False),
        ("", False),
        ("Resumo:", True),
        (f"Total de linhas: {meta['total']}", False),
        (f"OK: {meta['ok']}  |  Revisar: {meta['revisar']}  |  "
         f"Indisponível: {meta['indisponivel']}  |  Sob consulta: {meta['sob_consulta']}", False),
        (f"Linhas vindas de OCR (página escaneada): {meta['ocr']}", False),
    ]
    for texto, negrito in linhas_leiame:
        wl.append([texto])
        if negrito:
            wl.cell(row=wl.max_row, column=1).font = Font(bold=True)
    wl.column_dimensions["A"].width = 100

    wb.save(caminho)


# ----------------------------------------------------------------------------
# Orquestração
# ----------------------------------------------------------------------------

def main():
    base = os.path.dirname(os.path.abspath(__file__))
    pdf_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        base, "..", "Tabela_de_Precos_Exemplo.pdf")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(base, "..", "saida")
    pdf_path = os.path.abspath(pdf_path)
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)

    print(f"[1/5] Abrindo PDF: {pdf_path}")
    with pdfplumber.open(pdf_path) as pdf:
        print("[2/5] Lendo paginas 2-3 (estofados, texto digital)...")
        linhas = parse_estofados(pdf)
        print(f"      {len(linhas)} linhas de estofados.")
        print("[3/5] Lendo pagina 4 (mesas/cadeiras/aparadores + erratas)...")
        mesas, erratas = parse_mesas(pdf)
        linhas += mesas
        print(f"      {len(mesas)} linhas de mesas; {len(erratas)} correcoes na errata.")

    print("[4/5] Lendo pagina 5 (ESCANEADA) via OCR...")
    lancamentos = parse_lancamentos(pdf_path)
    linhas += lancamentos
    print(f"      {len(lancamentos)} linhas de lancamentos (OCR).")

    aplicar_erratas(linhas, erratas)
    detectar_outliers(linhas)

    def conta(s):
        return sum(1 for l in linhas if l.status == s)
    meta = {
        "pdf": os.path.basename(pdf_path), "data": date.today().isoformat(),
        "total": len(linhas), "ok": conta(STATUS_OK), "revisar": conta(STATUS_REVISAR),
        "indisponivel": conta(STATUS_INDISPONIVEL), "sob_consulta": conta(STATUS_SOB_CONSULTA),
        "ocr": sum(1 for l in linhas if l.origem == "ocr_scan"),
    }

    csv_path = os.path.join(out_dir, "tabela_precos.csv")
    xlsx_path = os.path.join(out_dir, "tabela_precos.xlsx")
    gravar_csv(linhas, csv_path)
    gravar_xlsx(linhas, xlsx_path, meta)

    print("[5/5] Pronto.")
    print(f"      CSV:  {csv_path}")
    print(f"      XLSX: {xlsx_path}")
    print(f"      Total {meta['total']} | ok {meta['ok']} | revisar {meta['revisar']} | "
          f"indisponivel {meta['indisponivel']} | sob consulta {meta['sob_consulta']} | OCR {meta['ocr']}")


if __name__ == "__main__":
    main()
