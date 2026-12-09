import { Navigate, Outlet, useLocation } from "react-router";
import { useMe } from "@/lib/queries";
import { FullScreenLoader } from "./FullScreenLoader";

/** Telas do Studio só com sessão; sem sessão, vai ao login e volta para onde estava. */
export function RequireAuth() {
  const me = useMe();
  const location = useLocation();
  if (me.isPending) return <FullScreenLoader />;
  if (!me.data) return <Navigate to="/signin" replace state={{ from: location.pathname }} />;
  return <Outlet />;
}
