"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type MouseEvent, type ReactNode } from "react";

import type { FirebaseConfig } from "../../lib/firebase";
import { SignInDialog } from "./sign-in-dialog";

export function WorkshopFrame({
  children,
  cancelled,
  banner,
  signedIn,
  config,
  appleEnabled,
  nextPath,
}: {
  children: ReactNode;
  cancelled: boolean;
  banner: string | null;
  signedIn: boolean;
  config: FirebaseConfig | null;
  appleEnabled: boolean;
  nextPath: string;
}) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    if (!toast) {
      return;
    }
    const timer = window.setTimeout(() => setToast(null), 3200);
    return () => window.clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    const id = window.location.hash.replace("#", "");
    if (!id) {
      return;
    }
    document.querySelector(`[data-sec="${CSS.escape(id)}"]`)?.scrollIntoView({ block: "start" });
  }, []);

  function onClick(event: MouseEvent<HTMLDivElement>) {
    const target = event.target;
    if (!(target instanceof Element)) {
      return;
    }
    const jump = target.closest("[data-jump]");
    if (jump instanceof HTMLElement && jump.dataset.jump) {
      document.querySelector(`[data-sec="${CSS.escape(jump.dataset.jump)}"]`)?.scrollIntoView({ block: "start" });
    }
    const group = target.closest("[data-wagroup]");
    if (group instanceof HTMLAnchorElement && (group.getAttribute("href") === "#" || group.getAttribute("href") === "")) {
      event.preventDefault();
      setToast("WhatsApp group link coming soon");
    }
    const actor = target.closest("[data-act]");
    if (!(actor instanceof HTMLElement) || !actor.dataset.act) {
      return;
    }
    const act = actor.dataset.act;
    if (act === "signin") {
      if (signedIn) {
        router.push("/account");
      } else {
        setOpen(true);
      }
    }
    if (act === "copyev") {
      const text = actor.dataset.copy ?? "";
      const done = () => setToast("Event details copied");
      if (navigator.clipboard) {
        navigator.clipboard.writeText(text).then(done, () => setToast(text));
      } else {
        setToast(text);
      }
    }
    if (act === "open") {
      document.getElementById("register")?.classList.add("sheet");
    }
    if (act === "close") {
      document.getElementById("register")?.classList.remove("sheet");
    }
  }

  return (
    <div id="app" className={cancelled ? "cx" : undefined} onClick={onClick}>
      {banner ? (
        <div className="nbar">
          <b>Event cancelled</b> · {banner}
        </div>
      ) : null}
      {children}
      {open ? (
        <SignInDialog config={config} appleEnabled={appleEnabled} nextPath={nextPath} onClose={() => setOpen(false)} />
      ) : null}
      {toast ? (
        <div className="toast" role="status">
          {toast}
        </div>
      ) : null}
    </div>
  );
}
