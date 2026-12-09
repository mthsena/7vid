import { ArrowRight, AudioLines, Captions, Check, ChevronDown, Image, Mic, Play, Sparkles } from "lucide-react";
import { motion, useScroll, useTransform } from "motion/react";
import { useEffect, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { GlassCard } from "@/components/GlassCard";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { Logo } from "@/components/Logo";
import { Button } from "@/components/ui/button";
import { useMe } from "@/lib/queries";

const reveal = {
  initial: { opacity: 0, y: 28, filter: "blur(8px)" },
  whileInView: { opacity: 1, y: 0, filter: "blur(0px)" },
  viewport: { once: true, margin: "-80px" },
  transition: { duration: 0.6, ease: [0.22, 1, 0.36, 1] as const },
};

function Header() {
  const { t } = useTranslation();
  const me = useMe();
  return (
    <header className="fixed inset-x-0 top-0 z-40">
      <div className="mx-auto mt-3 flex h-14 max-w-6xl items-center gap-3 rounded-2xl px-4 glass">
        <Link to="/" aria-label="7VID">
          <Logo />
        </Link>
        <nav className="ml-6 hidden gap-6 text-sm text-muted-foreground md:flex">
          <a href="#how" className="hover:text-foreground">{t("landing.howTitle")}</a>
          <a href="#reasons" className="hover:text-foreground">{t("landing.reasonsTitle")}</a>
          <a href="#pricing" className="hover:text-foreground">{t("landing.pricingTitle")}</a>
          <a href="#faq" className="hover:text-foreground">{t("landing.faqTitle")}</a>
        </nav>
        <div className="flex-1" />
        <LanguageSwitcher />
        <Button asChild size="sm" className="rounded-full">
          <Link to={me.data ? "/app" : "/signin"}>{me.data ? t("nav.openStudio") : t("nav.signin")}</Link>
        </Button>
      </div>
    </header>
  );
}

/** Prévia viva do produto: as etapas de produção acendem em sequência, em loop. */
function ProductionPreview() {
  const { t } = useTranslation();
  const steps = ["script", "voice", "images", "animation", "captions", "render"] as const;
  const icons = [Sparkles, Mic, Image, Play, Captions, AudioLines];
  const [active, setActive] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setActive((a) => (a + 1) % (steps.length + 2)), 1100);
    return () => clearInterval(id);
  }, [steps.length]);
  const done = Math.min(active, steps.length);
  return (
    <GlassCard tilt className="mx-auto mt-16 w-full max-w-3xl p-5 sm:p-7">
      <div className="flex flex-col gap-6 sm:flex-row">
        <div className="relative aspect-[9/16] w-full shrink-0 overflow-hidden rounded-xl bg-gradient-to-br from-[#1e1b4b] via-[#4c1d95] to-[#0f172a] sm:w-44">
          <motion.div
            className="absolute inset-0 bg-[radial-gradient(circle_at_30%_20%,rgba(167,139,250,0.55),transparent_55%)]"
            animate={{ scale: [1, 1.25, 1], rotate: [0, 8, 0] }}
            transition={{ duration: 9, repeat: Infinity, ease: "easeInOut" }}
          />
          <div className="absolute inset-x-3 bottom-6 text-center font-heading text-sm font-bold uppercase leading-tight">
            <span>{t("brand.slogan").split(".")[0]}.</span>
            <span className="mt-1 block rounded bg-brand px-1 py-0.5">{t("brand.slogan").split(".")[1]}</span>
          </div>
          {done === steps.length && (
            <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} className="absolute right-2 top-2 grid size-7 place-items-center rounded-full bg-success text-black">
              <Check className="size-4" />
            </motion.div>
          )}
        </div>
        <ol className="flex flex-1 flex-col justify-center gap-2.5">
          {steps.map((s, i) => {
            const Icon = icons[i];
            const state = i < done ? "done" : i === done ? "running" : "pending";
            return (
              <li key={s} className="flex items-center gap-3">
                <span
                  className={`grid size-8 place-items-center rounded-lg transition-colors duration-500 ${
                    state === "done" ? "bg-brand text-white" : state === "running" ? "bg-brand/25 text-brand-accent" : "bg-white/5 text-muted-foreground"
                  }`}
                >
                  <Icon className="size-4" />
                </span>
                <span className={`text-sm ${state === "pending" ? "text-muted-foreground" : ""}`}>{t(`steps.${s}`)}</span>
                <div className="ml-auto h-1.5 w-24 overflow-hidden rounded-full bg-white/10">
                  <motion.div
                    className="h-full rounded-full bg-gradient-to-r from-brand to-info"
                    animate={{ width: state === "done" ? "100%" : state === "running" ? "60%" : "0%" }}
                    transition={{ duration: 0.9, ease: "easeOut" }}
                  />
                </div>
              </li>
            );
          })}
          <p className="mt-2 text-xs text-muted-foreground">{t("landing.previewCaption")}</p>
        </ol>
      </div>
    </GlassCard>
  );
}

