# 7VID — Brand & Design System

> **Branding da plataforma 7VID**, para a identidade visual, landing page, aplicação web e materiais digitais do próprio 7VID. **Não é o branding das produções:** a identidade de cada canal fica em `production/<canal>/brandings/` (regras em `production.md`) e nada deste documento — nome, logotipo, paleta, tipografia, slogan ou tom — entra nos vídeos, capas, legendas ou kits de publicação dos canais.

**Versão:** 1.0.0 · **Idioma:** pt-BR · **Status:** identidade verbal definida; direção visual e tokens propostos para validação.

## 1. Identidade da marca

| Elemento | Definição |
|---|---|
| Nome comercial | Seven Vid |
| Marca visual | **7VID** |
| Nome em código | `7vid` |
| Descriptor | AI VIDEO PRODUCTION |
| Slogan | 7 motivos. infinitas possibilidades. |
| Promessa comercial | Nunca foi tão fácil criar vídeos. |
| Domínios candidatos | `7vid.ai` e `7vid.studio` (decisão pendente) |
| Segmento | Produção audiovisual com inteligência artificial |
| Valores | Simplicidade, inteligência e qualidade |

O 7VID transforma ideias em vídeos completos, personalizados e prontos para utilização. A tecnologia de produção é proprietária; a experiência comercial deve esconder a complexidade operacional sem esconder custos, escolhas ou estado da produção.

**Princípio de produto:** o usuário define o que deseja; o 7VID define como produzir.

**Importante:** a identidade visual do 7VID pertence à plataforma, não aos vídeos produzidos para os canais. Não inserir logotipo, marca d'água, vinheta ou paleta do 7VID nas entregas; a marca que aparece num vídeo é sempre a do canal (`production/<canal>/brandings/`). A personalização das legendas e a direção artística do vídeo são independentes da marca.

## 2. Posicionamento e personalidade

- Tecnológico, criativo, confiável, cinematográfico e acessível.
- Visualmente premium sem parecer luxuoso ou inacessível.
- Comunicação direta, simples e orientada ao resultado.
- Evitar excesso de jargão, efeitos decorativos e promessas de qualidade ou prazo não verificadas.
- Priorizar a criação, não a exposição dos modelos de IA ou da infraestrutura.

### Identidade verbal internacional

| Locale | Descriptor | Slogan | Promessa |
|---|---|---|---|
| `pt-BR` | AI VIDEO PRODUCTION | 7 motivos. infinitas possibilidades. | Nunca foi tão fácil criar vídeos. |
| `en-US` | AI VIDEO PRODUCTION | 7 reasons. infinite possibilities. | Creating videos has never been easier. |
| `es-ES` | AI VIDEO PRODUCTION | 7 razones. infinitas posibilidades. | Crear vídeos nunca ha sido tan fácil. |

Preservar a letra minúscula após o primeiro ponto no slogan como escolha estilística. Em textos correntes, usar 7VID; Seven Vid pode ser usado por extenso quando necessário. O slogan anterior em inglês, “You imagine. We create.”, não é a assinatura principal atual.

## 3. Logotipo — direção criativa

```text
7VID
AI VIDEO PRODUCTION

7 motivos. infinitas possibilidades.
Nunca foi tão fácil criar vídeos.
```

- Wordmark em caixa alta: `7` em roxo elétrico e `VID` em branco no fundo escuro.
- Tipografia geométrica, forte, compacta e legível; ponto de partida: Space Grotesk Bold.
- Explorar o número 7 como símbolo independente, eventualmente com referência sutil ao movimento ou ao play, sem prejudicar sua leitura.
- Descriptor menor, em caixa alta e com espaçamento de letras moderado.
- Evitar gradientes obrigatórios, 3D, sombras pesadas e símbolos genéricos de robôs.
- Versões necessárias: wordmark horizontal, assinatura com descriptor, símbolo isolado, monocromática clara e escura.
- Proposta de área de proteção: 25% da altura do wordmark em todos os lados. Tamanho mínimo inicial: símbolo 24 px, wordmark 80 px, assinatura com descriptor 160 px; revisar após desenho final.
- Não distorcer, inclinar, recolorir arbitrariamente ou inserir elementos dentro do símbolo.

