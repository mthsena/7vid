import { motion } from "motion/react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  const { t } = useTranslation();
  return (
    <main className="grid min-h-dvh place-items-center px-6 text-center">
      <div>
        <motion.p
          initial={{ opacity: 0, scale: 0.8, filter: "blur(12px)" }}
          animate={{ opacity: 1, scale: 1, filter: "blur(0px)" }}
          transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
          className="text-gradient font-heading text-[8rem] font-bold leading-none tabular"
        >
          404
        </motion.p>
        <h1 className="mt-4 text-2xl font-semibold">{t("notFound.title")}</h1>
        <Button asChild className="mt-8">
          <Link to="/">{t("notFound.back")}</Link>
        </Button>
      </div>
    </main>
  );
}
