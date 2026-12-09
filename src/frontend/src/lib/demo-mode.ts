/** Chave do modo demonstração (ver lib/demo.ts). Separado para o cliente da API não carregar os dados de exemplo. */
const KEY = "7vid.demo";
const MODE = import.meta.env.VITE_DEMO as string | undefined; // "true" força; "toggle" permite ligar e desligar
export const demoAvailable = import.meta.env.DEV || MODE === "true" || MODE === "toggle";
export const isDemo = () => demoAvailable && (MODE === "true" || localStorage.getItem(KEY) === "1");
export const enterDemo = () => localStorage.setItem(KEY, "1");
export const leaveDemo = () => localStorage.removeItem(KEY);