function Hero() {
  const { t } = useTranslation();
  const { scrollY } = useScroll();
  const y = useTransform(scrollY, [0, 600], [0, 120]);
  const opacity = useTransform(scrollY, [0, 500], [1, 0.2]);
  const words = t("brand.promise").split(" ");
  return (
    <section className="relative px-4 pb-24 pt-36 text-center">
      <motion.div style={{ y, opacity }}>
        <motion.span
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="inline-flex items-center gap-2 rounded-full border border-brand/40 bg-brand/10 px-3 py-1 text-xs font-medium text-brand-accent"
        >
          <Sparkles className="size-3.5" /> {t("landing.heroBadge")}
        </motion.span>
        <h1 className="mx-auto mt-6 max-w-4xl text-4xl font-bold leading-[1.05] sm:text-6xl lg:text-7xl">
          {words.map((w, i) => (
            <motion.span
              key={i}
              className="text-gradient inline-block pr-[0.25em]"
              initial={{ opacity: 0, y: 40, rotateX: -50, filter: "blur(10px)" }}
              animate={{ opacity: 1, y: 0, rotateX: 0, filter: "blur(0px)" }}
              transition={{ delay: 0.1 + i * 0.07, duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
            >
              {w}
            </motion.span>
          ))}
        </h1>
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.6 }}
          className="mx-auto mt-6 max-w-2xl text-lg text-muted-foreground"
        >
          {t("landing.heroText")}
        </motion.p>
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.75 }}
          className="mt-9 flex flex-wrap justify-center gap-3"
        >
          <Button asChild size="lg" className="group relative h-12 overflow-hidden rounded-full px-7 text-base shadow-[0_0_40px_-8px_rgba(124,58,237,0.9)]">
            <Link to="/signin">
              <span className="shimmer absolute inset-0" aria-hidden />
              {t("landing.ctaPrimary")}
              <ArrowRight className="size-4 transition-transform group-hover:translate-x-1" />
            </Link>
          </Button>
          <Button asChild size="lg" variant="ghost" className="h-12 rounded-full px-7 text-base glass">
            <a href="#how">{t("landing.ctaSecondary")}</a>
          </Button>
        </motion.div>
      </motion.div>
      <ProductionPreview />
    </section>
  );
}

function Section({ id, title, subtitle, children }: { id: string; title: string; subtitle?: string; children: ReactNode }) {
  return (
    <section id={id} className="mx-auto max-w-6xl scroll-mt-24 px-4 py-20">
      <motion.div {...reveal} className="mb-12 text-center">
        <h2 className="text-3xl font-bold sm:text-5xl">{title}</h2>
        {subtitle && <p className="mx-auto mt-4 max-w-2xl text-muted-foreground">{subtitle}</p>}
      </motion.div>
      {children}
    </section>
  );
}

