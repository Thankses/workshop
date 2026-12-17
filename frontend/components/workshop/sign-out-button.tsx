"use client";

import { api, clearCsrf } from "../../lib/api";

export function SignOutButton({ className = "signlabel" }: { className?: string }) {
  async function signOut() {
    try {
      await api("/auth/sign-out", { method: "POST" });
    } catch {
      // Reload anyway so the page drops the signed-in session.
    }
    clearCsrf();
    window.location.reload();
  }

  return (
    <button className={className} type="button" onClick={() => void signOut()}>
      Log out
    </button>
  );
}
