import { Compass, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { Link, useLocation } from "react-router";
import { demoAvailable, enterDemo, isDemo, leaveDemo } from "@/lib/demo-mode";
import { cn } from "@/lib/utils";

const SCREENS = [
  ["/", "Landing page"],
  ["/signin", "Login"],
  ["/app", "Painel"],
  ["/app/videos/new", "Criar vídeo"],
  ["/app/videos", "Meus vídeos"],
  ["/app/projects", "Projetos"],
  ["/app/credits", "Créditos"],
  ["/pagina-que-nao-existe", "Página não encontrada"],
] as const;

/** Atalhos para todas as telas, só em desenvolvimento ou demonstração (não aparece em produção). */
export function DevNavigator() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  if (!demoAvailable) return null;
  const toggleDemo = () => {
    if (isDemo()) leaveDemo();
    else enterDemo();
    window.location.reload();
  };
  return (
    <div className="fixed bottom-4 left-4 z-50">
      <AnimatePresence>
        {open && (
          <motion.nav
            initial={{ opacity: 0, y: 12, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 12, scale: 0.96 }}
            className="glass-strong mb-3 w-60 rounded-2xl p-3 text-sm"
            aria-label="Navegação de teste"
          >
            <p className="px-2 pb-2 text-xs font-medium uppercase tracking-widest text-muted-foreground">Telas</p>
            {SCREENS.map(([to, label]) => (
              <Link
                key={to}
                to={to}
                onClick={() => setOpen(false)}
                className={cn(
                  "block rounded-lg px-2 py-1.5 hover:bg-white/10",
                  pathname === to && "bg-brand/20 text-brand-accent",
                )}
              >
                {label}
              </Link>
            ))}
            <button onClick={toggleDemo} className="mt-2 w-full rounded-lg border border-white/10 px-2 py-1.5 text-left hover:bg-white/10">
              {isDemo() ? "Sair do modo demonstração" : "Entrar no modo demonstração"}
            </button>
          </motion.nav>
        )}
      </AnimatePresence>
      <button
        onClick={() => setOpen((o) => !o)}
        className="glass-strong grid size-11 place-items-center rounded-full text-brand-accent shadow-lg"
        aria-label="Navegação de teste"
        aria-expanded={open}
      >
        {open ? <X className="size-5" /> : <Compass className="size-5" />}
      </button>
    </div>
  );
}
