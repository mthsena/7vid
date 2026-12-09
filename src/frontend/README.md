# 7Vid Studio (`seven-vid-studio`)

Aplicação web do 7VID: landing page, login Google, painel, criação e acompanhamento de vídeos, projetos e créditos.
Fala com o 7Vid Server (`src/backend`) em `/api`. Interface em pt-BR, en-US e es-ES.

Stack: React 19, TypeScript, Vite, Tailwind 4 + shadcn/ui (Radix), TanStack Query, React Router, i18next, Motion
(animações, respeitando "reduzir movimento" do sistema) e Recharts.

## Rodar

Tudo junto (banco, fila, API, worker e Studio): `docker compose up --build` na raiz → http://localhost:8080.

Só o Studio, em desenvolvimento:

```bash
cd src/frontend
npm install
npm run dev        # http://localhost:5173; /api vai para http://localhost:8000 (VITE_API_PROXY muda)
```

Configuração em `.env.local` (modelo em `.env.example`): `VITE_GOOGLE_CLIENT_ID` (ID OAuth do Google, o mesmo de
`SEVENVID_GOOGLE_CLIENT_IDS` no servidor) e `VITE_DEMO`.

## Ver as telas sem servidor (modo demonstração)

- Em `npm run dev`, a tela de login tem o botão **Entrar no modo demonstração**: o Studio passa a responder com um
  servidor simulado no navegador (`src/lib/demo.ts`), com projetos, vídeos em todos os status, avisos e a produção
  avançando sozinha até os pontos de aprovação. Usa o schema e os modelos reais do motor (`engine/configs`).
- O botão de bússola no canto inferior esquerdo lista todas as telas e liga/desliga a demonstração.
- Fora do `npm run dev`: `VITE_DEMO=toggle` mostra bússola e botão; `VITE_DEMO=true` força a demonstração; vazio
  (produção) esconde os dois. No Docker o padrão é `toggle` (`STUDIO_DEMO` no `.env` da raiz).

## Verificar

```bash
npm run typecheck && npm run lint && npm test && npm run build
```

Os testes conferem que en-US e es-ES têm as mesmas chaves do pt-BR, que todos os modelos de legenda/capa e opções do
brief têm tradução, e renderizam as telas do Studio contra o servidor simulado.

## Organização

- `src/pages/`: uma tela por arquivo (carregadas sob demanda).
- `src/components/`: estrutura (AppShell, fundo, vidro, status) e `ui/` (shadcn).
- `src/lib/`: cliente da API, consultas (TanStack Query), modo demonstração e login Google.
- `src/i18n/`: textos; `pt-BR.ts` é a referência de chaves e o TypeScript obriga os outros idiomas a acompanharem.
- Identidade visual: tokens de `.claude/rules/7vid-brand.md` em `src/index.css` (tema escuro, roxo `#8B5CF6`, Space
  Grotesk e Inter). É a marca da plataforma; nunca entra nos vídeos dos canais.
- O formulário de criação é montado a partir do schema do brief que o servidor entrega (`/api/catalog/brief`): opções e
  padrões vêm do motor, sem lista paralela no frontend.
