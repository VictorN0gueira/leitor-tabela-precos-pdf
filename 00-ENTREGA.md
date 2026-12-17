# Índice do projeto

O que é cada arquivo do projeto. Visão geral: `README.md`.

| Conteúdo | Arquivo |
|---|---|
| A planilha gerada pelo protótipo (Excel ou CSV), sem ajuste manual | `saida/tabela_precos.xlsx` (ou `saida/tabela_precos.csv`) |
| Material da apresentação | `03-apresentacao.md` |
| Link do código ou do fluxo | pasta `codigo/` (protótipo) e `n8n/` (versão em automação); ver nota abaixo |
| Resumo das ferramentas usadas | `04-ferramentas.md` |

Material de apoio, caso queiram ler o raciocínio completo:

- `01-discovery.md` — quem eu entrevistaria e o que mediria
- `02-desenho-da-solucao.md` — onde entra a IA e onde entra a conferência humana
- `codigo/README.md` — como o protótipo funciona por dentro e como rodar
- `n8n/README.md` — o mesmo processo como fluxo n8n (importar, configurar, testar)

## Sobre o "link do código"

O código está na pasta `codigo/`. Para virar um link, o caminho mais limpo é subir num
repositório público (GitHub). Como alternativa, dá para
compactar a pasta `codigo/` e anexar, ou subir num Drive e compartilhar o link.

## Para gerar a planilha de novo (reprodutível, sem ajuste manual)

```bash
cd codigo
pip install -r requirements.txt
python extrair_precos.py
```

Saída em `saida/tabela_precos.xlsx` e `saida/tabela_precos.csv`.

## Resumo do resultado

104 preços lidos do PDF de exemplo, sem ajuste manual. 90 saíram limpos (`ok`) e 14 foram
sinalizados para conferência (10 para revisar, 2 indisponíveis, 2 sob consulta). Todas as
armadilhas do PDF foram tratadas: o preço fora da curva, a errata que corrige um valor
impresso, o "sob consulta", o "—", o valor sem centavos e o preço em promoção.
