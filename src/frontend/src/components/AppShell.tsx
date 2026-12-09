import { Bell, Clapperboard, Coins, FolderKanban, LayoutDashboard, LogOut, Menu, Plus } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { Suspense, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import type { TFunction } from "i18next";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router";
import { toast } from "sonner";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import type { Notification } from "@/lib/api";
import { useMarkAllRead, useMe, useNotifications, useSignOut } from "@/lib/queries";
import { cn } from "@/lib/utils";
import { LanguageSwitcher } from "./LanguageSwitcher";
import { Logo } from "./Logo";

const NAV = [
  { to: "/app", key: "dashboard", icon: LayoutDashboard, end: true },
  { to: "/app/videos/new", key: "create", icon: Plus, end: true },
  { to: "/app/videos", key: "videos", icon: Clapperboard, end: false },
  { to: "/app/projects", key: "projects", icon: FolderKanban, end: true },
  { to: "/app/credits", key: "credits", icon: Coins, end: true },
] as const;

function NavItems({ onNavigate }: { onNavigate?: () => void }) {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  return (
    <nav className="flex flex-col gap-1">
      {NAV.map(({ to, key, icon: Icon, end }) => {
        // "Meus vídeos" não acende em "Criar vídeo".
        const active = end ? pathname === to : pathname.startsWith(to) && pathname !== "/app/videos/new";
        return (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={onNavigate}
            className={cn(
              "relative flex h-11 items-center gap-3 rounded-xl px-3 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground",
              active && "text-foreground",
            )}
          >
            {active && (
              <motion.span
                layoutId="nav-active"
                className="absolute inset-0 rounded-xl bg-gradient-to-r from-brand/30 to-brand/5 ring-1 ring-brand/40"
                transition={{ type: "spring", stiffness: 420, damping: 34 }}
              />
            )}
            <Icon className="relative size-[18px]" aria-hidden />
            <span className="relative">{t(`nav.${key}`)}</span>
          </NavLink>
        );
      })}
    </nav>
  );
}

function notificationText(t: TFunction, n: Notification) {
  return t(`notification.${n.kind}`, n.payload);
}

function Notifications() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const list = useNotifications();
  const markAll = useMarkAllRead();
  const unread = list.data?.filter((n) => !n.read_at) ?? [];
  // Aviso novo enquanto a tela está aberta: mostra um toast (o cliente não precisa ficar esperando na tela do vídeo).
  const seen = useRef<Set<string> | null>(null);
  useEffect(() => {
    if (!list.data) return;
    if (seen.current) {
      for (const n of list.data) {
        if (!seen.current.has(n.id) && !n.read_at) {
          const go = () => n.video_id && navigate(`/app/videos/${n.video_id}`);
          (n.kind === "video_failed" ? toast.error : toast.success)(notificationText(t, n), {
            action: n.video_id ? { label: t("videos.open"), onClick: go } : undefined,
          });
        }
      }
    }
    seen.current = new Set(list.data.map((n) => n.id));
  }, [list.data, navigate, t]);
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" className="relative" aria-label={t("nav.notifications")}>
          <Bell className="size-[18px]" />
          {unread.length > 0 && (
            <span className="absolute right-1.5 top-1.5 grid size-4 place-items-center rounded-full bg-brand text-[10px] font-bold tabular">
              {unread.length}
            </span>
          )}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="glass-strong w-80">
        <div className="flex items-center justify-between px-2 py-1.5">
          <DropdownMenuLabel className="p-0">{t("nav.notifications")}</DropdownMenuLabel>
          {unread.length > 0 && (
            <button className="text-xs text-brand-accent hover:underline" onClick={() => markAll.mutate()}>
              {t("nav.markAllRead")}
            </button>
          )}
        </div>
        <DropdownMenuSeparator />
        {!list.data?.length && <p className="px-2 py-6 text-center text-sm text-muted-foreground">{t("nav.noNotifications")}</p>}
        {list.data?.slice(0, 8).map((n) => (
          <DropdownMenuItem
            key={n.id}
            onSelect={() => n.video_id && navigate(`/app/videos/${n.video_id}`)}
            className="flex items-start gap-2 py-2"
          >
            <span className={cn("mt-1.5 size-2 shrink-0 rounded-full", n.read_at ? "bg-transparent" : "bg-brand")} />
            <span className="text-sm leading-snug">{notificationText(t, n)}</span>
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function UserMenu() {
  const { t } = useTranslation();
  const me = useMe();
  const signOut = useSignOut();
  const navigate = useNavigate();
  const user = me.data?.user;
  if (!user) return null;
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" className="h-10 gap-2 rounded-full px-1.5 pr-3">
          <Avatar className="size-7 ring-1 ring-white/20">
            <AvatarImage src={user.avatar_url ?? undefined} alt="" />
            <AvatarFallback className="bg-brand/30 text-xs">{user.name.slice(0, 1).toUpperCase()}</AvatarFallback>
          </Avatar>
          <span className="hidden max-w-32 truncate text-sm sm:inline">{user.name}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="glass-strong w-56">
        <DropdownMenuLabel className="truncate text-xs font-normal text-muted-foreground">{user.email}</DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem
          onSelect={() => signOut.mutate(undefined, { onSettled: () => navigate("/", { replace: true }) })}
          className="text-destructive focus:text-destructive"
        >
          <LogOut className="size-4" /> {t("nav.signout")}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

/** Estrutura do Studio: barra lateral de vidro (gaveta no celular), topo com avisos, idioma e conta. */
export function AppShell() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  return (
    <div className="flex min-h-dvh">
      <aside className="glass sticky top-0 hidden h-dvh w-64 shrink-0 flex-col gap-8 rounded-none border-y-0 border-l-0 p-5 lg:flex">
        <NavLinkHome />
        <NavItems />
      </aside>
      <AnimatePresence>
        {open && (
          <>
            <motion.div
              className="fixed inset-0 z-40 bg-black/60 lg:hidden"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setOpen(false)}
            />
            <motion.aside
              className="glass-strong fixed inset-y-0 left-0 z-50 flex w-72 flex-col gap-8 p-5 lg:hidden"
              initial={{ x: "-100%" }}
              animate={{ x: 0 }}
              exit={{ x: "-100%" }}
              transition={{ type: "spring", stiffness: 380, damping: 36 }}
            >
              <NavLinkHome />
              <NavItems onNavigate={() => setOpen(false)} />
            </motion.aside>
          </>
        )}
      </AnimatePresence>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-2 border-b border-white/5 bg-background/40 px-4 backdrop-blur-xl sm:px-6">
          <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(true)} aria-label={t("nav.menu")}>
            <Menu className="size-5" />
          </Button>
          <div className="flex-1" />
          <LanguageSwitcher />
          <Notifications />
          <UserMenu />
        </header>
        <AnimatePresence mode="wait">
          <motion.main
            key={location.pathname}
            initial={{ opacity: 0, y: 14, filter: "blur(6px)" }}
            animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
            exit={{ opacity: 0, y: -8, filter: "blur(4px)" }}
            transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
            className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6"
          >
            <Suspense fallback={<div className="h-64" />}>
              <Outlet />
            </Suspense>
          </motion.main>
        </AnimatePresence>
      </div>
    </div>
  );
}

function NavLinkHome() {
  return (
    <NavLink to="/app" className="px-2">
      <Logo descriptor />
    </NavLink>
  );
}
