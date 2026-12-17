# Desenho da solução

## O princípio que organiza tudo

A máquina extrai e sinaliza; a pessoa confere o que foi sinalizado. Preço errado vira
pedido errado e margem perdida, então nada entra no ERP sem passar pelo filtro certo. A
diferença de um bom desenho está em colocar a pessoa no ponto de maior risco, e deixar a
máquina correr sozinha onde o risco é baixo. Não é "IA no lugar da pessoa", é IA fazendo a
parte repetitiva e a pessoa decidindo o que é duvidoso.

## O fluxo, de ponta a ponta

```
PDF chega                                                     Carga no ERP
(e-mail / pasta)                                                   ▲
    │                                                              │
    ▼                                                              │
[1] Classifica o formato ─▶ [2] Extrai ─▶ [3] Valida ─▶ [4] Fila de conferência
    digital? escaneado?        (texto ou   (regras +      (só o que foi marcado)
    conhecido? novo?            OCR / IA)   errata)             │        │
                                                          aprova│        │corrige
                                                                ▼        ▼
                                                        [5] Aprende com a correção
                                                        (vira regra p/ o fornecedor)
```

**1. Classificação.** O arquivo tem texto (digital) ou é imagem (escaneado)? O layout já é
conhecido ou é novo? Essa decisão simples escolhe o caminho de extração e já evita
desperdício.

**2. Extração.** Aqui o caminho se divide, e é aqui que a IA entra de forma seletiva:

- PDF digital de layout conhecido segue por um parser determinístico, como o do protótipo.
  É exato, reproduzível e barato, e não corre o risco de inventar um número.
- PDF escaneado ou de layout novo passa por OCR e por um modelo de visão/LLM que normaliza
  aquele layout desconhecido no mesmo esquema de saída (código, produto, variação, preço).
  A IA entra onde a regra fixa não alcança: justamente o "cada fornecedor num formato".

**3. Validação automática.** Antes de qualquer coisa ir para uma pessoa, um conjunto de
regras passa por tudo: formato do preço, faixa esperada (valor fora da curva), sequência
de grades que deveria crescer, campo faltando, item duplicado, aplicação da errata e, o
mais valioso em produção, a comparação com a tabela do mês anterior (uma variação de preço
grande demais é suspeita e merece um olhar).

**4. Conferência humana.** Só os itens marcados como "revisar" vão para uma pessoa. O resto
segue direto. A primeira rodada de um fornecedor novo tende a ser 100% conferida, de
propósito; conforme a confiança no formato cresce, a fila encolhe.

**5. Aprendizado.** Toda correção que a pessoa faz vira regra ou exemplo para aquele
fornecedor e formato. É o que faz o trabalho humano diminuir com o tempo, em vez de ficar
constante.

## Onde entra a IA e onde entra a pessoa

| Etapa | Quem faz | Por quê |
|---|---|---|
| Classificar o formato do arquivo | IA / regra | Rápido e barato, escolhe o caminho |
| Ler PDF digital conhecido | Regra determinística | Exato e reproduzível; não inventa preço |
| Ler scan ou layout novo | OCR + visão/LLM | É onde a regra fixa não dá conta |
| Detectar anomalia (fora da curva, errata, faltando) | Regra + IA | Encontra o que merece atenção |
| Conferir valor de baixa confiança | Pessoa | O ponto de maior risco é decisão humana |
| Aprovar a carga final | Pessoa | Responsabilidade sobre o que entra no ERP |

O que sempre cai para conferência humana: valor vindo de OCR, valor de um layout novo,
preço fora da curva, valor sem centavos, preço em promoção e qualquer divergência grande
contra o mês anterior.

## Por que não deixar 100% automático

Seria possível tentar automatizar a aprovação inteira. Eu não faria isso, pelo menos não
de início. O custo de um preço errado não é simétrico: um valor a menos no sistema
costuma ser percebido na hora (o item "sumiu"), enquanto um valor errado passa e vira
prejuízo silencioso. Manter a pessoa no ponto duvidoso custa pouco (poucos itens por
tabela) e protege o caro. O corte entre "passa" e "vai para revisão" é um parâmetro de
negócio: dá para começar conservador e afrouxar conforme os dados mostram que o formato é
confiável.

## Como isso escala para muitos fornecedores

A saída é sempre a mesma planilha canônica (código, produto, variação, preço, status). Cada
formato de entrada vira um "adaptador": um fornecedor com layout fixo ganha um parser
próprio; um layout bagunçado ou escaneado é resolvido pela camada de IA. Para quem está no
fim da linha, a tabela chega sempre igual, não importa como o fornecedor mandou.

## O protótipo já mostra isso na prática

A planilha gerada tem a coluna `status` e uma aba `Conferência` separada. É a tradução
direta deste desenho: das 104 linhas lidas do PDF de exemplo, a maioria sai como `ok` e
uma minoria é empurrada para o olho humano, com o motivo escrito ao lado. O protótipo não
é só "leu o PDF"; ele já separa o que a máquina resolve do que a pessoa decide.
