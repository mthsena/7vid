import { Languages } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { applyLocale, LOCALES } from "@/i18n";
import type { Locale } from "@/lib/api";
import { useMe, useUpdateLocale } from "@/lib/queries";

export function LanguageSwitcher() {
  const { t, i18n } = useTranslation();
  const me = useMe();
  const update = useUpdateLocale();
  const change = (code: string) => {
    applyLocale(code as Locale);
    if (me.data) update.mutate(code as Locale); // conta logada guarda a preferência
  };
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="sm" aria-label={t("common.language")} className="gap-2">
          <Languages className="size-4" />
          <span className="tabular text-xs">{i18n.language.slice(0, 2).toUpperCase()}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="glass-strong">
        <DropdownMenuRadioGroup value={i18n.language} onValueChange={change}>
          {LOCALES.map((l) => (
            <DropdownMenuRadioItem key={l.code} value={l.code}>
              <span className="w-6 text-xs text-muted-foreground">{l.flag}</span>
              {l.label}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
