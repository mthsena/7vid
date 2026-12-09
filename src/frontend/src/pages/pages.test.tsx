import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { applyLocale } from "@/i18n";
import { AppShell } from "@/components/AppShell";
import { enterDemo } from "@/lib/demo-mode";
import CreateVideo from "./CreateVideo";
import Credits from "./Credits";
import Dashboard from "./Dashboard";
import Projects from "./Projects";
import Videos from "./Videos";

// Telas do Studio contra o servidor simulado (lib/demo.ts), para pegar erros de execução.
beforeAll(() => {
  enterDemo();
  applyLocale("pt-BR");
  globalThis.ResizeObserver ??= class {
    observe() {}
    unobserve() {}
    disconnect() {}
  } as never;
  window.matchMedia ??= ((q: string) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {} })) as never;
  globalThis.IntersectionObserver ??= class {
    observe() {}
    unobserve() {}
    disconnect() {}
  } as never;
});

function show(path: string, element: ReactNode) {
  const router = createMemoryRouter([{ path: "/app", element: <AppShell />, children: [{ path: path.replace("/app/", "") || undefined, index: path === "/app", element }] }], {
    initialEntries: [path],
  });
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

describe("telas (modo demonstração)", () => {
  it("painel mostra os cards e os números", async () => {
    show("/app", <Dashboard />);
    expect(await screen.findByText("Gerenciar vídeos")).toBeInTheDocument();
    expect((await screen.findAllByText("Atividade nos últimos 30 dias")).length).toBeGreaterThan(0);
  });

  it("lista de vídeos mostra os exemplos", async () => {
    show("/app/videos", <Videos />);
    expect(await screen.findByText("Promoção de inverno")).toBeInTheDocument();
  });

  it("projetos lista os projetos", async () => {
    show("/app/projects", <Projects />);
    expect(await screen.findByText("Canal de café")).toBeInTheDocument();
  });

  it("créditos mostra os 3 pacotes", async () => {
    show("/app/credits", <Credits />);
    expect(await screen.findByText(/Fase de lançamento/)).toBeInTheDocument();
    expect(screen.getAllByText("Em breve")).toHaveLength(3);
  });

  it("criar vídeo mostra os 6 modelos de legenda e exige um destino", async () => {
    show("/app/videos/new", <CreateVideo />);
    expect(await screen.findByText("Karaokê")).toBeInTheDocument();
    expect(screen.getAllByRole("radio")).toHaveLength(6);
    const user = userEvent.setup();
    await user.click(screen.getByLabelText("Gravar no vídeo"));
    expect(screen.queryAllByRole("radio")).toHaveLength(0);
    await user.click(screen.getByLabelText("Gerar arquivo de legenda"));
    expect(screen.getByRole("alert")).toHaveTextContent("Escolha gravar no vídeo");
  });
});
