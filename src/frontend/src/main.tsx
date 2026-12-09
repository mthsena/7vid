import "./index.css";
import "./i18n";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "motion/react";
import { lazy, StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, Outlet, RouterProvider } from "react-router";
import { AppShell } from "@/components/AppShell";
import { Background } from "@/components/Background";
import { DevNavigator } from "@/components/DevNavigator";
import { FullScreenLoader } from "@/components/FullScreenLoader";
import { RequireAuth } from "@/components/RequireAuth";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { ApiError } from "@/lib/api";

// Cada tela é carregada sob demanda: a landing page não baixa o código do Studio.
const Landing = lazy(() => import("@/pages/Landing"));
const SignIn = lazy(() => import("@/pages/SignIn"));
const Dashboard = lazy(() => import("@/pages/Dashboard"));
const CreateVideo = lazy(() => import("@/pages/CreateVideo"));
const Videos = lazy(() => import("@/pages/Videos"));
const VideoDetail = lazy(() => import("@/pages/VideoDetail"));
const Projects = lazy(() => import("@/pages/Projects"));
const Credits = lazy(() => import("@/pages/Credits"));
const NotFound = lazy(() => import("@/pages/NotFound"));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      // Erros do cliente (4xx) não melhoram com nova tentativa.
      retry: (count, e) => !(e instanceof ApiError && e.status < 500) && count < 2,
    },
  },
});

function Root() {
  return (
    <>
      <Background />
      <Suspense fallback={<FullScreenLoader />}>
        <Outlet />
      </Suspense>
      <DevNavigator />
    </>
  );
}

const router = createBrowserRouter([
  {
    element: <Root />,
    children: [
      { path: "/", element: <Landing /> },
      { path: "/signin", element: <SignIn /> },
      {
        element: <RequireAuth />,
        children: [
          {
            path: "/app",
            element: <AppShell />,
            children: [
              { index: true, element: <Dashboard /> },
              { path: "videos", element: <Videos /> },
              { path: "videos/new", element: <CreateVideo /> },
              { path: "videos/:id", element: <VideoDetail /> },
              { path: "projects", element: <Projects /> },
              { path: "credits", element: <Credits /> },
            ],
          },
        ],
      },
      { path: "*", element: <NotFound /> },
    ],
  },
]);

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <MotionConfig reducedMotion="user">
        <TooltipProvider delayDuration={200}>
          <RouterProvider router={router} />
          <Toaster position="top-right" />
        </TooltipProvider>
      </MotionConfig>
    </QueryClientProvider>
  </StrictMode>,
);
