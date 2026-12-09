import { Toaster as Sonner, type ToasterProps } from "sonner"

// Tema escuro fixo (7VID é dark-first); vidro e cores da marca.
const Toaster = (props: ToasterProps) => (
  <Sonner
    theme="dark"
    className="toaster group"
    toastOptions={{ classNames: { toast: "glass-strong !text-foreground !border-white/10" } }}
    {...props}
  />
)

export { Toaster }
