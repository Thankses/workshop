import type { FirebaseConfig } from "./firebase";

export function firebasePublicConfig(): FirebaseConfig | null {
  const apiKey = process.env.FIREBASE_WEB_API_KEY ?? "";
  const authDomain = process.env.FIREBASE_AUTH_DOMAIN ?? "";
  const projectId = process.env.FIREBASE_PROJECT_ID ?? "";
  if (!apiKey || !authDomain || !projectId) {
    return null;
  }
  return { apiKey, authDomain, projectId };
}

export function appleSignInEnabled(): boolean {
  return process.env.APPLE_SIGN_IN_ENABLED === "true";
}
