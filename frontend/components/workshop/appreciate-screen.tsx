"use client";

import { useEffect, useState } from "react";

import { ApiError, api } from "../../lib/api";
import type { WorkshopPage } from "../../lib/workshop";
import { HeartIcon, StarIcon } from "./icons";
import { Face, Socials, ThanksCount } from "./pieces";

const CHIPS = [
  "Clear explanations",
  "Practical demos",
  "Patient",
  "Great Q&A",
  "Helpful starter kit",
  "Actionable tips",
];

const GIFTS = [
  { label: "Coffee", amount: "₹199", paise: 19900 },
  { label: "Pizza", amount: "₹499", paise: 49900 },
  { label: "Generous", amount: "₹999", paise: 99900 },
];

export function AppreciateScreen({
  workshop,
  mode,
  backHref,
}: {
  workshop: WorkshopPage;
  mode: "thanks" | "feedback";
  backHref: string;
}) {
  const [stars, setStars] = useState(0);
  const [chips, setChips] = useState<string[]>([]);
  const [gift, setGift] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [customAmount, setCustomAmount] = useState("");
  const [monthly, setMonthly] = useState(false);
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [thanksLabel, setThanksLabel] = useState(workshop.host.thanks_label);
  const feedback = mode === "feedback";
  const host = workshop.host;
  const links = [host.linkedin, host.github, host.x, host.youtube, host.website].some(Boolean);

  useEffect(() => {
    if (!toast) {
      return;
    }
    const timer = window.setTimeout(() => setToast(null), 3200);
    return () => window.clearTimeout(timer);
  }, [toast]);

  async function sendThanks() {
    if (sent || busy) {
      return;
    }
    if (stars < 1) {
      setToast(feedback ? "Please rate the session to unlock your certificate" : "Add a star rating");
      return;
    }
    const selected = GIFTS.find((item) => item.label === gift);
    const customPaise = gift === "custom" ? Math.round(Number(customAmount) * 100) : null;
    setBusy(true);
    try {
      await api<{ id: string; status: string }>(`/hosts/${host.slug}/thanks`, {
        method: "POST",
        body: JSON.stringify({
          rating: stars,
          message,
          chips,
          gift: gift === "custom" ? "custom" : selected ? selected.label.toLowerCase() : null,
          amount_paise: selected?.paise ?? (customPaise && customPaise > 0 ? customPaise : null),
          monthly,
        }),
      });
      setSent(true);
      setThanksLabel((current) => {
        const count = Number.parseInt(current.replace(/\D/g, ""), 10);
        const next = Number.isFinite(count) ? count + 1 : 1;
        return `${next.toLocaleString("en-IN")} Thankses`;
      });
    } catch (error) {
      setToast(error instanceof ApiError ? error.message : error instanceof Error ? error.message : "Thanks could not be sent");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="screen" id="appreciate">
      <header>
        <a className="back" id="appBack" href={backHref}>
          ← Back
        </a>
        <a className="quiet" href={workshop.paths.register}>
          View workshop
        </a>
      </header>
      <main>
        <div className="me">
          <div className="portrait">
            <Face host={host} />
          </div>
          <div>
            <h1>{host.name}</h1>
            <p>{host.role_line}</p>
          </div>
          <div className="meta">
            <span className="count">
              <HeartIcon />
              <ThanksCount label={thanksLabel} />
            </span>
            {links ? <Socials host={host} appreciate={workshop.paths.appreciate} logo={false} /> : null}
          </div>
        </div>
        <form
          id="thanksForm"
          onSubmit={(event) => {
            event.preventDefault();
            void sendThanks();
          }}
        >
          <h2>{feedback ? "Your feedback matters" : `Appreciate ${host.first_name}`}</h2>
          <p className="fbnote" id="fbnote" hidden={!feedback}>
            Required to unlock your certificate. Please rate the session.
          </p>
          <div className="stars" role="group" aria-label="Rate the session">
            {[1, 2, 3, 4, 5].map((value) => (
              <button
                key={value}
                type="button"
                data-star={value}
                aria-label={`${value} stars`}
                className={value <= stars ? "on" : undefined}
                onClick={() => setStars(value)}
              >
                <StarIcon />
              </button>
            ))}
          </div>
          <textarea
            maxLength={200}
            aria-label="Appreciation message"
            placeholder="Write a few words of thanks"
            value={message}
            onChange={(event) => setMessage(event.target.value)}
          />
          <div className="chips">
            {CHIPS.map((chip) => (
              <button
                key={chip}
                type="button"
                aria-pressed={chips.includes(chip)}
                onClick={() =>
                  setChips((current) =>
                    current.includes(chip) ? current.filter((item) => item !== chip) : [...current, chip],
                  )
                }
              >
                {chip}
              </button>
            ))}
          </div>
          <details id="give">
            <summary>Appreciation Gift (Optional)</summary>
            <div className="tips">
              {GIFTS.map((item) => (
                <button
                  key={item.label}
                  type="button"
                  aria-pressed={gift === item.label}
                  onClick={() => setGift(item.label)}
                >
                  {item.label}
                  <b>{item.amount}</b>
                </button>
              ))}
              <button type="button" data-custom="" aria-pressed={gift === "custom"} onClick={() => setGift("custom")}>
                Custom<b>Any</b>
              </button>
            </div>
            <input
              type="number"
              id="custom"
              min={1}
              placeholder="Enter ₹ amount"
              aria-label="Custom amount"
              hidden={gift !== "custom"}
              value={customAmount}
              onChange={(event) => setCustomAmount(event.target.value)}
            />
            <label className="monthly">
              <input type="checkbox" checked={monthly} onChange={(event) => setMonthly(event.target.checked)} />
              Make it monthly · cancel anytime
            </label>
          </details>
          <button
            type="button"
            className={sent ? "btn done" : "btn dark"}
            id="sendBtn"
            disabled={busy || sent}
            onClick={() => void sendThanks()}
          >
            {sent
              ? feedback
                ? "✓ Feedback sent. Unlocking certificate…"
                : `✓ Thanks sent to ${host.first_name}!`
              : feedback
                ? "Send feedback & unlock certificate"
                : "Send Thanks"}
          </button>
        </form>
      </main>
      {toast ? (
        <div className="toast" role="status">
          {toast}
        </div>
      ) : null}
    </section>
  );
}
