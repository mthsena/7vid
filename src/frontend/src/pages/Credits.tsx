import { Coins, Info, Loader2, Sparkles } from "lucide-react";
import { motion } from "motion/react";
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { toast } from "sonner";
import { GlassCard } from "@/components/GlassCard";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api";
import { useBalance, useCheckout, usePackages } from "@/lib/queries";
import { cn } from "@/lib/utils";

export default function Credits() {
  const { t, i18n } = useTranslation();
  const balance = useBalance();
  const packages = usePackages();
  const checkout = useCheckout();
  const [params, setParams] = useSearchParams();

  // Volta do Stripe: ?checkout=success|cancel. O saldo só muda pelo webhook; aqui só avisamos.
  useEffect(() => {
    const status = params.get("checkout");
    if (!status) return;
    if (status === "success") toast.success(t("credits.success"));
    if (status === "cancel") toast(t("credits.canceled"));
    setParams({}, { replace: true });
  }, [params, setParams, t]);

  const b = balance.data;
  const best = 10000;

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-3xl font-bold sm:text-4xl">{t("credits.title")}</h1>
        <p className="mt-1 text-muted-foreground">{t("credits.subtitle")}</p>
      </div>

      <GlassCard className="relative overflow-hidden p-6">
        <div aria-hidden className="absolute -right-10 -top-20 size-64 rounded-full bg-brand/25 blur-3xl" />
        <p className="text-sm text-muted-foreground">{t("credits.balance")}</p>
        {b ? (
          <p className="mt-1 flex items-center gap-3 font-heading text-5xl font-bold tabular">
            <Coins className="size-9 text-brand-accent" aria-hidden />
            {b.credits.toLocaleString()}
          </p>
        ) : (
          <Skeleton className="mt-2 h-12 w-48 bg-white/5" />
        )}
        {b && !b.credits_enforced && (
          <p className="mt-4 inline-flex items-center gap-2 rounded-full bg-success/10 px-3 py-1.5 text-sm text-success">
            <Sparkles className="size-4" aria-hidden /> {t("credits.freePhase")}
          </p>
        )}
      </GlassCard>

      <div className="grid gap-4 md:grid-cols-3">
        {(packages.data?.packages ?? [5000, 10000, 20000].map((credits) => ({ credits, available: false }))).map((p, i) => (
          <motion.div key={p.credits} initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.08 }}>
            <GlassCard tilt className={cn("flex h-full flex-col p-6", p.credits === best && "ring-1 ring-brand/60")}>
              <p className="font-heading text-4xl font-bold tabular">{p.credits.toLocaleString(i18n.language)}</p>
              <p className="text-sm text-muted-foreground">{t("common.credits")}</p>
              <div className="flex-1" />
              <Button
                className="mt-6"
                variant={p.credits === best ? "default" : "outline"}
                disabled={!p.available || checkout.isPending}
                onClick={() => checkout.mutate(p.credits, { onError: (e) => toast.error(e instanceof ApiError ? e.message : t("common.errorTitle")) })}
              >
                {checkout.isPending && checkout.variables === p.credits && <Loader2 className="size-4 animate-spin" />}
                {p.available ? t("credits.buy") : t("credits.unavailable")}
              </Button>
            </GlassCard>
          </motion.div>
        ))}
      </div>
      <p className="flex items-center gap-2 text-sm text-muted-foreground">
        <Info className="size-4 shrink-0" aria-hidden /> {t("credits.currencyNote")}
      </p>

      <GlassCard className="p-6">
        <h2 className="mb-4 text-lg font-semibold">{t("credits.history")}</h2>
        {b?.transactions.length ? (
          <ul className="divide-y divide-white/5">
            {b.transactions.map((tx) => (
              <li key={tx.id} className="flex items-center justify-between gap-4 py-3 text-sm">
                <div className="min-w-0">
                  <p className="truncate">{tx.description || t(`credits.kind.${tx.kind}`, { defaultValue: tx.kind })}</p>
                  <p className="text-xs text-muted-foreground">{new Date(tx.created_at).toLocaleString(i18n.language)}</p>
                </div>
                <span className={cn("tabular font-medium", tx.amount >= 0 ? "text-success" : "text-foreground")}>
                  {tx.amount >= 0 ? "+" : "−"}
                  {Math.abs(tx.amount).toLocaleString()}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="py-6 text-center text-sm text-muted-foreground">{t("credits.noHistory")}</p>
        )}
      </GlassCard>
    </div>
  );
}
