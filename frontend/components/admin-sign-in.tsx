"use client";

import { useState, type FormEvent } from "react";

import { ApiError, api } from "../lib/api";
import { adminPath, isAdminHref } from "../lib/admin-path";

export function AdminSignIn({
  nextPath,
  variant,
}: {
  nextPath: string;
  variant: "dialog" | "page";
}) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await api("/auth/admin", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      const dest = isAdminHref(nextPath) ? nextPath : adminPath();
      window.location.assign(dest);
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : "Admin sign-in did not finish. Try again.");
      setBusy(false);
    }
  }

  if (variant === "page") {
    return (
      <form className="flex w-full max-w-md flex-col gap-3" onSubmit={(event) => void submit(event)}>
        <p className="text-sm font-semibold">Admin</p>
        <label className="flex flex-col gap-1 text-sm font-medium">
          Admin id
          <input
            required
            value={username}
            autoComplete="username"
            placeholder="admin"
            onChange={(event) => setUsername(event.target.value)}
            className="border-b border-line bg-transparent py-2 outline-none"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm font-medium">
          Password
          <input
            required
            type="password"
            value={password}
            autoComplete="current-password"
            onChange={(event) => setPassword(event.target.value)}
            className="border-b border-line bg-transparent py-2 outline-none"
          />
        </label>
        <button
          type="submit"
          disabled={busy}
          className="inline-flex min-h-14 items-center justify-center rounded-full bg-ink px-6 text-[15px] font-semibold text-white disabled:opacity-60"
        >
          Sign in to admin
        </button>
        {message ? <p className="text-sm text-mute">{message}</p> : null}
      </form>
    );
  }

  return (
    <form onSubmit={(event) => void submit(event)} style={{ alignSelf: "stretch" }}>
      <p className="fine" style={{ marginBottom: 8 }}>
        Admin
      </p>
      <label className="field">
        <span>Admin id</span>
        <input
          required
          value={username}
          autoComplete="username"
          placeholder="admin"
          onChange={(event) => setUsername(event.target.value)}
        />
      </label>
      <label className="field">
        <span>Password</span>
        <input
          required
          type="password"
          value={password}
          autoComplete="current-password"
          onChange={(event) => setPassword(event.target.value)}
        />
      </label>
      <button type="submit" className="btn dark" disabled={busy}>
        Sign in to admin
      </button>
      {message ? <p className="fine">{message}</p> : null}
    </form>
  );
}
