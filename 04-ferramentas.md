# Ferramentas usadas

Resumo do que entrou no protótipo e por quê. Tudo roda offline, na própria máquina, sem
enviar dado de preço para nenhum serviço externo.

## Stack

| Ferramenta | Para que serve aqui |
|---|---|
| Python 3.12 | Linguagem do protótipo |
| pdfplumber | Extrai o texto das páginas digitais com a posição (x, y) e a fonte de cada palavra. É o que permite ler por coluna e distinguir o nome do produto (negrito) do preço promocional |
| PyMuPDF (fitz) | Renderiza a página escaneada (página 5) em imagem de alta resolução para o OCR |
| RapidOCR (onnxruntime) | OCR da página escaneada, 100% offline, sem depender de serviço pago ou de internet. Os modelos vêm junto com o pacote |
| openpyxl | Gera o `.xlsx` formatado, com as abas Preços, Conferência e Leia-me, filtro e destaque por status |
| csv (biblioteca padrão) | Gera o `.csv` em UTF-8 com BOM, que abre direto no Excel em português |

## A decisão de projeto que mais importa

No protótipo, eu não usei um modelo de IA para "ler o preço". Foi de propósito. Num dado de
preço, um valor inventado por um modelo é pior que um valor faltando, porque passa
despercebido e vira pedido errado. Então:

- onde o PDF é digital, a leitura é por regra e posição: exata, reproduzível e sem custo;
- o OCR entra só na página escaneada, e todo valor que vem dele é marcado para conferência;
- o modelo de visão/LLM aparece no desenho de produção, para normalizar formatos
  desconhecidos, sempre com a conferência humana na frente de qualquer valor de baixa
  confiança.

## Por que ferramentas abertas e offline

Preço de fornecedor é dado sensível de negócio. Manter tudo local evita mandar essa
informação para fora e mantém o custo por tabela perto de zero. Se mais para frente um
modelo de visão ajudar nos formatos difíceis, ele entra como uma peça a mais, não como
dependência de um serviço para o processo funcionar.

## Como reproduzir

```bash
cd codigo
pip install -r requirements.txt
python extrair_precos.py
```

Gera `saida/tabela_precos.xlsx` e `saida/tabela_precos.csv` a partir do PDF de exemplo.
