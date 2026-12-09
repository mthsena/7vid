/** Google Identity Services: carrega o script oficial uma vez e desenha o botão “Entrar com Google”. */
type CredentialResponse = { credential: string };
type GoogleId = {
  initialize(o: { client_id: string; callback: (r: CredentialResponse) => void; ux_mode?: string }): void;
  renderButton(el: HTMLElement, o: Record<string, unknown>): void;
};
declare global {
  interface Window {
    google?: { accounts: { id: GoogleId } };
  }
}

export const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined;
let loading: Promise<GoogleId> | null = null;

export function loadGoogle(): Promise<GoogleId> {
  loading ??= new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "https://accounts.google.com/gsi/client";
    s.async = true;
    s.onload = () => (window.google ? resolve(window.google.accounts.id) : reject(new Error("GIS")));
    s.onerror = () => {
      loading = null;
      reject(new Error("GIS"));
    };
    document.head.appendChild(s);
  });
  return loading;
}
