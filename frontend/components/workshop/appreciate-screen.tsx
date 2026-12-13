"use client";

import { useState } from "react";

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
  { label: "Coffee", amount: "₹199" },
  { label: "Pizza", amount: "₹499" },
  { label: "Generous", amount: "₹999" },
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
  const feedback = mode === "feedback";
  const host = workshop.host;
  const links = [host.linkedin, host.github, host.x, host.youtube, host.website].some(Boolean);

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
              <ThanksCount label={host.thanks_label} />
            </span>
            {links ? <Socials host={host} appreciate={workshop.paths.appreciate} logo={false} /> : null}
          </div>
        </div>
        <form id="thanksForm" onSubmit={(event) => event.preventDefault()}>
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
          <textarea maxLength={200} aria-label="Appreciation message" placeholder="Write a few words of thanks" />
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
            />
            <label className="monthly">
              <input type="checkbox" />
              Make it monthly · cancel anytime
            </label>
          </details>
          <button type="button" className="btn dark" id="sendBtn">
            {feedback ? "Send feedback & unlock certificate" : "Send Thanks"}
          </button>
        </form>
      </main>
    </section>
  );
}
