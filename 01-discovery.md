# Discovery do processo

Antes de automatizar, preciso entender o processo como ele é hoje, com número. Dá para
construir um protótipo só com o PDF de exemplo, mas decidir *se* e *como* colocar isso em
produção depende de ouvir quem vive o processo e de medir o tamanho real da dor. O risco
que eu mais quero evitar é automatizar um caminho torto e torná-lo mais rápido.

## Quem eu entrevistaria, e o que quero de cada um

**Quem digita os preços hoje.** É a pessoa mais importante da conversa. Quero ver, ao
vivo, uma tabela chegar e ser lançada: de onde vem o arquivo, quanto tempo leva, onde ela
trava, o que ela faz quando um preço parece estranho, quais fornecedores dão mais
trabalho. É aqui que moram os detalhes que nenhum documento conta.

**Quem usa o preço depois** (comprador, vendedor, quem monta pedido). Quero saber o que
acontece quando um preço entra errado: o pedido sai errado? O cliente percebe? Perde
margem? Isso me diz o custo real de um erro, que é o que justifica (ou não) o projeto.

**Gestor de compras ou de suprimentos.** Dono das regras de negócio. No próprio exemplo já
aparecem várias: IPI por fora, frete cotado à parte, desconto para pagamento à vista,
grades de tecido, preço do tecido do cliente com acréscimo. Quero mapear essas regras e
entender a prioridade entre fornecedores (volume, criticidade).

**Quem cuida dos sistemas (TI/ERP).** Onde o preço precisa chegar no fim? Qual formato o
ERP aceita (planilha de importação, API)? Existe cadastro de produto para casar com os
códigos do fornecedor? A resposta define o formato da saída e o ponto de integração.

**Um ou dois fornecedores, se der.** Muitas vezes o PDF é a impressão de uma planilha ou de
um sistema que eles têm por trás. Se um fornecedor conseguir mandar a planilha (ou um
acesso), o problema some para aquele caso. Vale perguntar antes de investir em leitura.

## O que eu mediria

A meta é sair do discovery com um baseline, não com uma impressão. Como quase nada disso
costuma estar instrumentado, eu levanto na mão: cronometro de 5 a 10 tabelas reais e puxo
o histórico de correções dos últimos meses.

| O que medir | Por que importa | Como levantar |
|---|---|---|
| Volume: PDFs por mês, itens por PDF, nº de fornecedores, nº de formatos distintos | Dimensiona o problema e o ganho possível | Contar os arquivos dos últimos 3 meses |
| Tempo por tabela (digitação + conferência) e total no mês | É o custo atual em horas | Cronometrar algumas tabelas reais |
| Taxa de erro de digitação hoje | Mostra o problema de qualidade, não só de tempo | Amostra conferida + histórico de correções |
| Custo de um preço errado | Transforma erro em dinheiro (pedido errado, margem) | Conversa com quem usa o preço |
| Quantos formatos existem e com que frequência mudam | Define o esforço de leitura e o quanto a IA é necessária | Classificar a amostra de fornecedores |
| Quantos são escaneados x digitais | Decide onde precisa de OCR | Olhar a amostra (o exemplo já tem um scan) |
| Retrabalho: quantas vezes o preço é conferido/corrigido depois | Mede o custo escondido | Perguntar e observar |

## O que o discovery entrega

Saio com quatro coisas: o mapa do processo atual (as-is), uma lista de fornecedores por
formato, o baseline de tempo e de erro, e os pontos onde mais dói. Com isso eu consigo
responder o que de fato interessa antes de escrever qualquer linha para produção: vale a
pena automatizar (tem volume e custo que paguem o esforço?), por onde começar (o
fornecedor de maior volume costuma ser o melhor piloto) e qual é a meta realista de tempo
e de erro para a primeira fase.