O logotipo vetorial definitivo ainda não foi desenhado. Essas orientações não substituem um arquivo SVG oficial nem testes de legibilidade.

## 4. Paleta cromática

Tema escuro prioritário, com tema claro opcional futuro. Roxo é a cor de ação e reconhecimento; superfícies neutras valorizam as prévias de vídeo.

| Token | Hex | Uso |
|---|---|---|
| `brand.primary` | `#8B5CF6` | Número 7, detalhes de marca |
| `brand.primaryStrong` | `#7C3AED` | Botão primário com texto branco |
| `brand.primaryHover` | `#6D28D9` | Hover do botão primário |
| `brand.accent` | `#A78BFA` | Links, foco e destaques em tema escuro |
| `bg.canvas` | `#09090B` | Fundo principal |
| `bg.surface` | `#18181B` | Cards, painéis |
| `bg.elevated` | `#27272A` | Superfícies elevadas e menus |
| `border.default` | `#3F3F46` | Divisores e bordas decorativas |
| `border.control` | `#71717A` | Contornos funcionais de controles |
| `text.primary` | `#FFFFFF` | Títulos e conteúdo principal |
| `text.secondary` | `#D4D4D8` | Corpo de texto secundário |
| `text.muted` | `#A1A1AA` | Metadados e explicações |
| `status.success` | `#4ADE80` | Concluído, aprovado |
| `status.warning` | `#FBBF24` | Atenção, orçamento próximo do limite |
| `status.error` | `#F87171` | Falhas e ações bloqueadas |
| `status.info` | `#60A5FA` | Informação operacional |

Não usar branco sobre `#8B5CF6` para texto pequeno sem conferir contraste. Usar `#7C3AED` nos CTAs com texto branco e `#A78BFA` para texto roxo sobre fundos escuros. Estados precisam de texto ou ícone além da cor. Validar contraste de todos os pares finais conforme WCAG 2.2 AA (4,5:1 para texto comum, 3:1 para texto grande e indicadores funcionais pertinentes).

## 5. Tipografia

| Família | Uso | Pesos |
|---|---|---|
| Space Grotesk | Marca, títulos, números de destaque | 500, 600, 700 |
| Inter | Interface, formulários, textos e tabelas | 400, 500, 600, 700 |
| Monospace do sistema | IDs, logs e informações técnicas opcionais | 400, 500 |

| Token | Tamanho / entrelinha | Peso |
|---|---|---|
| `display` | 56 / 64 px | 700 |
| `h1` | 40 / 48 px | 700 |
| `h2` | 32 / 40 px | 600 |
| `h3` | 24 / 32 px | 600 |
| `h4` | 20 / 28 px | 600 |
| `body` | 16 / 24 px | 400 |
| `body-sm` | 14 / 20 px | 400 |
| `caption` | 12 / 16 px | 400 |
| `label` | 14 / 20 px | 500 |

Em telas pequenas, reduzir display para 36/44 e h1 para 30/38. Usar números tabulares em créditos, preços, duração e progresso. Garantir suporte a acentos e caracteres dos três idiomas.

## 6. Layout e geometria

- Grid base de 4 unidades (ver unidade de medida na seção 10); escala de espaçamento: 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96.
- Raios: 6 px (pequeno), 8 px (controles), 12 px (cards), 16 px (painéis), 24 px (hero), 999 px (pill).
- Ícones lineares de traço consistente (por exemplo, a família Lucide, disponível para várias plataformas), nos tamanhos 16/20/24. Evitar misturar famílias sem necessidade.
- Layout responsivo mobile-first; breakpoints propostos: 640, 768, 1024, 1280, 1536 px.
- Conteúdo de marketing com largura máxima de 1200 px; formulários de criação com largura confortável de 720–880 px.
- Dashboard desktop com navegação lateral compacta; no celular, menu recolhível. Priorizar a tarefa atual.
- Alvos interativos de preferência com pelo menos 44 × 44 px.
- Animações de interface discretas: 120–200 ms para feedback; 200–300 ms para abertura de painéis. Respeitar a preferência do sistema operacional por movimento reduzido (desativar ou suavizar animações não essenciais).

