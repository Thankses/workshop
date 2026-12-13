"use client";

import { FirebaseError } from "firebase/app";
import {
  getAuth,
  getRedirectResult,
  GoogleAuthProvider,
  isSignInWithEmailLink,
  OAuthProvider,
  signInWithEmailLink,
  signInWithPopup,
  signInWithRedirect,
  type AuthProvider,
  type User,
} from "firebase/auth";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";

import { api, ApiError, type Profile } from "../lib/api";
import { firebaseApp, type FirebaseConfig } from "../lib/firebase";

const EMAIL_KEY = "thankses.emailForSignIn";

type Props = {
  config: FirebaseConfig;
  appleEnabled: boolean;
  mode: "start" | "finish";
  nextPath: string;
};

export function SignInForm({ config, appleEnabled, mode, nextPath }: Props) {
  const router = useRouter();
  const [emailOpen, setEmailOpen] = useState(mode === "finish");
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const auth = getAuth(firebaseApp(config));
    let cancel = false;
    const establish = async (user: User) => {
      setBusy(true);
      try {
        const idToken = await user.getIdToken();
        await api<{ user: Profile }>("/auth/session", {
          method: "POST",
          body: JSON.stringify({ id_token: idToken }),
        });
        router.push(nextPath);
        router.refresh();
      } catch (error) {
        if (!cancel) {
          setMessage(error instanceof ApiError ? error.message : "Sign-in did not finish. Try again.");
        }
      } finally {
        if (!cancel) {
          setBusy(false);
        }
      }
    };
    const finish = async () => {
      if (mode === "finish" && isSignInWithEmailLink(auth, window.location.href)) {
        const stored = readEmail();
        if (!stored) {
          setMessage("Enter the email address you used, then continue.");
          return;
        }
        setEmail(stored);
        setBusy(true);
        try {
          const credential = await signInWithEmailLink(auth, stored, window.location.href);
          window.localStorage.removeItem(EMAIL_KEY);
          await establish(credential.user);
        } catch {
          if (!cancel) {
            setMessage("This sign-in link is missing or expired.");
          }
        } finally {
          if (!cancel) {
            setBusy(false);
          }
        }
        return;
      }
      const redirected = await getRedirectResult(auth);
      if (!cancel && redirected?.user) {
        await establish(redirected.user);
      }
    };
    finish().catch(() => {
      if (!cancel) {
        setMessage("Sign-in did not finish. Try again.");
      }
    });
    return () => {
      cancel = true;
    };
  }, [config, mode, nextPath, router]);

  async function providerSignIn(provider: AuthProvider) {
    setBusy(true);
    setMessage("");
    const auth = getAuth(firebaseApp(config));
    try {
      const credential = await signInWithPopup(auth, provider);
      const idToken = await credential.user.getIdToken();
      await api("/auth/session", {
        method: "POST",
        body: JSON.stringify({ id_token: idToken }),
      });
      router.push(nextPath);
      router.refresh();
    } catch (error) {
      if (error instanceof FirebaseError && error.code === "auth/popup-blocked") {
        await signInWithRedirect(auth, provider);
        return;
      }
      if (error instanceof FirebaseError && error.code === "auth/popup-closed-by-user") {
        return;
      }
      setMessage(error instanceof ApiError ? error.message : "Sign-in did not finish. Try again.");
    } finally {
      setBusy(false);
    }
  }

  async function sendEmail(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    const auth = getAuth(firebaseApp(config));
    if (mode === "finish" && isSignInWithEmailLink(auth, window.location.href)) {
      try {
        const credential = await signInWithEmailLink(auth, email.trim(), window.location.href);
        window.localStorage.removeItem(EMAIL_KEY);
        const idToken = await credential.user.getIdToken();
        await api("/auth/session", {
          method: "POST",
          body: JSON.stringify({ id_token: idToken }),
        });
        router.push(nextPath);
        router.refresh();
      } catch (error) {
        setMessage(error instanceof ApiError ? error.message : "This sign-in link is missing or expired.");
      } finally {
        setBusy(false);
      }
      return;
    }
    try {
      window.localStorage.setItem(EMAIL_KEY, email.trim());
      await api("/auth/email-link", {
        method: "POST",
        body: JSON.stringify({ email, next: nextPath }),
      });
      setMessage("Check your email for a sign-in link.");
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : "Email sign-in is not available right now.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex w-full max-w-md flex-col gap-3">
      {mode === "start" ? (
        <>
          <button
            type="button"
            className="inline-flex min-h-14 items-center justify-center gap-3 rounded-full bg-white px-6 text-[15px] font-semibold shadow-[inset_0_0_0_1px_var(--color-line)] disabled:opacity-60"
            disabled={busy}
            onClick={() => void providerSignIn(new GoogleAuthProvider())}
          >
            <GoogleMark />
            Continue with Google
          </button>
          {appleEnabled ? (
            <button
              type="button"
              className="inline-flex min-h-14 items-center justify-center gap-3 rounded-full bg-white px-6 text-[15px] font-semibold shadow-[inset_0_0_0_1px_var(--color-line)] disabled:opacity-60"
              disabled={busy}
              onClick={() => void providerSignIn(new OAuthProvider("apple.com"))}
            >
              Continue with Apple
            </button>
          ) : null}
          <button
            type="button"
            className="inline-flex min-h-14 items-center justify-center rounded-full bg-white px-6 text-[15px] font-semibold shadow-[inset_0_0_0_1px_var(--color-line)]"
            onClick={() => setEmailOpen(true)}
          >
            Continue with Email
          </button>
        </>
      ) : null}
      {emailOpen ? (
        <form className="mt-2 flex flex-col gap-3" onSubmit={(event) => void sendEmail(event)}>
          <label className="flex flex-col gap-1 text-sm font-medium">
            Email
            <input
              type="email"
              required
              value={email}
              placeholder="you@example.com"
              autoComplete="email"
              onChange={(event) => setEmail(event.target.value)}
              className="border-b border-line bg-transparent py-2 outline-none"
            />
          </label>
          <button
            type="submit"
            disabled={busy}
            className="inline-flex min-h-14 items-center justify-center rounded-full bg-ink px-6 text-[15px] font-semibold text-white disabled:opacity-60"
          >
            Continue
          </button>
        </form>
      ) : null}
      {message ? <p className="text-sm text-mute">{message}</p> : null}
    </div>
  );
}

function readEmail(): string {
  try {
    return window.localStorage.getItem(EMAIL_KEY) ?? "";
  } catch {
    return "";
  }
}

function GoogleMark() {
  return (
    <svg className="h-4 w-4" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fill="#4285F4"
        d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17z"
      />
      <path
        fill="#34A853"
        d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.11-6.72-4.96H1.29v3.14C3.26 21.3 7.31 24 12 24z"
      />
      <path
        fill="#FBBC05"
        d="M5.28 14.24c-.24-.72-.38-1.49-.38-2.24s.14-1.52.38-2.24V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.99-3.14z"
      />
      <path
        fill="#EA4335"
        d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.99 3.14c.95-2.85 3.6-4.96 6.72-4.96z"
      />
    </svg>
  );
}
