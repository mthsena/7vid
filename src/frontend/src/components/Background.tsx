/** Fundo vivo da plataforma: auroras roxas e azuis, grade em perspectiva e granulado. Fica atrás de tudo. */
export function Background() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden bg-background">
      <div className="aurora-blob left-[-10%] top-[-20%] h-[55vmax] w-[55vmax] bg-[#7c3aed]" />
      <div
        className="aurora-blob right-[-15%] top-[10%] h-[45vmax] w-[45vmax] bg-[#2563eb]"
        style={{ animationDelay: "-8s", opacity: 0.35 }}
      />
      <div
        className="aurora-blob bottom-[-25%] left-[25%] h-[50vmax] w-[50vmax] bg-[#a21caf]"
        style={{ animationDelay: "-16s", opacity: 0.28 }}
      />
      <div className="grid-floor absolute inset-x-0 bottom-[-30%] h-[80%] [transform:perspective(800px)_rotateX(60deg)]" />
      <div className="noise absolute inset-0" />
      <div className="absolute inset-0 bg-gradient-to-b from-transparent via-background/40 to-background" />
    </div>
  );
}
