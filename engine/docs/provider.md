# Contrato de integração ElevenCreative

Referência única do protocolo MCP. Python não chama o MCP nem autentica seus retornos; Claude executa as ferramentas reais no workspace autorizado. Nomes, opções e limites dos parâmetros nativos foram conferidos em 05/12/2026 com `creative_get_model_schema` no MCP autenticado e ficam em `engine/configs/models.json`. A validação local confere a coerência com esse registro; não substitui a conferência do schema antes de produzir.

## Três camadas

- `brief`: resolução de exportação, proporção, duração final e timeline, garantidas na edição.
- `plan.operations[].parameters`: requisitos de cada geração. As opções de cada modelo (resolução nativa, durações) estão em `models.json` → `native`; `plan` recusa valores fora delas. `core/provider.py` resolve `model`, `model_parameters`, `reference_inputs` e `generation_prompt`, exibidos por `plan` em `effective_operations`.
- `quote.items[].provider_node`: leitura normalizada do nó remoto realmente cotado. Não é a assinatura de uma ferramenta; não envie esse objeto ao MCP.

## Nó por capacidade

| Capacidade | Modelo | `model_parameters` | Porta das referências |
|---|---|---|---|
| reference, image | `flux-3-image` | `aspect_ratio`, `resolution` | `images` |
| thumbnail | `bytedance-seedream-5-pro` | `aspect_ratio`, `resolution` | `images` |
| video | `kling-3-pro` | `aspect_ratio`, `resolution`, `duration_secs` (inteiro), `generate_audio: false` | `start_frame` |
| voice | `eleven_multilingual_v2` | `voice_id` | — |
| music | `eleven_music_v2_5` | `duration_seconds`, `instrumental`, `lyrics_type` (`instrumental` com `instrumental: true`; senão `auto`) | — |
| sfx | `eleven_text_to_sound_v3` | `duration_seconds`, `loop` | — |

- A porta `prompt` recebe exatamente o `generation_prompt` de `plan`: o prompt criativo do recurso ou, na voz, a fala literal. Proporção, duração, áudio e letra vão nos parâmetros nativos, nunca no texto do prompt.
- `language_code` não é enviado: o modelo de voz identifica o idioma pelo texto, como nas gerações já comprovadas, e o catálogo garante voz nativa do idioma. Se um caso real exigir o campo, comprove antes e ajuste `provider.py` e os testes.
- O contrato fixa explicitamente os padrões do fornecedor que mudariam o resultado: `generate_audio` (padrão true no Kling), `instrumental` (padrão false na música) e `generations_count` (padrão 2 na voz e 4 nos demais; aqui sempre 1).
- Demais campos do nó (como `prompt_influence` do sfx ou `negative_prompt` do Kling) ficam no padrão do modelo e são congelados na leitura da cotação.

## Fluxo obrigatório

