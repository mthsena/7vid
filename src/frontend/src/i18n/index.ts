import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import { setApiLocale, type Locale } from "@/lib/api";
import enUS from "./en-US";
import esES from "./es-ES";
import ptBR from "./pt-BR";

export const LOCALES: { code: Locale; label: string; flag: string }[] = [
  { code: "pt-BR", label: "Português", flag: "BR" },
  { code: "en-US", label: "English", flag: "US" },
  { code: "es-ES", label: "Español", flag: "ES" },
];
const KEY = "7vid.locale";

/** Escolha salva, senão o idioma do navegador (pt, en, es casam com a variante oferecida), senão pt-BR. */
export function initialLocale(): Locale {
  const saved = localStorage.getItem(KEY) as Locale | null;
  if (saved && LOCALES.some((l) => l.code === saved)) return saved;
  for (const tag of navigator.languages ?? [navigator.language]) {
    const hit = LOCALES.find((l) => l.code.toLowerCase() === tag.toLowerCase() || l.code.slice(0, 2) === tag.slice(0, 2));
    if (hit) return hit.code;
  }
  return "pt-BR";
}

export function applyLocale(locale: Locale) {
  localStorage.setItem(KEY, locale);
  document.documentElement.lang = locale;
  setApiLocale(locale);
  void i18n.changeLanguage(locale);
}

const start = initialLocale();
setApiLocale(start);
document.documentElement.lang = start;

void i18n.use(initReactI18next).init({
  resources: { "pt-BR": { translation: ptBR }, "en-US": { translation: enUS }, "es-ES": { translation: esES } },
  lng: start,
  fallbackLng: "pt-BR",
  interpolation: { escapeValue: false },
  returnObjects: true,
});

export default i18n;
