import { FlaskConical, Loader2 } from "lucide-react";
import { motion } from "motion/react";
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useLocation, useNavigate } from "react-router";
import { toast } from "sonner";
import { GlassCard } from "@/components/GlassCard";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { Logo } from "@/components/Logo";
import { Button } from "@/components/ui/button";
import type { Locale } from "@/lib/api";
import { demoAvailable, enterDemo } from "@/lib/demo-mode";
import { googleClientId, loadGoogle } from "@/lib/google";
import { useGoogleSignIn, useMe } from "@/lib/queries";

export default function SignIn() {
  const { t, i18n } = useTranslation();
  const me = useMe();
  const signIn = useGoogleSignIn();
  const navigate = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/app";
  const button = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!googleClientId || !button.current) return;
    let alive = true;
    loadGoogle()
      .then((gis) => {
        if (!alive || !button.current) return;
        gis.initialize({
          client_id: googleClientId!,
          callback: ({ credential }) =>
            signIn.mutate(
              { credential, locale: i18n.language as Locale },
              { onSuccess: () => navigate(from, { replace: true }), onError: (e) => toast.error(e.message) },
            ),
        });
        gis.renderButton(button.current, {
          theme: "filled_black",
          size: "large",
          shape: "pill",
          text: "signin_with",
          locale: i18n.language,
          width: 300,
        });
      })
      .catch(() => toast.error(t("common.errorTitle")));
    return () => {
      alive = false;
    };
  }, [from, i18n.language, navigate, signIn, t]);

  if (me.data) return <Navigate to={from} replace />;

  const demo = () => {
    enterDemo();
    window.location.assign(from);
  };

  return (
    <div className="grid min-h-dvh place-items-center px-4">
      <div className="fixed right-4 top-4">
        <LanguageSwitcher />
      </div>
      <motion.div
        initial={{ opacity: 0, y: 24, scale: 0.97 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
        className="w-full max-w-md"
      >
        <GlassCard tilt className="p-8 text-center sm:p-10">
          <Link to="/" className="inline-block">
            <Logo descriptor className="scale-125" />
          </Link>
          <h1 className="mt-8 text-2xl font-bold">{t("signin.title")}</h1>
          <p className="mt-2 text-sm text-muted-foreground">{t("signin.subtitle")}</p>
          <div className="mt-8 flex min-h-11 justify-center">
            {signIn.isPending ? (
              <Loader2 className="size-6 animate-spin text-brand-accent" />
            ) : googleClientId ? (
              <div ref={button} />
            ) : (
              <p className="rounded-xl border border-warning/30 bg-warning/10 px-4 py-3 text-sm text-warning">{t("signin.unavailable")}</p>
            )}
          </div>
          {demoAvailable && (
            <Button variant="ghost" className="mt-4 w-full rounded-full glass" onClick={demo}>
              <FlaskConical className="size-4" /> Modo demonstração
            </Button>
          )}
          <p className="mt-8 text-xs text-muted-foreground">{t("signin.terms")}</p>
        </GlassCard>
      </motion.div>
    </div>
  );
}