## 7. Componentes fundamentais

| Componente | Padrão |
|---|---|
| Botão primário | Roxo forte, texto branco; uma ação principal por contexto |
| Botão secundário | Superfície neutra com borda |
| Botão destrutivo | Vermelho, confirmação quando irreversível |
| Campo de texto | Label persistente, ajuda breve, erro específico |
| Seletor | Opções curadas e recomendação contextual |
| Card | Superfície neutra, borda discreta, espaçamento consistente |
| Seleção visual | Miniatura ou amostra, título, descrição curta e estado selecionado |
| Player de voz | Play/pause real, duração, progresso, nome e características |
| Player de vídeo | Controles acessíveis, proporção correta, fullscreen |
| Stepper | Etapa atual, concluídas, pendentes, bloqueadas |
| Indicador de custo | Total estimado, limite autorizado e alterações relevantes |
| Modal de aprovação | Resumo do que será autorizado, custo e ação explícita |
| Toast | Feedback breve; erros importantes também permanecem na tela |
| Estado vazio | Explicação e próxima ação concreta |
| Loading | Skeleton para conteúdo; progresso real quando mensurável |

Todos os componentes devem prever, quando aplicáveis, os estados: padrão, ponteiro sobre o elemento, foco visível (teclado ou controle), pressionado, desativado, carregando e erro. Não simular progresso ou reprodução de áudio indisponível.

## 8. Experiência de criação

Telas propostas para a futura plataforma; não são as sete etapas de produção, que ficam em `.claude/CLAUDE.md`. A versão atual opera via Claude.

1. **Briefing:** uma única tela; obrigatórios só tema, público e finalidade. Os demais campos (idioma, duração, resolução, proporção, estilo, modo visual, voz, efeitos sonoros, música, legenda, formatos, capa e texto da capa) aparecem marcados como opcionais, com o valor padrão visível, e assumem esse padrão se não forem preenchidos. Até 3 imagens de referência (produto, pessoa, estilo ou local).
2. **Personalização:** ajustes recomendados pela IA (estilo, voz com amostra real, legenda, sons e música), sempre editáveis; sem voz escolhida, a IA sugere a que melhor combina.
3. **Planejamento:** conceito, roteiro, estrutura de cenas e orçamento estimado.
4. **Aprovação inicial:** usuário aprova roteiro e limite de gastos antes das gerações pagas.
5. **Storyboard:** revisão de imagens e aprovação explícita antes da animação ou finalização visual.
6. **Produção:** acompanhar geração, montagem, legendagem, revisão e eventuais bloqueios.
7. **Entrega:** prévia final e download do vídeo, thumbnail e legenda nos formatos escolhidos.

Mostrar configurações avançadas apenas sob demanda. Não pedir informações já fornecidas. Modelos de IA são definidos pela plataforma; o cliente não precisa selecionar modelos técnicos. Não reduzir qualidade nem ampliar orçamento sem autorização.

### Opções essenciais

O frontend deverá ler as opções e padrões do schema `engine/configs/brief.json` (tipos comuns em `common.json`), aplicando apenas os controles pertinentes ao briefing. Não manter uma lista paralela de valores técnicos neste guia.

## 9. Landing page — direção de conteúdo

### Hero

```text
7VID
AI VIDEO PRODUCTION

7 motivos. infinitas possibilidades.
Nunca foi tão fácil criar vídeos.

Transforme sua ideia em um vídeo completo, com narração,
imagens, animações, edição e legendas.
```

CTA principal sugerido: **Criar meu vídeo**. CTA secundário: **Como funciona**.

### Sete motivos

1. Comece apenas com uma ideia.
2. Receba uma produção completa.
3. Economize tempo de criação.
4. Tenha controle sobre o orçamento.
5. Personalize vozes, estilo e legendas.
6. Produza diferentes formatos de vídeo.
7. Receba arquivos prontos para utilização.

Estrutura sugerida: hero, demonstrações reais, como funciona, sete motivos, personalização, formatos de entrega, preços ou orçamento, perguntas frequentes e CTA final. Não anunciar resultados, métricas, clientes ou funcionalidades ainda não validadas.

