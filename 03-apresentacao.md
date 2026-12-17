# Material de apresentação (20 min)

Roteiro slide a slide. Cada bloco traz o que vai no slide e, abaixo, a fala. Pensado para
caber em 20 minutos com folga para perguntas.

---

## Slide 1 — Capa

- Projeto: automação da leitura de tabelas de preço de fornecedor
- Do PDF do fornecedor à planilha, com conferência humana no ponto de risco
- Data

**Fala:** O problema é concreto: todo mês chegam tabelas de preço em PDF, cada
uma num formato, e hoje alguém confere e digita na mão. Vou mostrar como eu entenderia o
processo, como desenharia a solução e o protótipo que já lê o PDF de exemplo e gera a
planilha.

---

## Slide 2 — O problema em uma frase

- Hoje: PDF chega, a pessoa lê, a pessoa digita, o preço entra no sistema
- Dói em dois lugares: tempo (digitação repetitiva) e erro (preço errado vira pedido errado)

**Fala:** O custo não é só o tempo de digitar. É o erro. Um preço digitado errado passa
despercebido e vira prejuízo lá na frente. Então a solução precisa atacar os dois: liberar
a pessoa da digitação e, ao mesmo tempo, reduzir a chance de um valor errado entrar.

---

## Slide 3 — Discovery: eu não começaria pelo código

- Entrevistar: quem digita hoje, quem usa o preço depois, gestor de compras, TI/ERP, e se der, o fornecedor
- Medir: volume (PDFs/mês, itens, formatos), tempo por tabela, taxa de erro, custo de um erro, quantos são escaneados
- Pergunta-chave: o fornecedor consegue mandar a planilha por trás do PDF?

**Fala:** Antes de automatizar, eu mediria o tamanho da dor, para não acelerar um processo
torto. A conversa mais importante é com quem digita: dá para ver ao vivo onde trava e quais
fornecedores dão mais trabalho. E tem uma pergunta que pode encurtar o projeto inteiro: às
vezes o PDF é a impressão de uma planilha que o fornecedor já tem.

---

## Slide 4 — O PDF de exemplo não é "um" formato

Mostrar o PDF na tela e apontar:

- Páginas 2–3: tabela em grade, preço por grade de tecido
- Página 4: duas colunas, lista com linha pontilhada
- Página 5: página escaneada (imagem, sem texto), precisa de OCR
- Armadilhas: um preço fora da curva (1.389,00), uma errata que corrige um valor impresso, "sob consulta", "—", um valor sem centavos (2.350), um preço em promoção

**Fala:** Esse é o ponto que mais me interessou. O exemplo foi montado como uma tabela real:
três formatos no mesmo arquivo e várias pegadinhas no meio dos dados. Qualquer solução que
funcione só na página bonitinha não serve. Essas armadilhas são o desafio de verdade.

---

## Slide 5 — Como o protótipo lê cada parte

- Páginas digitais: lê por posição (linha e coluna), encaixa cada preço na grade certa
- Página 4: separa as duas colunas e segue produto, código, opções; reconhece o preço promocional pelo negrito
- Página 5: renderiza em imagem e passa no OCR, encaixando cada valor na coluna pela posição

**Fala:** Cada página pede uma técnica. O truque que uso em todas é a posição: assim um
traço de "indisponível" numa coluna não bagunça as outras. E na página escaneada, o OCR
lê, mas eu trato tudo que vem dele como "a conferir", porque OCR em preço não é confiável o
bastante para entrar sozinho.

---

## Slide 6 — A planilha de saída

Mostrar a planilha (abas Preços e Conferência) e os números:

- 104 preços lidos do PDF, sem ajuste manual
- 90 saíram como `ok`
- 14 sinalizados: 10 para revisar, 2 indisponíveis, 2 sob consulta
- Aba Conferência: só o que precisa de olho humano, com o motivo ao lado

**Fala:** O resultado é uma planilha com produto, variação e preço. Mas o que eu faço
questão de mostrar é a coluna de status e a aba Conferência. Das 104 linhas, a máquina
resolveu a maioria e separou um punhado para a pessoa, cada um com o porquê escrito. É isso
que transforma "li o PDF" em "entreguei algo confiável".

---

## Slide 7 — Onde entra a IA e onde entra a pessoa

- IA/regra: classificar o formato, ler o digital, OCR + visão no scan e no layout novo, achar anomalia
- Pessoa: conferir o que foi marcado e aprovar a carga
- Corte entre "passa" e "revisar" é um parâmetro de negócio: começa conservador e afrouxa com os dados

**Fala:** O desenho coloca a pessoa no ponto de maior risco, não em tudo. A IA faz a parte
repetitiva e aponta o duvidoso; a pessoa decide o duvidoso. Como o custo de um preço errado
é maior que o de um faltando, eu começo conservador e vou soltando conforme os números
mostram que dá para confiar no formato.

---

## Slide 8 — Da primeira rodada à escala

- Cada fornecedor/formato vira um "adaptador"; a saída é sempre a mesma planilha canônica
- Fornecedor novo: primeira rodada 100% conferida; depois a fila encolhe
- Cada correção humana vira regra para o próximo mês

**Fala:** Para escalar com muitos fornecedores, a saída é sempre igual e cada formato de
entrada é um adaptador. O trabalho humano não fica constante: ele diminui, porque toda
correção ensina o sistema sobre aquele fornecedor.

---

## Slide 9 — Implantação por fases

1. Piloto num fornecedor de alto volume (mede o ganho real)
2. Conferência assistida (a pessoa revisa o que o sistema marcou, ganha confiança)
3. Expande para mais formatos e integra a saída no ERP
4. Afrouxa o corte com base nos dados; acompanha erro e tempo

**Fala:** Eu não ligaria tudo de uma vez. Começo num fornecedor, com a pessoa revisando, e
só expando quando os números do piloto confirmarem o ganho. É assim que o projeto ganha
confiança em vez de virar uma caixa-preta.

---

## Slide 10 — Resultado esperado e riscos

- Ganho: menos tempo de digitação e menos preço errado no sistema
- Risco principal: confiar demais no automático; mitigo com a conferência na frente do valor duvidoso
- Risco de formato novo: cai para 100% de revisão até ganhar confiança

**Fala:** O ganho é tempo e qualidade ao mesmo tempo. O maior risco é o excesso de
confiança no automático, e o próprio desenho já cuida disso, mantendo a pessoa no ponto
certo. Nada que o sistema não entende bem entra sozinho.

---

## Slide 11 — Ferramentas

- Python 3.12
- pdfplumber (texto + posição), PyMuPDF (render), RapidOCR offline (scan), openpyxl (Excel)
- Decisão: leitura por regra no digital (não inventa preço); OCR só no scan; visão/LLM no desenho de produção para formatos desconhecidos

**Fala:** Usei ferramentas abertas e tudo roda offline, sem mandar dado de preço para fora.
A decisão de projeto mais importante foi não usar um modelo de IA para "ler o preço" no
protótipo: num dado de preço, um valor inventado é pior que um faltando.

---

## Slide 12 — Fechamento

- Protótipo roda com um comando e gera a planilha do PDF de exemplo
- O desenho separa o que a máquina resolve do que a pessoa decide
- Perguntas

**Fala:** Em resumo: o protótipo já lê o exemplo e entrega a planilha, e o desenho mostra
onde a IA ajuda e onde a pessoa decide. Fico à disposição para as perguntas.
