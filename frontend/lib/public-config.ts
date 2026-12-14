import type { FirebaseConfig } from "./firebase";

function env(...names: string[]): string {
  for (const name of names) {
    const value = process.env[name]?.trim();
    if (value) {
      return value;
    }
  }
  return "";
}

export function firebasePublicConfig(): FirebaseConfig | null {
  const apiKey = env("FIREBASE_WEB_API_KEY", "NEXT_PUBLIC_FIREBASE_API_KEY") || "AIzaSyDAt_-m55X85U7xAjuwHnir-IgR1qudYpQ";
  const authDomain = env("FIREBASE_AUTH_DOMAIN", "NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN") || "workshop-4dfb3.firebaseapp.com";
  const projectId = env("FIREBASE_PROJECT_ID", "NEXT_PUBLIC_FIREBASE_PROJECT_ID") || "workshop-4dfb3";
  if (!apiKey || !authDomain || !projectId) {
    return null;
  }
  return { apiKey, authDomain, projectId };
}

export function appleSignInEnabled(): boolean {
  return process.env.APPLE_SIGN_IN_ENABLED === "true";
}
