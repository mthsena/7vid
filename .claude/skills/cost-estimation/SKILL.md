---
name: cost-estimation
description: Monta a cotação real item a item e protege o teto de gastos aprovado.
---
# cost-estimation

Use `plan` para listar os recursos pagos e o hash de cada operação. Prepare os nós e obtenha as estimativas reais pelo protocolo em `engine/docs/provider.md`; registre a leitura de cada nó e a evidência da estimativa em `quote.items`. Estime processamento, Claude, armazenamento e formatos extras sem duplicar aquisições. Mostre ao usuário o roteiro, preço e teto calculados por `budget`; a cotação é previsão, e o custo real é o que `settle` registra. As regras financeiras, revisões e gates estão em `safety-cost.md` e `production.md`; não replique suas fórmulas ou parâmetros aqui.