## 10. Design tokens

Tokens são as decisões de design com nome próprio. São a única fonte de verdade: cada stack (web, iOS, Android, desktop, ferramenta de design) apenas os traduz para o seu formato, sem criar valores novos nem espalhar valores soltos pelos componentes. As cores estão na seção 4 e a tipografia na seção 5; esta tabela completa o restante.

| Token | Valor | Uso |
|---|---|---|
| `theme.default` | escuro | Tema inicial da plataforma (tema claro futuro) |
| `focus.ring` | `#A78BFA`, 2 unidades de espessura | Indicador de foco por teclado ou controle |
| `font.heading` | Space Grotesk → Inter → fonte sem serifa do sistema | Títulos e marca |
| `font.body` | Inter → fonte sem serifa do sistema | Interface e textos |
| `font.mono` | Monoespaçada do sistema | IDs, logs, dados técnicos |
| `radius.sm` / `radius.md` / `radius.lg` / `radius.xl` / `radius.2xl` / `radius.pill` | 6 / 8 / 12 / 16 / 24 / 999 | Ver seção 6 |
| `space.unit` | 4 | Base da escala de espaçamento (seção 6) |
| `duration.fast` / `duration.normal` / `duration.slow` | 120 / 200 / 300 ms | Feedback, transições, abertura de painéis |

**Unidade de medida:** todos os tamanhos deste documento estão em unidades de referência de densidade 1x — equivalem a px na web, pt no iOS e dp no Android.

**Formato de distribuição:** quando os tokens forem exportados (pasta `tokens/`, seção 12), usar um arquivo de dados neutro (por exemplo JSON) com os mesmos nomes desta tabela e da seção 4, convertido automaticamente para cada stack.

## 11. Acessibilidade e internacionalização

- Meta: WCAG 2.2 AA; testar contraste, teclado, foco visível, leitores de tela e zoom.
- Labels, mensagens de erro, atalhos e controles de mídia acessíveis.
- Não depender apenas de cor, som ou movimento para comunicar estados.
- Separar idioma da interface do idioma de produção; a interface inicial e seus locales ainda precisam de decisão de produto.
- Localizar textos, números, valores monetários e formatos de data; evitar strings concatenadas que dificultem tradução.
- Não truncar informações críticas em espanhol ou português quando a tradução for maior que o inglês.
- Permitir download de legendas mesmo quando o usuário escolhe vídeo sem legenda queimada.

## 12. Organização futura dos ativos

```text
branding/            (ativos da plataforma 7VID, na raiz do repositório; não confundir com brandings/ dos canais)
├── logos/
│   ├── wordmark-dark.svg
│   ├── wordmark-light.svg
│   ├── signature.svg
│   └── symbol.svg
├── tokens/
│   └── tokens.json
├── icons/
├── imagery/
└── guidelines/
    └── usage.md
```

Árvore proposta, não arquivos já existentes; este guia fica em `.claude/rules/7vid-brand.md`. Criar favicon, ícone de aplicação, SVGs oficiais e templates sociais após aprovação do símbolo. Verificar licenças de fontes, ícones e imagens antes da distribuição.

## 13. Decisões e pendências

**Definido na conversa:** marca 7VID, nome Seven Vid, descriptor, slogan atual, promessa comercial, domínios candidatos, três idiomas de produção, ausência da marca 7VID nos vídeos (a identidade nos vídeos é a do canal), simplicidade e qualidade como prioridades.

**Direção visual proposta:** roxo elétrico `#8B5CF6`, fundo `#09090B`, branco e cinzas; Space Grotesk para títulos e Inter para interface; dark-first, ícones lineares, geometria, tokens e padrões de componentes. Não tratar essas escolhas como logotipo final aprovado.

**Pendente:** desenho vetorial, escolha do domínio principal, validação de marca registrada, teste de contraste e acessibilidade no frontend, validação das fontes e ícones, identidade do tema claro, telas finais, política comercial de preços e disponibilidade real das funcionalidades.

---

**7VID — AI VIDEO PRODUCTION**  
**7 motivos. infinitas possibilidades.**  
Nunca foi tão fácil criar vídeos.
