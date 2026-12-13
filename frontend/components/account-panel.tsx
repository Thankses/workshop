"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { z } from "zod";

import { api, ApiError, clearCsrf, type Profile } from "../lib/api";

const profileSchema = z.object({
  name: z.string().trim().min(1, "Enter your name").max(80),
  phone_e164: z.string(),
});

type Registration = {
  id: string;
  title: string;
  status: string;
  plan: string;
};

type ThanksItem = {
  id: string;
  host_name: string;
  kind: string;
  status: string;
};

type SubscriptionItem = {
  id: string;
  host_name: string;
  status: string;
  plan_amount_paise: number;
};

export function AccountPanel() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [ready, setReady] = useState(false);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [message, setMessage] = useState("");
  const [registrations, setRegistrations] = useState<Registration[]>([]);
  const [thanks, setThanks] = useState<ThanksItem[]>([]);
  const [subscriptions, setSubscriptions] = useState<SubscriptionItem[]>([]);
  const router = useRouter();
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [confirmText, setConfirmText] = useState("");

  useEffect(() => {
    let cancel = false;
    api<Profile>("/me")
      .then(async (loaded) => {
        if (cancel) {
          return;
        }
        setProfile(loaded);
        setName(loaded.name);
        setPhone(loaded.phone_e164 ?? "");
        const [regs, notes, subs] = await Promise.all([
          api<{ registrations: Registration[] }>("/me/registrations"),
          api<{ thanks: ThanksItem[] }>("/me/thanks"),
          api<{ subscriptions: SubscriptionItem[] }>("/me/subscriptions"),
        ]);
        if (cancel) {
          return;
        }
        setRegistrations(regs.registrations);
        setThanks(notes.thanks);
        setSubscriptions(subs.subscriptions);
      })
      .catch((error: unknown) => {
        if (!cancel && !(error instanceof ApiError && error.code === "unauthorized")) {
          setMessage(error instanceof ApiError ? error.message : "Account could not be loaded.");
        }
      })
      .finally(() => {
        if (!cancel) {
          setReady(true);
        }
      });
    return () => {
      cancel = true;
    };
  }, []);

  async function save(event: FormEvent) {
    event.preventDefault();
    const parsed = profileSchema.safeParse({ name, phone_e164: phone });
    if (!parsed.success) {
      setMessage(parsed.error.issues[0]?.message ?? "Check the highlighted fields");
      return;
    }
    setMessage("");
    try {
      const updated = await api<Profile>("/me", {
        method: "PATCH",
        body: JSON.stringify({
          name: parsed.data.name,
          phone_e164: parsed.data.phone_e164.trim() === "" ? null : parsed.data.phone_e164,
        }),
      });
      setProfile(updated);
      setMessage("Saved.");
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : "Could not save.");
    }
  }

  async function signOut() {
    try {
      await api("/auth/sign-out", { method: "POST" });
      clearCsrf();
      window.location.assign("/signin");
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : "Could not sign out.");
    }
  }

  async function exportData() {
    try {
      await api("/me/export", { method: "POST" });
      setMessage("Export requested. We'll email it when delivery is ready.");
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : "Could not request an export.");
    }
  }

  async function deleteAccount(event: FormEvent) {
    event.preventDefault();
    try {
      await api("/me/delete", {
        method: "POST",
        body: JSON.stringify({ confirm: confirmText }),
      });
      clearCsrf();
      router.push("/signin");
      router.refresh();
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : "Could not close the account.");
    }
  }

  if (!ready) {
    return <p className="text-sm text-mute">Loading account…</p>;
  }
  if (!profile) {
    return (
      <p className="text-sm">
        <a className="font-semibold underline" href="/signin?next=/account">
          Sign in
        </a>{" "}
        to see your account.
      </p>
    );
  }

  return (
    <div className="flex w-full max-w-lg flex-col gap-8">
      <form className="flex flex-col gap-4" onSubmit={(event) => void save(event)}>
        <label className="flex flex-col gap-1 text-sm font-medium">
          Name
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            className="border-b border-line bg-transparent py-2 outline-none"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm font-medium">
          Email
          <input value={profile.email} readOnly className="border-b border-line bg-transparent py-2 text-mute outline-none" />
        </label>
        <label className="flex flex-col gap-1 text-sm font-medium">
          Phone
          <input
            value={phone}
            placeholder="+91"
            onChange={(event) => setPhone(event.target.value)}
            className="border-b border-line bg-transparent py-2 outline-none"
          />
        </label>
        <p className="text-sm text-mute">Roles: {profile.roles.join(", ")}</p>
        <button
          type="submit"
          className="inline-flex min-h-12 w-fit items-center justify-center rounded-full bg-ink px-6 text-sm font-semibold text-white"
        >
          Save
        </button>
      </form>
      <Section
        title="Registrations"
        empty="No registrations yet."
        lines={registrations.map((item) => `${item.title} · ${item.plan} · ${item.status}`)}
      />
      <Section
        title="Thanks"
        empty="No thanks sent yet."
        lines={thanks.map((item) => `${item.host_name} · ${item.kind} · ${item.status}`)}
      />
      <Section
        title="Monthly gifts"
        empty="No monthly gifts."
        lines={subscriptions.map(
          (item) => `${item.host_name} · ${item.status} · ₹${item.plan_amount_paise / 100}`,
        )}
      />
      <div className="flex flex-wrap gap-3">
        <button type="button" className="text-sm font-semibold underline" onClick={() => void signOut()}>
          Sign out
        </button>
        <button type="button" className="text-sm font-semibold underline" onClick={() => void exportData()}>
          Export my data
        </button>
        <button type="button" className="text-sm font-semibold text-brand underline" onClick={() => setConfirmDelete(true)}>
          Delete account
        </button>
      </div>
      {confirmDelete ? (
        <form className="flex flex-col gap-3" onSubmit={(event) => void deleteAccount(event)}>
          <label className="flex flex-col gap-1 text-sm">
            Type delete to close this account
            <input
              value={confirmText}
              onChange={(event) => setConfirmText(event.target.value)}
              className="border-b border-line bg-transparent py-2 outline-none"
            />
          </label>
          <button type="submit" className="w-fit text-sm font-semibold text-brand underline">
            Close account
          </button>
        </form>
      ) : null}
      {message ? <p className="text-sm text-mute">{message}</p> : null}
    </div>
  );
}

function Section({ title, empty, lines }: { title: string; empty: string; lines: string[] }) {
  return (
    <section className="flex flex-col gap-2">
      <h2 className="text-sm font-semibold tracking-wide text-mute uppercase">{title}</h2>
      {lines.length === 0 ? (
        <p className="text-sm">{empty}</p>
      ) : (
        <ul className="flex flex-col gap-1 text-sm">
          {lines.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      )}
    </section>
  );
}
