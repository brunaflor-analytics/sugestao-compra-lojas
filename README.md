# Planejamento de Compras e Indicadores de Estoque

Parte pública do sistema de suprimentos que eu construí para uma rede de
lojas. O sistema completo calcula, loja a loja e SKU a SKU, quanto
comprar a partir de estoque, trânsito, pedidos pendentes e demanda
projetada — separando a compra do giro regular da compra promocional —
e acompanha ruptura, cobertura e estoque parado.

> **O que esta versão mostra e o que ela não mostra:** a arquitetura, a
> ingestão e normalização dos dados, os indicadores descritivos e o
> contrato (entradas, saídas e status) do motor de compra estão aqui e
> rodam com dados sintéticos. **A regra de negócio completa da sugestão
> de compra e do saneamento/transferência fica fora do repositório por
> confidencialidade operacional** — as funções existem como interface
> documentada e levantam `NotImplementedError`. Não é código quebrado:
> é o limite que eu escolhi entre mostrar como eu construo e expor como
> a operação decide.

> **Privacidade:** este repositório não contém nenhum dado real de
> empresa, loja, fornecedor, produto ou preço. A demonstração usa dados
> 100% sintéticos.

## O problema

Comprar para uma rede de lojas não é olhar o estoque e repor o que
acabou. Para cada item eu preciso cruzar posição atual, demanda
projetada com a parcela promocional separada — comprar para uma
promoção é uma decisão diferente de comprar para o giro normal — e
códigos de produto que mudam ao longo do tempo. Do outro lado, item
parado numa loja enquanto falta em outra e ruptura que já aconteceu.

Em planilha, esse cruzamento é manual, lento e difícil de auditar. Eu
transformei as regras em código testável, com os parâmetros fora do
código.

## O que está neste repositório

1. **Contrato do motor de compra** (`planejamento.py`) — a estrutura de
   entrada por loja x SKU (posição, demanda regular e promocional por
   período), o vocabulário de status (Ruptura, Comprar, Excesso, OK,
   Sem demanda) e a consolidação de estoque/trânsito/pendente pelo SKU
   vigente: sem o de-para de códigos, o estoque do código antigo some
   do cálculo e a compra sai duplicada. A fórmula da quantidade
   sugerida é a parte confidencial.
2. **Indicadores descritivos** (`indicadores.py`):
   - ruptura em valor e % da receita, separando a causa considerada
     interna (configurável) das demais, por loja, classe ou outro
     agrupamento;
   - cobertura em dias, com e sem trânsito, só sobre itens com demanda
     diária prevista — sem demanda, "dias de cobertura" distorce a
     média — e capital em estoque por curva ABC;
   - saneamento de estoque parado e sugestão de transferência entre
     lojas como interface documentada, sem os critérios.
3. **Ingestão e histórico** (`ingestao.py`, `normalizacao.py`):
   - lê o CSV de saldo do jeito que a fonte exporta: linhas de título
     antes do cabeçalho, número no formato brasileiro (`1.234,56`),
     SKU com ponto de milhar e zeros à esquerda, loja embutida numa
     coluna de quebra;
   - grava uma foto do saldo por período em SQLite: rodar de novo no
     mesmo período substitui a foto (idempotente), período novo só
     acrescenta e arquivo vazio nunca apaga o histórico.

## Arquitetura

```
src/suprimentos/
├── config.py        # configuração externa (JSON) e segredos só por ambiente
├── normalizacao.py  # SKU, número brasileiro, período, curva ABC
├── planejamento.py  # contrato do motor de compra + consolidação por SKU
├── indicadores.py   # ruptura e cobertura; saneamento como interface
├── ingestao.py      # leitura do saldo e histórico por período em SQLite
└── cli.py           # interface de linha de comando
simulacao/           # dados sintéticos + execução de ponta a ponta
tests/               # testes do que esta versão contém
exemplos_saida/      # saídas geradas pela simulação (fictícias)
config.example.json  # configuração fictícia de demonstração
```

Decisões de privacidade e segurança:

- Nenhuma loja, marca, fornecedor, caminho ou credencial embutidos no
  código: configuração operacional vem de um JSON local não versionado
  e segredos vêm somente de variáveis de ambiente.
- O `.gitignore` bloqueia configuração local, bancos, planilhas, CSVs e
  documentos — só as saídas fictícias de exemplo são versionáveis.
- As regras ficam em módulos puros, sem depender de tela, autenticação
  ou coleta externa, para poderem ser testadas isoladamente.

## Como rodar a simulação

```bash
pip install -r requirements.txt
python simulacao/executar_simulacao.py
python -m unittest discover -s tests -v
```

A simulação gera indicadores de ruptura e cobertura e uma posição
consolidada pelo SKU vigente, tudo com dados inventados. As saídas
ficam em `exemplos_saida/`, marcadas como sintéticas.

## Uso com dados reais (local)

1. Copie `config.example.json` para `config.json` e ajuste as lojas
   válidas. Esse arquivo fica só na sua máquina.
2. Para registrar a foto de saldo de um período:

```bash
PYTHONPATH=src python -m suprimentos.cli saldo \
    --db dados/saldo.db --csv saldo.csv --periodo 2026-15 \
    --config config.json
```

## Limitações

- Esta é a versão pública parcial. Além da regra de compra e do
  saneamento, o portal web completo — telas, autenticação, perfis de
  acesso, coleta automatizada das fontes e os painéis internos — não
  faz parte deste repositório.
- A qualidade da sugestão no sistema completo depende da projeção de
  demanda que alimenta o cálculo; o motor não projeta demanda por si só.
