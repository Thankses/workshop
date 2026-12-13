const LOCAL_API = "http://127.0.0.1:8000";
const VERCEL_API = "https://workshop-thankses.vercel.app";

export function apiUpstream(): string {
  const value = process.env.API_UPSTREAM?.trim();
  if (value) {
    return value.replace(/\/$/, "");
  }
  if (process.env.VERCEL) {
    return VERCEL_API;
  }
  return LOCAL_API;
}
