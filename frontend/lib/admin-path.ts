export function adminSegment(): string {
  const raw = (process.env.NEXT_PUBLIC_ADMIN_PATH || "admin").trim().replace(/^\/+|\/+$/g, "");
  return raw || "admin";
}

export function adminPath(sub = ""): string {
  const base = `/${adminSegment()}`;
  const extra = sub.replace(/^\/+/, "");
  return extra ? `${base}/${extra}` : base;
}

export function isAdminHref(path: string): boolean {
  const base = adminPath();
  return path === base || path.startsWith(`${base}/`);
}
