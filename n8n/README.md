# Workflow n8n: tabela de preços do fornecedor (PDF) para planilha com conferência

Versão "automação de processo" do protótipo `../codigo/extrair_precos.py`. Mesmo princípio do
`../02-desenho-da-solucao.md`: a máquina extrai e sinaliza, a pessoa confere só o que foi
sinalizado.

Arquivo para importar: `workflow-precos.json`

## O que o fluxo faz

![Fluxo completo no editor do n8n](fluxo.png)

O canvas acima é o fluxo já montado. O mesmo caminho em texto:

```
Formulário (upload)  ─┐
E-mail com PDF (IMAP) ─┴▶ Padroniza PDF ▶ Parâmetros ▶ Extrai texto por página ▶ Classifica páginas ▶ Página escaneada?
                                                                                                   │sim                │não
                                                                         Prepara chamada de visão  │          Parser determinístico
                                                                         IA de visão (OpenAI)      │          (regras, sem IA)
                                                                         Lê resposta da IA ────────┴──▶ Junta ◀────────┘
                                                                                                          │
                                                                                          Valida e carimba status
                                                                                            │                 │
                                                                           Grava aba "Preços" (tudo)    Status = revisar?
                                                                                                         sim │        │ não
                                                                                  Grava aba "Conferência"    │        Segue direto
                                                                                  Monta e-mail ▶ Avisa quem confere
```

| Etapa | Quem faz | Onde no canvas |
|---|---|---|
| Classificar página (digital x escaneada) | Regra | Classifica páginas, Página escaneada? |
| Ler página digital | Regra determinística | Parser determinístico (texto digital) |
| Ler página escaneada | IA de visão | Prepara chamada de visão, IA de visão, Lê resposta da IA |
| Anomalias e status | Regra | Valida e carimba status |
| Conferir os itens `revisar` | Pessoa | aba Conferência + e-mail |

Regras aplicadas na validação: preço fora da curva na linha de grades (ex. 1.389,00 entre
12.950 e 15.210), errata que corrige valor impresso (CAM-01 couro 7.490 para 7.940,00), `—` e
"sob consulta", valor sem centavos (2.350), separador decimal suspeito (5.640.00), promoção com
validade, linha repetida, confiança baixa e todo valor vindo de página escaneada. Nenhum caso
some em silêncio: o que o parser ou a IA não entende vira uma linha `revisar`.

Esquema de saída (uma linha por preço): `codigo, produto, variacao, medidas_cm, preco_rs,
preco_texto, status, origem, confianca, observacao`, mais `lote` (data + arquivo), `pagina` e
`secao`. `status`: `ok | revisar | indisponivel | sob_consulta`. `origem`: `texto_digital |
ocr_scan`.

## Credenciais que precisam ser configuradas

Nada de segredo vai no JSON, e as credenciais vêm **vazias** de propósito: ao importar, cada nó
da tabela abaixo pede que você selecione a sua. Nenhuma credencial fica no arquivo.

| Credencial | Nós | Para quê |
|---|---|---|
| Google Sheets OAuth2 | Grava aba Preços (tudo), Grava aba Conferência (só revisar) | escrever a planilha |
| SMTP | Avisa quem confere (e-mail) | avisar a pessoa que confere |
| OpenAI (API key) | IA de visão: lê página escaneada | ler a página escaneada |
| IMAP (opcional) | E-mail com PDF (IMAP, desativado) | só se quiser receber o PDF por e-mail |

Se a credencial da OpenAI faltar, ou a chamada falhar (saldo, modelo, resposta fora do formato),
o nó de IA não derruba o fluxo: a página escaneada vira uma linha `revisar` pedindo leitura
manual.
Atenção: o caminho da IA envia o PDF do fornecedor para a OpenAI. Se a tabela for confidencial,
avalie antes de ligar.

## Modelo e leitura do PDF (OpenAI)

- Endpoint: `POST https://api.openai.com/v1/chat/completions`, credencial do tipo OpenAI.
- Modelo padrão: `gpt-4o-mini` (aceita PDF e imagem, barato). Troque em **Parâmetros**, campo
  `modelo_visao`, por qualquer modelo OpenAI com visão que a sua conta acesse.
- O PDF segue inteiro como content part `file` (data URL base64) e a instrução pede só as páginas
  escaneadas. Não é preciso renderizar imagem no n8n.
- O corpo da requisição é montado no nó "Prepara chamada de visão"; a resposta é lida em "Lê
  resposta da IA" (`choices[0].message.content`).

## Configurar a planilha Google

O fluxo grava numa planilha Google com duas abas. Monte assim:

1. Crie uma planilha nova. Renomeie a primeira aba para **`Preços`** e crie uma segunda, **`Conferência`**.
2. Na **linha 1** de cada aba, cole os cabeçalhos exatamente (o nó grava por nome de coluna, no modo "Map Automatically"):
   - **Preços**: `lote, pagina, secao, codigo, produto, variacao, medidas_cm, preco_rs, preco_texto, status, origem, confianca, observacao`
   - **Conferência**: os mesmos, mais `decisao, valor_conferido` (preenchidos pela pessoa ao conferir)
