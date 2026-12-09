import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  api,
  ApiError,
  type ApprovalStage,
  type Balance,
  type Brief,
  type Catalog,
  type Dashboard,
  type Locale,
  type Me,
  type Notification,
  type Project,
  type Video,
  type VideoDetail,
  type VideoStatus,
} from "./api";

const ACTIVE: VideoStatus[] = ["queued", "processing"];

export function useMe() {
  return useQuery({
    queryKey: ["me"],
    queryFn: async () => {
      try {
        return await api<Me>("/auth/me");
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) return null; // sem sessão: visitante
        throw e;
      }
    },
    staleTime: 60_000,
  });
}

export function useGoogleSignIn() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { credential: string; locale: Locale }) => api<Me>("/auth/google", { method: "POST", json: v }),
    onSuccess: (me) => qc.setQueryData(["me"], me),
  });
}

export function useSignOut() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api<void>("/auth/signout", { method: "POST" }),
    onSettled: () => {
      qc.clear();
      qc.setQueryData(["me"], null);
    },
  });
}

export function useUpdateLocale() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (locale: Locale) => api<Me>("/auth/me", { method: "PATCH", json: { locale } }),
    onSuccess: (me) => qc.setQueryData(["me"], me),
  });
}

export const useDashboard = () => useQuery({ queryKey: ["dashboard"], queryFn: () => api<Dashboard>("/dashboard") });
export const useCatalog = () =>
  useQuery({ queryKey: ["catalog"], queryFn: () => api<Catalog>("/catalog/brief"), staleTime: Infinity });
export const useProjects = () => useQuery({ queryKey: ["projects"], queryFn: () => api<Project[]>("/projects") });
export const useBalance = () => useQuery({ queryKey: ["balance"], queryFn: () => api<Balance>("/billing/balance") });
export const usePackages = () =>
  useQuery({
    queryKey: ["packages"],
    queryFn: () => api<{ currency: string; packages: { credits: number; available: boolean }[] }>("/billing/packages"),
  });

export function useVideos(params: { project_id?: string; status?: string; q?: string }) {
  const search = new URLSearchParams(Object.entries(params).filter(([, v]) => v) as [string, string][]);
  return useQuery({
    queryKey: ["videos", params],
    queryFn: () => api<{ items: Video[]; total: number }>(`/videos?limit=100&${search}`),
    // Enquanto houver vídeo em produção, a lista se atualiza sozinha.
    refetchInterval: (q) => (q.state.data?.items.some((v) => ACTIVE.includes(v.status)) ? 4000 : false),
  });
}

export function useVideo(id: string) {
  return useQuery({
    queryKey: ["video", id],
    queryFn: () => api<VideoDetail>(`/videos/${id}`),
    refetchInterval: (q) => (q.state.data && ACTIVE.includes(q.state.data.status) ? 3000 : false),
  });
}

export function useNotifications() {
  return useQuery({
    queryKey: ["notifications"],
    queryFn: () => api<Notification[]>("/notifications"),
    refetchInterval: 15_000,
  });
}

function useInvalidate() {
  const qc = useQueryClient();
  return (...keys: string[]) => keys.forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
}

export function useProjectMutations() {
  const invalidate = useInvalidate();
  const done = () => invalidate("projects", "videos", "dashboard");
  return {
    create: useMutation({
      mutationFn: (name: string) => api<Project>("/projects", { method: "POST", json: { name } }),
      onSuccess: done,
    }),
    rename: useMutation({
      mutationFn: (v: { id: string; name: string }) =>
        api<Project>(`/projects/${v.id}`, { method: "PATCH", json: { name: v.name } }),
      onSuccess: done,
    }),
    remove: useMutation({
      mutationFn: (id: string) => api<void>(`/projects/${id}`, { method: "DELETE" }),
      onSuccess: done,
    }),
  };
}

export function useVideoMutations() {
  const invalidate = useInvalidate();
  const done = () => invalidate("videos", "video", "dashboard", "notifications", "projects");
  return {
    create: useMutation({
      mutationFn: (v: { project_id: string; title?: string; brief: Brief }) =>
        api<VideoDetail>("/videos", { method: "POST", json: v }),
      onSuccess: done,
    }),
    generate: useMutation({
      mutationFn: (id: string) => api<VideoDetail>(`/videos/${id}/generate`, { method: "POST" }),
      onSuccess: done,
    }),
    approve: useMutation({
      mutationFn: (v: { id: string; stage: ApprovalStage }) =>
        api<VideoDetail>(`/videos/${v.id}/approve`, { method: "POST", json: { stage: v.stage } }),
      onSuccess: done,
    }),
    retry: useMutation({
      mutationFn: (id: string) => api<VideoDetail>(`/videos/${id}/retry`, { method: "POST" }),
      onSuccess: done,
    }),
    remove: useMutation({
      mutationFn: (id: string) => api<void>(`/videos/${id}`, { method: "DELETE" }),
      onSuccess: done,
    }),
  };
}

export function useCheckout() {
  return useMutation({
    mutationFn: (pkg: number) => api<{ url: string }>("/billing/checkout", { method: "POST", json: { package: pkg } }),
    onSuccess: ({ url }) => window.location.assign(url),
  });
}

export function useMarkAllRead() {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: () => api<void>("/notifications/read-all", { method: "POST" }),
    onSuccess: () => invalidate("notifications"),
  });
}