1. Para cada capacidade usada, consulte `creative_get_model_schema` (e `creative_get_model_guide` para técnica de prompt). Se nomes, opções ou limites divergirem de `models.json`, pare e ajuste `models.json`, `provider.py` e os testes antes de pagar. Não use padrões desconhecidos.
2. Crie um flow por produção com `creative_create_flow`. Adicione cada nó com o modelo fixo e os `model_parameters` efetivos de `plan`; conecte as referências nas portas da tabela. Arquivo local do usuário entra pelo upload do MCP (`creative_create_asset_upload`, envio dos bytes e `creative_finalize_asset_upload`). Não gere mídia para preparar a cotação.
3. Nó dependente (resultado gerado alimentando outra geração): conecte-o já na cotação ao nó de geração do ancestral, como ficará na execução. Enquanto o ancestral não tem resultado, `estimate_only` no dependente devolve a soma da cadeia (ancestrais sem resultado mais o próprio nó), sem gerar nem cobrar. Conferido em 05/12/2026 com `flux-3-image` alimentando `flux-3-image` e `bytedance-seedream-5-pro` (`images`) e `kling-3-pro` (`start_frame`): a soma menos a estimativa do ancestral deu exatamente a do mesmo nó sem conexão, em créditos e em tempo (`test-report.md`). No item do dependente, registre o custo próprio (a soma menos as estimativas dos ancestrais sem resultado, cada um cotado no próprio item) e guarde as respostas na evidência.
4. Leia o nó com `creative_get_flow_node` e monte o `provider_node`: copie `model`, `model_parameters` e `prompt` exatamente como o nó devolve; `connections` vem das portas conectadas (`path` do recurso no plano, `input` da porta, `source_node_id` do nó de origem); `[]` sem conexões. Estime **apenas aquele nó** com `creative_run_flow_nodes`, `estimate_only=true`, `generations_count=1`. Registre em `quote.items` o hash da operação exibido por `plan`, a estimativa, a evidência (resposta real, data e modelo, sem segredos) e a leitura. Nunca copie os valores locais como se fossem leitura remota.
5. Obtenha as aprovações de `production.md`. Antes de executar, releia o mesmo nó, confira as conexões (inclusive a identidade da mídia de referência), reestime e consulte saldo e preço atual; `reserve` precisa aceitar a leitura e o custo. Execute só esse nó com `estimate_only=false` e `generations_count=1`, sem alterar parâmetros ou conexões. Se não houver como garantir que só o nó autorizado será executado, bloqueie. No dependente, cada ancestral precisa ter exatamente uma geração concluída, a admitida no `fetch` (`generations` de `creative_get_flow_node`). Mantenha a conexão cotada: fixar o resultado com `creative_add_flow_asset_node` muda a leitura e exige nova cotação. A reestimativa precisa ser só o custo próprio; se ainda somar um ancestral, a execução o rodaria de novo, com outra mídia e sem aprovação. Nesse caso, bloqueie, mesmo que o valor caiba na contingência.
6. Consulte `creative_get_flow_run_status` até o estado terminal. Do resultado: `generations[].id` é o `--remote-id`, `generations[].price.credits` é o `--credits` cobrado, `media[].url` é a `--url` do `fetch` e, na voz, `media[].words` (`text`, `type`, `start`, `end` em segundos desde o início do áudio) vai em `--words`. Reconcilie com `settle` e admita o arquivo com `fetch`, que já o cataloga. Nunca gere de novo após timeout sem resolver a execução anterior.
7. Execução que o fornecedor confirma como não executada e sem cobrança: `release` com a evidência (e `--remote-id`, se houver) desfaz a reserva e a operação volta a ficar pendente no mesmo orçamento. Execução cobrada, mesmo com falha: `settle` com o valor real; refazer exige nova operação, novo destino e nova cotação.

## Registro normalizado e comandos

Exemplo **sintético** de `quote.items[].provider_node` para um clipe (não é chamada MCP):

```json
{
  "flow_id": "flow-exemplo",
  "node_id": "node-exemplo",
  "schema_evidence": "referência estável da consulta ao schema autenticado",
  "model": "kling-3-pro",
  "model_parameters": {"aspect_ratio": "9:16", "resolution": "1080p", "duration_secs": 5, "generate_audio": false},
  "prompt": "Prompt efetivo exato de plan",
  "connections": [{"path": "assets/images/scene.png", "input": "start_frame", "source_node_id": "node-imagem"}],
  "generations_count": 1
}
```

O motor confere os parâmetros conhecidos (números pelo valor, booleanos e textos exatos), o prompt, as conexões e o modelo, e congela a leitura integral na cotação. A validade dos campos extras e a identidade real das conexões dependem da inspeção autenticada. Use a mesma evidência estável do schema na nova leitura; mudança de configuração ou de nó exige recotação.

```sh
vid.py reserve ID --operation OP --credits 100 \
  --available-credits 1000 --credit-cost-brl 0.001 \
  --provider-node "$(cat /caminho/leitura-atual.json)" --evidence 'estimativa real e data'
vid.py settle ID --operation OP --credits 98 --remote-id ID_REAL
vid.py fetch ID --operation OP --remote-id ID_REAL --url URL_DO_RESULTADO --path assets/audios/fala.mp3 \
  --words "$(cat /caminho/words.json)"
vid.py release ID --operation OP --evidence 'run sem execução nem cobrança, conferido no status'
```

Use o prefixo de execução uv do README. Os créditos acima são exemplos, não tarifas. A reserva recusa saldo ou preço ausentes, divergência dos parâmetros conhecidos, mudança de nó, conexões ou configuração e falta de aprovação. Esta proteção local não é garantia criptográfica do fornecedor: o operador confirma os retornos reais e não chama o MCP fora deste procedimento.

## Validação autenticada pendente

- Reestimativa do dependente depois que o ancestral gerou: deve ser só o custo próprio (passo 5). Confira na primeira produção com encadeamento.
- Primeira geração real de cada capacidade, somente após autorização do custo, comparando a mídia e a cobrança com o previsto.

Não declare a integração validada apenas com os testes locais ou o smoke.