3. Pegue o **ID** da planilha: na URL `https://docs.google.com/spreadsheets/d/<ID>/edit`, é o trecho entre `/d/` e `/edit`.
4. A conta Google da credencial do n8n precisa ter acesso **Editor** à planilha. Se a planilha foi criada por outra conta, compartilhe com a do n8n como Editor.

## Como importar e testar

1. No n8n: Workflows, Import from File, escolha `workflow-precos.json`.
2. Configure a planilha Google (seção acima) e deixe o ID à mão.
3. Abra o nó **Parâmetros** e preencha `planilha_id` (vem como `COLE_AQUI_O_ID_DA_PLANILHA_GOOGLE`),
   `destinatario_conferencia` e `remetente_email`. Confirme `modelo_visao`.
4. Selecione as credenciais nos nós marcados (tabela acima). No nó "IA de visão", escolha a sua
   credencial OpenAI.
5. Clique em "Execute workflow" para armar; o gatilho do formulário abre a página de upload.
   Envie o `../Tabela_de_Precos_Exemplo.pdf`.
   A URL `form-test` só aceita um envio por vez que você clica em "Execute workflow". Para usar o
   formulário quando quiser, publique o workflow e use a URL de produção (`/form/...`).
6. Confira: aba Preços com todas as linhas; aba Conferência só com `revisar`; um e-mail com a
   lista. O nó "Valida e carimba status" mostra o resultado linha a linha no canvas.
   No PDF de exemplo: 97 linhas lidas pelas regras (págs. 2 a 4) e as da pág. 5 lidas pela IA;
   nenhuma linha da pág. 5 sai como `ok` (valor lido vira `revisar`, traço vira `indisponivel`
   com aviso).
7. Para ativar de verdade: publique o workflow e, se for usar e-mail, ative o nó IMAP.

Não há nó de Error Trigger no arquivo. Em produção, aponte um workflow de erro (Settings, Error
Workflow) para ser avisado se Sheets, SMTP ou o PDF falharem.

## O que foi testado, e o que não foi

Rodado ao vivo numa instância n8n (gatilho do formulário, com o PDF de exemplo): as páginas 2 a
4 foram extraídas pelas regras e o nó "Valida e carimba status" devolveu as linhas com produto,
variação, medidas, preço e status. O caminho digital, que é o grosso da tabela, funciona ponta a
ponta.

Também verificado fora do n8n, executando o código dos nós Code como estão no JSON:
- Páginas 2 a 4 comparadas uma a uma com a saída do protótipo Python (preço, status, produto,
  medidas): 0 divergências.
- Entradas sujas (24 grupos de teste): página vazia, texto não-texto, CRLF, linha de preço sem
  código, 4 valores em vez de 5, `2350`, `9870,5`, `5.64.00`, `0,00`, resposta da IA com erro
  HTTP, texto livre, JSON cortado, array vazio, campos nulos, errata sem código ou sem linha,
  linha duplicada, HTML no e-mail. Nenhum caso some em silêncio.

Falta confirmar:
- A leitura real da página 5 pela OpenAI depende de o `modelo_visao` ser um id que a sua conta
  acessa. Se não for, a pág. 5 degrada para `revisar` (comportamento esperado, não erro).
- Planilha e SMTP precisam das credenciais da sua conta selecionadas. Se a conta Google da
  credencial do n8n for diferente da dona da planilha, compartilhe a planilha com ela como
  Editor.

## Limitações conhecidas

- O parser de regras é o adaptador deste layout de fornecedor (grade em 5 colunas, lista
  pontilhada, errata em "•"). Layout novo precisa de outro parser ou de mandar as páginas para a
  IA (`forcar_visao_paginas`).
- Em promoção, o texto do PDF não diz qual valor é o vigente (o protótipo lia negrito e riscado).
  Aqui assume-se o menor dos dois e o item sempre vai para conferência.
- Em linha de grade com produto novo e configuração na mesma linha (ex. ARO-01, SEI-01), produto
  e variação são separados pelas duas primeiras palavras. Nos exemplos bate com o protótipo; está
  marcado na `observacao` com confiança 0,95.
- Página escaneada com um rodapé digital grande pode ser classificada como digital: use
  `forcar_visao_paginas`.
- A `confianca` da IA é o que o próprio modelo declara, não uma medida independente. Por isso todo
  valor de página escaneada vai para conferência de qualquer jeito.
- Cada execução acrescenta linhas nas abas (a coluna `lote` identifica a rodada). Não há
  deduplicação entre execuções.
- Falta, em relação ao desenho: comparar com a tabela do mês anterior e aprender com a correção
  da pessoa. Uma alternativa híbrida que chama o protótipo Python está descrita no desenho, mas
  não está neste fluxo.