export default function Landing() {
  const { t } = useTranslation();
  const how = t("landing.how", { returnObjects: true }) as { title: string; text: string }[];
  const reasons = t("landing.reasons", { returnObjects: true }) as string[];
  const personalize = t("landing.personalize", { returnObjects: true }) as { title: string; text: string }[];
  const faq = t("landing.faq", { returnObjects: true }) as { q: string; a: string }[];
  const icons = [Mic, Captions, Image, AudioLines];
  return (
    <div className="overflow-x-clip">
      <Header />
      <Hero />

      <Section id="how" title={t("landing.howTitle")} subtitle={t("landing.howSubtitle")}>
        <div className="grid gap-4 md:grid-cols-4">
          {how.map((s, i) => (
            <motion.div key={s.title} {...reveal} transition={{ ...reveal.transition, delay: i * 0.08 }}>
              <GlassCard tilt className="h-full p-6">
                <span className="font-heading text-5xl font-bold text-brand/70 tabular">{String(i + 1).padStart(2, "0")}</span>
                <h3 className="mt-4 text-lg font-semibold">{s.title}</h3>
                <p className="mt-2 text-sm text-muted-foreground">{s.text}</p>
              </GlassCard>
            </motion.div>
          ))}
        </div>
      </Section>

      <Section id="reasons" title={t("landing.reasonsTitle")} subtitle={t("brand.slogan")}>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {reasons.map((r, i) => (
            <motion.div
              key={r}
              {...reveal}
              transition={{ ...reveal.transition, delay: (i % 4) * 0.07 }}
              className={i === 0 ? "sm:col-span-2 lg:row-span-2" : ""}
            >
              <GlassCard tilt className="flex h-full flex-col justify-between gap-6 p-6">
                <span className={`font-heading font-bold text-gradient ${i === 0 ? "text-8xl" : "text-5xl"}`}>{i + 1}</span>
                <p className={i === 0 ? "text-2xl font-semibold" : "font-medium"}>{r}</p>
              </GlassCard>
            </motion.div>
          ))}
        </div>
      </Section>

      <Section id="formats" title={t("landing.formatsTitle")} subtitle={t("landing.formatsText")}>
        <div className="flex flex-wrap items-end justify-center gap-6">
          {(
            [
              ["wide", "aspect-video w-72"],
              ["tall", "aspect-[9/16] w-36"],
              ["square", "aspect-square w-48"],
            ] as const
          ).map(([k, cls], i) => (
            <motion.div key={k} {...reveal} transition={{ ...reveal.transition, delay: i * 0.1 }} className="text-center">
              <motion.div
                whileHover={{ y: -8, scale: 1.03 }}
                className={`${cls} relative overflow-hidden rounded-xl glass`}
              >
                <motion.div
                  className="absolute inset-0 bg-[conic-gradient(from_0deg,rgba(139,92,246,0.35),rgba(96,165,250,0.25),rgba(139,92,246,0.35))]"
                  animate={{ rotate: 360 }}
                  transition={{ duration: 14 + i * 4, repeat: Infinity, ease: "linear" }}
                  style={{ scale: 2 }}
                />
                <Play className="absolute left-1/2 top-1/2 size-8 -translate-x-1/2 -translate-y-1/2 text-white/80" />
              </motion.div>
              <p className="mt-3 text-sm text-muted-foreground">{t(`landing.formats.${k}`)}</p>
            </motion.div>
          ))}
        </div>
      </Section>

      <Section id="personalize" title={t("landing.personalizeTitle")}>
        <div className="grid gap-4 sm:grid-cols-2">
          {personalize.map((p, i) => {
            const Icon = icons[i];
            return (
              <motion.div key={p.title} {...reveal} transition={{ ...reveal.transition, delay: (i % 2) * 0.08 }}>
                <GlassCard tilt className="flex h-full gap-4 p-6">
                  <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-brand/20 text-brand-accent">
                    <Icon className="size-5" />
                  </span>
                  <div>
                    <h3 className="text-lg font-semibold">{p.title}</h3>
                    <p className="mt-1 text-sm text-muted-foreground">{p.text}</p>
                  </div>
                </GlassCard>
              </motion.div>
            );
          })}
        </div>
      </Section>

      <Section id="pricing" title={t("landing.pricingTitle")} subtitle={t("landing.pricingText")}>
        <div className="grid gap-4 md:grid-cols-3">
          {[5000, 10000, 20000].map((c, i) => (
            <motion.div key={c} {...reveal} transition={{ ...reveal.transition, delay: i * 0.08 }}>
              <GlassCard tilt className={`p-7 text-center ${i === 1 ? "ring-1 ring-brand/60" : ""}`}>
                <p className="font-heading text-5xl font-bold tabular">{c.toLocaleString()}</p>
                <p className="mt-1 text-muted-foreground">{t("common.credits")}</p>
                <Button asChild className="mt-6 w-full rounded-full" variant={i === 1 ? "default" : "secondary"}>
                  <Link to="/signin">{t("landing.ctaPrimary")}</Link>
                </Button>
              </GlassCard>
            </motion.div>
          ))}
        </div>
        <p className="mt-4 text-center text-xs text-muted-foreground">{t("credits.currencyNote")}</p>
      </Section>

      <Section id="faq" title={t("landing.faqTitle")}>
        <div className="mx-auto flex max-w-3xl flex-col gap-3">
          {faq.map((f) => (
            <motion.details key={f.q} {...reveal} className="group rounded-2xl p-5 glass">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-medium">
                {f.q}
                <ChevronDown className="size-4 shrink-0 transition-transform group-open:rotate-180" />
              </summary>
              <p className="mt-3 text-sm text-muted-foreground">{f.a}</p>
            </motion.details>
          ))}
        </div>
      </Section>

      <section className="px-4 py-24">
        <motion.div {...reveal}>
          <GlassCard className="mx-auto max-w-4xl p-10 text-center sm:p-16">
            <h2 className="text-3xl font-bold sm:text-5xl">{t("landing.finalTitle")}</h2>
            <Button asChild size="lg" className="mt-8 h-12 rounded-full px-8 text-base">
              <Link to="/signin">
                {t("landing.ctaPrimary")} <ArrowRight className="size-4" />
              </Link>
            </Button>
          </GlassCard>
        </motion.div>
      </section>

      <footer className="border-t border-white/5 px-4 py-10">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 text-sm text-muted-foreground">
          <Logo descriptor />
          <p>
            © {new Date().getFullYear()} Seven Vid. {t("landing.footer")}
          </p>
        </div>
      </footer>
    </div>
  );
}
