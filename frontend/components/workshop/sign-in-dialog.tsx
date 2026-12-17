"use client";

import { FirebaseError } from "firebase/app";
import {
  getAuth,
  GoogleAuthProvider,
  OAuthProvider,
  signInWithPopup,
  signInWithRedirect,
  type AuthProvider,
  type User,
} from "firebase/auth";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { AdminSignIn } from "../admin-sign-in";
import { api, ApiError } from "../../lib/api";
import { firebaseApp, type FirebaseConfig } from "../../lib/firebase";
import { GoogleIcon } from "./icons";

const EMAIL_KEY = "thankses.emailForSignIn";

function signInMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  if (error instanceof FirebaseError) {
    if (error.code === "auth/unauthorized-domain") {
      return "This website is not authorised for Google sign-in.";
    }
    if (error.code === "auth/operation-not-allowed") {
      return "Google sign-in is not enabled.";
    }
    if (error.code === "auth/invalid-api-key") {
      return "Google sign-in is misconfigured.";
    }
    if (error.code === "auth/network-request-failed") {
      return "Network error during sign-in. Try again.";
    }
  }
  if (error instanceof FirebaseError) {
    return `Sign-in did not finish (${error.code}).`;
  }
  return "Sign-in did not finish. Try again.";
}

export function SignInDialog({
  config,
  appleEnabled,
  nextPath,
  onClose,
  embedded,
  allowAdmin = false,
  allowEmail = true,
}: {
  config: FirebaseConfig | null;
  appleEnabled: boolean;
  nextPath: string;
  onClose?: () => void;
  embedded?: boolean;
  allowAdmin?: boolean;
  allowEmail?: boolean;
}) {
  const router = useRouter();
  const [emailOpen, setEmailOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape" && onClose && !embedded) {
        onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose, embedded]);

  async function establish(user: User) {
    const idToken = await user.getIdToken();
    await api("/auth/session", { method: "POST", body: JSON.stringify({ id_token: idToken }) });
    if (embedded) {
      window.location.assign(nextPath.startsWith("/") ? nextPath : "/host");
      return;
    }
    onClose?.();
    router.push(nextPath);
    router.refresh();
  }

  async function providerSignIn(provider: AuthProvider) {
    if (!config) {
      return;
    }
    setBusy(true);
    setMessage("");
    const auth = getAuth(firebaseApp(config));
    try {
      const credential = await signInWithPopup(auth, provider);
      await establish(credential.user);
    } catch (error) {
      if (error instanceof FirebaseError && error.code === "auth/popup-blocked") {
        await signInWithRedirect(auth, provider);
        return;
      }
      if (error instanceof FirebaseError && error.code === "auth/popup-closed-by-user") {
        setBusy(false);
        return;
      }
      setMessage(signInMessage(error));
      setBusy(false);
    }
  }

  async function sendLink() {
    if (!config) {
      return;
    }
    if (!email.trim()) {
      setMessage("Enter your email");
      return;
    }
    setBusy(true);
    setMessage("");
    try {
      window.localStorage.setItem(EMAIL_KEY, email.trim());
      await api("/auth/email-link", {
        method: "POST",
        body: JSON.stringify({ email, next: nextPath }),
      });
      setMessage("Check your email for a sign-in link.");
    } catch (error) {
      setMessage(signInMessage(error));
    } finally {
      setBusy(false);
    }
  }

  const controls = (
    <>
      {config ? (
          <>
            <button className="btn line signbtn" type="button" disabled={busy} onClick={() => providerSignIn(new GoogleAuthProvider())}>
              <GoogleIcon />
              Continue with Google
            </button>
            {appleEnabled ? (
              <button
                className="btn line signbtn"
                type="button"
                disabled={busy}
                onClick={() => providerSignIn(new OAuthProvider("apple.com"))}
              >
                Continue with Apple
              </button>
            ) : null}
            {allowEmail ? (
            <button className="btn line signbtn" type="button" onClick={() => setEmailOpen(true)}>
              <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M3 6h18v12H3zM3 7l9 6 9-6" />
              </svg>
              Continue with Email
            </button>
            ) : null}
            {allowEmail && emailOpen ? (
              <div id="emailForm">
                <label className="field">
                  <span>Email</span>
                  <input
                    type="email"
                    required
                    placeholder="you@example.com"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    style={{ width: "100%", padding: "8px 0", outline: 0 }}
                  />
                </label>
                <button type="button" className="btn dark" disabled={busy} onClick={sendLink}>
                  Continue
                </button>
              </div>
            ) : null}
          </>
        ) : (
          <p className="fine">Google and email sign-in are not configured on this server.</p>
        )}
      {allowAdmin ? <AdminSignIn nextPath={nextPath} variant="dialog" /> : null}
      {message ? <p className="fine">{message}</p> : null}
    </>
  );

  if (embedded) {
    return (
      <div style={{ alignSelf: "stretch", display: "flex", flexDirection: "column", gap: 12 }}>{controls}</div>
    );
  }

  return (
    <div className="veil" id="signin" role="dialog" aria-modal="true" aria-label="Sign in">
      <div className="dialog small">
        <div className="dhead" style={{ alignSelf: "stretch" }}>
          <b>Sign in to continue</b>
          <button className="close" data-act="shut" aria-label="Close" type="button" onClick={onClose}>
            ×
          </button>
        </div>
        {controls}
      </div>
    </div>
  );
}
