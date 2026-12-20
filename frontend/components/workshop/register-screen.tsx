"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type MouseEvent } from "react";

import { ApiError, api } from "../../lib/api";
import type { FirebaseConfig } from "../../lib/firebase";
import type { WorkshopPage } from "../../lib/workshop";
import { Brand, Details, Dock, EarlyNote, Face, Facts, Footer, ShareBlock, Socials } from "./pieces";
import { SignInDialog } from "./sign-in-dialog";
import { SignOutButton } from "./sign-out-button";

type CheckoutOrder = {
  registration_id: string;
  order_id: string;
  amount: number;
  currency: string;
  key_id: string;
  already_registered: boolean;
};

type RazorpaySuccess = {
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
};

type RazorpayCheckout = {
  open: () => void;
  on: (event: string, handler: () => void) => void;
};

declare global {
  interface Window {
    Razorpay?: new (options: Record<string, unknown>) => RazorpayCheckout;
  }
}

function loadCheckout(): Promise<void> {
  if (window.Razorpay) {
    return Promise.resolve();
  }
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.onload = () => resolve();
    script.onerror = () => reject(new Error("Payment checkout could not be loaded"));
    document.body.appendChild(script);
  });
}

function Countdown({ startsAt }: { startsAt: string }) {
  const [label, setLabel] = useState("Countdown opens 24h before");
  useEffect(() => {
    const tick = () => {
      const remaining = new Date(startsAt).getTime() - Date.now();
      if (remaining <= 0) {
        setLabel("Live now");
        return;
      }
      if (remaining > 86_400_000) {
        setLabel("Countdown opens 24h before");
        return;
      }
      const pad = (value: number) => String(Math.floor(value)).padStart(2, "0");
      setLabel(`${pad(remaining / 3_600_000)}:${pad((remaining / 60_000) % 60)}:${pad((remaining / 1000) % 60)} left`);
    };
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [startsAt]);
  return <span id="countdown">{label}</span>;
}

export function RegisterScreen({
  workshop,
  plan,
  config,
  appleEnabled,
}: {
  workshop: WorkshopPage;
  plan: string | null;
  config: FirebaseConfig | null;
  appleEnabled: boolean;
}) {
  const router = useRouter();
  const earlyAvailable = workshop.early_open;
  const signedIn = Boolean(workshop.viewer);
  const [fee, setFee] = useState<"early" | "standard">(earlyAvailable && plan !== "standard" ? "early" : "standard");
  const [sheet, setSheet] = useState(signedIn || plan === "early" || plan === "standard");
  const [busy, setBusy] = useState(false);
  const [paying, setPaying] = useState<"confirming" | "success" | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const selected = fee === "early" && earlyAvailable ? workshop.prices.early : workshop.prices.standard;
  const registration = workshop.viewer?.registration_id;
  const registerNext = `${workshop.paths.register}?plan=${fee === "early" && earlyAvailable ? "early" : "standard"}`;

  useEffect(() => {
    if (!toast) {
      return;
    }
    const timer = window.setTimeout(() => setToast(null), 3200);
    return () => window.clearTimeout(timer);
  }, [toast]);

  function chooseEarly() {
    if (!earlyAvailable) {
      setFee("standard");
      setToast(`Early bird ended on ${workshop.early_day}`);
      return;
    }
    setFee("early");
  }

  async function startCheckout() {
    const name = (document.getElementById("name") as HTMLInputElement | null)?.value ?? "";
    const email = (document.getElementById("mail") as HTMLInputElement | null)?.value ?? "";
    const phone = (document.getElementById("phone") as HTMLInputElement | null)?.value ?? "";
    const feature = (document.getElementById("feature") as HTMLInputElement | null)?.checked ?? false;
    if (!phone.trim()) {
      setToast("Enter a valid phone");
      return;
    }
    setBusy(true);
    try {
      const order = await api<CheckoutOrder>("/registrations", {
        method: "POST",
        body: JSON.stringify({
          slug: workshop.slug,
          plan: fee === "early" && earlyAvailable ? "early" : "standard",
          name,
          email,
          phone,
          feature,
        }),
      });
      if (order.already_registered) {
        router.push(`/registrations/${order.registration_id}`);
        return;
      }
      await loadCheckout();
      const Checkout = window.Razorpay;
      if (!Checkout) {
        throw new Error("Payment checkout could not be loaded");
      }
      const checkout = new Checkout({
        key: order.key_id,
        amount: order.amount,
        currency: order.currency,
        name: "Thankses",
        description: workshop.title,
        order_id: order.order_id,
        prefill: {
          name,
          email,
          ...(phone.trim() ? { contact: phone } : {}),
        },
        notes: { registration_id: order.registration_id },
        handler: (response: RazorpaySuccess) => {
          setPaying("confirming");
          void api<{ registration_id: string; status?: string }>("/payments/verify", {
            method: "POST",
            body: JSON.stringify({
              registration_id: order.registration_id,
              razorpay_order_id: response.razorpay_order_id,
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_signature: response.razorpay_signature,
            }),
          })
            .then((result) => {
              if (result.status === "pending") {
                setPaying(null);
                setToast("We're still confirming your payment. You can stay on this page.");
                return;
              }
              if (result.status === "refund_due") {
                setPaying(null);
                setToast("Payment received. We'll review it and refund if a seat isn't available.");
                return;
              }
              setPaying("success");
              window.setTimeout(() => router.push(`/registrations/${order.registration_id}`), 900);
            })
            .catch((error: unknown) => {
              setPaying(null);
              setToast(error instanceof Error ? error.message : "That payment could not be verified");
            });
        },
        modal: {
          ondismiss: () => setPaying(null),
        },
      });
      checkout.on("payment.failed", () => {
        setPaying(null);
        setToast("Payment failed. You can try again.");
      });
      checkout.open();
    } catch (error) {
      setPaying(null);
      setToast(error instanceof ApiError ? error.message : error instanceof Error ? error.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  function onPay(event: MouseEvent<HTMLButtonElement>) {
    event.preventDefault();
    event.stopPropagation();
    const form = event.currentTarget.form;
    if (form && !form.reportValidity()) {
      return;
    }
    if (!workshop.viewer) {
      return;
    }
    if (registration) {
      router.push(`/registrations/${registration}`);
      return;
    }
    void startCheckout();
  }

  return (
    <section className={sheet ? "screen sheet" : "screen"} id="register">
      <header>
        <Brand workshop={workshop} />
        <nav className="top">
          <span className="quiet">Early bird ends {workshop.early_day}</span>
          {workshop.viewer ? <SignOutButton /> : null}
        </nav>
      </header>
      <main>
        <div className="info">
          {workshop.badge ? (
            <div className="badge">
              <span className="over">{workshop.badge}</span>
              <a className="perks" href={workshop.paths.helps}>
                Internship prep · Product building · Interview prep →
              </a>
            </div>
          ) : null}
          <h1 className="hero">
            <em>{workshop.hero.accent}</em>
            {workshop.hero.register === "seed" ? (
              <>
                <span>
                  Claude.ai, <br className="m" />
                  Claude Code
                </span>
                <span>& Claude Ship</span>
              </>
            ) : (
              workshop.hero.landing_lines.map((line) => <span key={line}>{line}</span>)
            )}
            <small>
              with <b>{workshop.host.name}</b>
              <span className="exp">{workshop.host.role_line}</span>
            </small>
          </h1>
          <Facts workshop={workshop} />
          <div className="host">
            <a className="portrait" href={workshop.paths.appreciate} aria-label={`View ${workshop.host.first_name}’s profile`}>
              <Face host={workshop.host} />
            </a>
            <div className="who">
              <b>{workshop.host.name}</b>
              <span>{workshop.host.headline}</span>
            </div>
            <Socials host={workshop.host} appreciate={workshop.paths.appreciate} />
          </div>
          <button className="text" data-jump="sessions" type="button">
            See what’s inside
          </button>
        </div>
        <div className="pay">
          <div className="head">
            <div>
              <h2>Reserve your seat</h2>
              <div className="price">
                <span data-amt="sel">{selected}</span>
                <small>incl. GST</small>
              </div>
            </div>
            <button className="close x" type="button" aria-label="Close" onClick={() => setSheet(false)}>
              ×
            </button>
          </div>
          <div className="deadline">
            <span>LIMITED EARLY BIRD SEATS</span>
            <span>ENDS ON: {workshop.early_banner}</span>
          </div>
          <form id="payForm" onSubmit={(event) => event.preventDefault()}>
            <div className="plans" role="group" aria-label="Choose your price">
              <button type="button" data-fee="199" aria-pressed={fee === "early"} onClick={chooseEarly}>
                Early Bird <b>{workshop.prices.early}</b>
              </button>
              <button type="button" data-fee="249" aria-pressed={fee !== "early"} onClick={() => setFee("standard")}>
                Standard <b>{workshop.prices.standard}</b>
              </button>
            </div>
            {signedIn && fee === "early" && earlyAvailable ? (
              <label className="opt" id="featureRow">
                <input type="checkbox" id="feature" />
                <span>Feature my profile and testimonial. Optional, and I can withdraw it.</span>
              </label>
            ) : null}
            {signedIn ? (
              <>
                <label className="field">
                  <span>Full name</span>
                  <input
                    id="name"
                    required
                    autoComplete="off"
                    placeholder="Rohan Kulkarni"
                    defaultValue={workshop.viewer?.name ?? ""}
                  />
                </label>
                <label className="field">
                  <span>Email</span>
                  <input
                    id="mail"
                    type="email"
                    required
                    readOnly
                    autoComplete="off"
                    placeholder="rohan@studio.in"
                    defaultValue={workshop.viewer?.email ?? ""}
                  />
                </label>
                <label className="field">
                  <span>Phone</span>
                  <input
                    id="phone"
                    type="tel"
                    required
                    autoComplete="off"
                    placeholder="+91 98765 43210"
                    defaultValue={workshop.viewer?.phone ?? ""}
                  />
                </label>
                {registration ? (
                  <a className="btn red" id="payBtn" href={`/registrations/${registration}`}>
                    View your confirmation →
                  </a>
                ) : (
                  <button
                    type="button"
                    className="btn red"
                    id="payBtn"
                    disabled={busy || paying !== null}
                    onClick={onPay}
                  >
                    Pay {selected} via Razorpay
                  </button>
                )}
              </>
            ) : (
              <SignInDialog
                embedded
                config={config}
                appleEnabled={appleEnabled}
                nextPath={registerNext}
                allowEmail={false}
              />
            )}
          </form>
          <p className="fine">
            UPI · Cards · NetBanking
            {workshop.checkout_test_mode ? (
              <>
                <br />
                Test mode, no real money
              </>
            ) : null}
            <br />
            <Countdown startsAt={workshop.when.starts_at} />
            <br />
            By paying, you agree to the{" "}
            <button type="button" className="tc" data-jump="terms">
              Terms and Conditions
            </button>
          </p>
        </div>
      </main>
      <Details workshop={workshop} terms />
      <ShareBlock workshop={workshop} />
      <Footer workshop={workshop} />
      <div id="scrim" onClick={() => setSheet(false)} />
      <Dock>
        <button className="btn red reg" type="button" onClick={() => setSheet(true)}>
          <small className="dl">
            <span>LIMITED EARLY BIRD SEATS</span>
            <span>ENDS ON: {workshop.early_banner}</span>
          </small>
          <span className="cta">
            Reserve your seat
            <b className="pr">
              {fee === "early" && earlyAvailable ? (
                <>
                  <s>{workshop.prices.standard}</s>
                  <span>{workshop.prices.early}</span>
                </>
              ) : (
                <span>{selected}</span>
              )}
            </b>
          </span>
        </button>
        <EarlyNote workshop={workshop} />
      </Dock>
      {paying ? (
        <div className="veil" role="status">
          <div className="dialog small">
            <div className={paying === "success" ? "tick" : "spin"}>{paying === "success" ? "✓" : ""}</div>
            <b>{paying === "success" ? "Payment successful" : `Confirming your ${selected} payment…`}</b>
          </div>
        </div>
      ) : null}
      {toast ? (
        <div className="toast" role="status">
          {toast}
        </div>
      ) : null}
    </section>
  );
}
