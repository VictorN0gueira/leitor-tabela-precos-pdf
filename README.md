# Leitor de tabela de preços em PDF

Ler tabelas de preços de fornecedor em PDF (cada mês num formato diferente, hoje conferidas e
digitadas à mão) e gerar uma planilha com produto, variação e preço, separando o que a máquina
leu com segurança do que precisa de conferência humana.

O princípio em uma frase: **a máquina extrai tudo e marca o que está duvidoso; a pessoa confere
só o que foi marcado.** Em preço, um valor inventado é pior que um valor faltando, então o
sistema nunca "chuta": quando não tem certeza, ele sinaliza.

## O que tem aqui

Duas implementações do mesmo princípio:

1. **Protótipo em Python** (`codigo/`) — gera a planilha final. Lê o PDF de exemplo e produz
   `saida/tabela_precos.xlsx` e `.csv`, sem nenhum ajuste manual.
2. **Fluxo em n8n** (`n8n/`) — a mesma lógica como automação de processo: formulário de upload
   (ou e-mail), extração, IA só na página escaneada, planilha Google e e-mail de conferência. É a
   versão para rodar o processo de verdade, todo mês.

E a documentação de apoio:

| Arquivo | O que é |
|---|---|
| `00-ENTREGA.md` | Índice do projeto: o que é cada arquivo |
| `01-discovery.md` | Como eu faria o discovery do processo (quem entrevistar, o que medir) |
| `02-desenho-da-solucao.md` | O desenho da solução: onde entra a IA, onde entra a conferência humana |
| `03-apresentacao.md` | Roteiro da apresentação |
| `04-ferramentas.md` | Resumo das ferramentas usadas |

## Estrutura das pastas

```
leitor-tabela-precos-pdf/
├── README.md                          # este arquivo (visão geral)
├── 00-ENTREGA.md                      # índice do projeto
├── 01-discovery.md
├── 02-desenho-da-solucao.md
├── 03-apresentacao.md
├── 04-ferramentas.md
├── Tabela_de_Precos_Exemplo.pdf       # PDF de exemplo (entrada)
├── codigo/
│   ├── extrair_precos.py              # o protótipo
│   ├── requirements.txt              # dependências (versões fixas)
│   └── README.md                     # como funciona por dentro + como rodar
├── saida/
│   ├── tabela_precos.xlsx            # planilha gerada (resultado)
│   └── tabela_precos.csv
└── n8n/
    ├── workflow-precos.json          # fluxo para importar no n8n
    └── README.md                     # como importar, configurar e testar
```

## Rodar o protótipo (gera a planilha)

```bash
cd codigo
pip install -r requirements.txt
python extrair_precos.py
```

Saída em `saida/tabela_precos.xlsx` (três abas: Preços, Conferência, Leia-me) e `.csv`. Como
funciona por dentro: `codigo/README.md`.

## A planilha de saída

Uma linha por preço. Na planilha do protótipo as colunas vêm com nomes legíveis: Página, Seção,
Código, Produto, Variação, Medidas (cm), Preço (R$), Preço (texto original), Status, Origem,
Confiança, Observação. No fluxo n8n os mesmos campos saem com nomes técnicos (`pagina`, `secao`,
`codigo`, ...) mais `lote` (data + arquivo da rodada), para casar com os cabeçalhos da planilha
Google.

`status` é a coluna que decide o que vai para conferência:

| status | significado |
|---|---|
| `ok` | número limpo, sem anomalia |
| `revisar` | precisa de olho humano (a coluna `observacao` diz o porquê) |
| `indisponivel` | variação não vendida (`—` no documento) |
| `sob_consulta` | preço sob consulta |

A coluna `origem` separa o que veio do texto nativo (`texto_digital`) do que veio do scan
(`ocr_scan`, sempre conferir).

## Resultado no PDF de exemplo

104 preços lidos, sem ajuste manual: 90 `ok` e 14 sinalizados (10 `revisar`, 2 `indisponivel`, 2
`sob_consulta`). Todas as armadilhas plantadas no PDF foram tratadas: o preço fora da curva, a
errata que corrige um valor impresso, o `sob consulta`, o `—`, o valor sem centavos e o preço em
promoção.

## Usar a automação (n8n)

O fluxo n8n é opcional e mostra o mesmo processo rodando como automação. Como importar, configurar
as credenciais (Google Sheets, OpenAI, SMTP) e testar pelo formulário está em `n8n/README.md`.
