# Protótipo — leitura de tabela de preços em PDF

Lê a tabela de preços de exemplo (PDF) e gera uma planilha com produto, variação e
preço, sem nenhum ajuste manual. A planilha sai em `.xlsx` e `.csv`.

A ideia que guia o código é simples: a máquina extrai tudo e marca o que está
duvidoso; a pessoa confere só o que foi marcado. Preço errado custa caro, então o
programa nunca "chuta" um valor. Quando não tem certeza, ele avisa.

## Como rodar

```bash
pip install -r requirements.txt
python extrair_precos.py
```

Sem argumentos, ele lê o `Tabela_de_Precos_Exemplo.pdf` que está na pasta de
cima e grava em `../saida/`. Dá para apontar outro arquivo:

```bash
python extrair_precos.py caminho/para/outro.pdf pasta/de/saida
```

Saída:

- `saida/tabela_precos.xlsx` — três abas: Preços (tudo), Conferência (só o que precisa de
  olho humano) e Leia-me (legenda e resumo).
- `saida/tabela_precos.csv` — mesma tabela, separador `;`, UTF-8 com BOM (abre direto no
  Excel em português).

## O que o PDF tem de difícil

O arquivo de exemplo não é um formato só. Ele junta três de propósito, mais algumas
armadilhas que são exatamente o que aparece numa tabela de fornecedor de verdade:

| Página | Formato | O que complica |
|---|---|---|
| 2 e 3 | Tabela em grade (texto digital) | O nome do produto só aparece na primeira linha de cada família; o preço vem por grade de tecido, em 5 colunas |
| 4 | Duas colunas, lista com linha pontilhada | O texto vem embaralhado entre as colunas; preço promocional riscado ao lado do novo; medida que é altura de assento, não L×P×A |
| 5 | Página escaneada (imagem, sem texto) | Precisa de OCR; o OCR não "vê" o traço de indisponível e às vezes troca vírgula por ponto |

Armadilhas plantadas no meio dos dados, todas tratadas:

- um preço fora da curva (`1.389,00` onde o padrão era perto de `13.000,00`);
- uma errata no fim da página 4 que corrige um valor impresso errado (CAM-01 couro);
- `sob consulta` e `—` no lugar de número;
- um valor sem centavos (`2.350`);
- um preço em promoção com data de validade.

## Como funciona, por dentro

O código separa a leitura por tipo de página, porque cada uma pede uma técnica
diferente:

1. Páginas 2–3 (digital). Agrupa as palavras em linhas pela posição vertical e distribui
   os preços nas 5 colunas de grade pela posição horizontal. Assim um `—` numa coluna não
   empurra os valores das outras. O nome do produto vem do texto em negrito e é repetido
   para as linhas de baixo da mesma família.

2. Página 4 (duas colunas). Divide a página ao meio e lê cada coluna de cima para baixo,
   guiando por um pequeno estado interno: título do produto, depois código e medida,
   depois as opções. O preço promocional é reconhecido porque o valor vigente está em
   negrito e o antigo (riscado) não.

3. Página 5 (escaneada). Renderiza a página em imagem e passa no OCR. Cada valor é
   encaixado na coluna certa pela posição, e tudo que vem daí é marcado para conferência,
   porque OCR em preço não é confiável o bastante para entrar sozinho.

Depois da leitura, o programa roda duas conferências automáticas:

- Errata. Lê o bloco "Correções desta edição" e aplica a correção na linha certa (troca o
  couro da CAM-01 para `7.940,00` e anota que o valor impresso estava errado).
- Valor fora do padrão. Nas grades, o preço deve crescer. Um valor que é menor que os dois
  vizinhos ao mesmo tempo é marcado como possível erro de digitação.

## A coluna `status` é o coração da planilha

| status | o que significa |
|---|---|
| `ok` | número limpo, sem anomalia |
| `revisar` | precisa de conferência humana (a coluna Observação diz o porquê) |
| `indisponivel` | a variação não é vendida (`—` no documento) |
| `sob_consulta` | preço sob consulta |

A coluna `origem` separa o que veio do texto nativo (`texto_digital`, extração exata) do
que veio do scan (`ocr_scan`, sempre conferir).

## Por que leitura por regra, e não um modelo lendo o preço

Num protótipo de preço, um valor inventado é pior que um valor faltando. Por isso, onde o
PDF é digital, a leitura é por regra e posição: exata, reproduzível e sem custo. O OCR
entra só na página escaneada. O modelo de visão/LLM para normalizar formatos
desconhecidos aparece no desenho de produção (`02-desenho-da-solucao.md`), sempre com a
conferência na frente de qualquer valor de baixa confiança.
