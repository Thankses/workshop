"use client";

import { useState } from "react";

import type { RegistrationPage } from "../../lib/workshop";
import { WhatsAppIcon } from "./icons";

const TABS = [
  ["pass", "Pass"],
  ["receipt", "Receipt"],
  ["join", "Join"],
  ["cert", "Certificate"],
] as const;

export function ConfirmationScreen({
  registration,
  tab,
}: {
  registration: RegistrationPage;
  tab: "pass" | "receipt" | "join" | "cert";
}) {
  const [current, setCurrent] = useState(tab);
  const ended = registration.session_ended;
  const unlocked = registration.feedback;
  const email = registration.email;
  const first = registration.host_first;
  return (
    <section className="screen" id="confirmation">
      <header>
        <a className="brand" href={registration.paths.landing}>
          <img data-logo="" alt="" width={30} height={30} src={registration.logo_url} />
          Thankses
        </a>
        <a className="back" href={registration.paths.appreciate}>
          Appreciate {first} →
        </a>
      </header>
      <main>
        <div className="won">
          <span className="tick">
            <svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M5 12.5l4.5 4.5L19 7.5" />
            </svg>
          </span>
          <h1>
            You’re in. <em>See you there.</em>
          </h1>
          <p>
            Payment of <b>{registration.amount}</b> received.
            <br />
            Pass and receipt go to <b>{email}</b>
            <br />
            After the session, share your feedback to unlock your certificate.
          </p>
          <a className="wabtn" data-wagroup="" href={registration.whatsapp_url ?? "#"} target="_blank" rel="noopener noreferrer">
            <WhatsAppIcon />
            <span>Join WhatsApp group</span>
          </a>
          <small className="wanote">Optional. Other members can see your phone number.</small>
          <a className="text" href={registration.paths.register}>
            Back to workshop
          </a>
        </div>
        <div className="vault">
          <div className="tabs" role="tablist">
            {TABS.map(([id, label]) => (
              <button key={id} type="button" role="tab" aria-selected={current === id} onClick={() => setCurrent(id)}>
                {label}
              </button>
            ))}
          </div>
          <div className="view ticket" hidden={current !== "pass"}>
            <div className="top">
              <span>Entry pass</span>
              <span>{registration.seat ? `Seat #${registration.seat}` : "Seat"}</span>
            </div>
            <h2>
              {registration.title}
              <br />
              <span className="dim" style={{ fontSize: 14, fontWeight: 500 }}>
                with {registration.host_name}
              </span>
            </h2>
            <dl className="grid2">
              <div>
                <dt>Attendee</dt>
                <dd>{registration.attendee_name}</dd>
              </div>
              <div>
                <dt>Language</dt>
                <dd>{registration.language}</dd>
              </div>
              <div>
                <dt>When</dt>
                <dd>{registration.when_pass}</dd>
              </div>
              <div>
                <dt>Where</dt>
                <dd>{registration.where_summary}</dd>
              </div>
            </dl>
            <div className="tear">
              <div>
                <dt>Pass ID</dt>
                <dd>{registration.pass_code}</dd>
              </div>
              <svg viewBox="0 0 36 36" className="qr" fill="currentColor" aria-hidden="true">
                <rect x="2" y="2" width="10" height="10" rx="1.5" />
                <rect x="4" y="4" width="6" height="6" rx="0.5" fill="#FFFFFF" />
                <rect x="5.5" y="5.5" width="3" height="3" />
                <rect x="24" y="2" width="10" height="10" rx="1.5" />
                <rect x="26" y="4" width="6" height="6" rx="0.5" fill="#FFFFFF" />
                <rect x="27.5" y="5.5" width="3" height="3" />
                <rect x="2" y="24" width="10" height="10" rx="1.5" />
                <rect x="4" y="26" width="6" height="6" rx="0.5" fill="#FFFFFF" />
                <rect x="5.5" y="27.5" width="3" height="3" />
                <rect x="14" y="3" width="3" height="3" />
                <rect x="19" y="3" width="3" height="3" />
                <rect x="14" y="8" width="4" height="3" />
                <rect x="19" y="9" width="3" height="3" />
                <rect x="3" y="14" width="3" height="4" />
                <rect x="8" y="15" width="4" height="3" />
                <rect x="25" y="14" width="4" height="3" />
                <rect x="31" y="15" width="3" height="4" />
                <rect x="24" y="20" width="4" height="3" />
                <rect x="30" y="21" width="4" height="3" />
                <rect x="14" y="25" width="3" height="4" />
                <rect x="19" y="26" width="3" height="3" />
                <rect x="24" y="26" width="4" height="4" />
                <rect x="30" y="26" width="4" height="4" />
                <rect x="15" y="31" width="5" height="3" />
                <rect x="24" y="31" width="4" height="3" />
                <rect x="30" y="31" width="4" height="3" />
              </svg>
            </div>
          </div>
          <div className="view" hidden={current !== "receipt"}>
            <div>
              <span className="over">Receipt</span>
            </div>
            <div className="item">
              <span>Billed to</span>
              <b>{registration.attendee_name}</b>
            </div>
            <div className="item">
              <span>Email</span>
              <b>{email}</b>
            </div>
            <div className="item">
              <span>Phone</span>
              <b>{registration.phone}</b>
            </div>
            <div className="item">
              <span>Item</span>
              <b>Workshop seat · {registration.language}</b>
            </div>
            <div className="item">
              <span>Reference</span>
              <b>{registration.receipt}</b>
            </div>
            <div className="item total">
              <span>Paid, incl. GST</span>
              <b>{registration.amount}</b>
            </div>
          </div>
          <div className="view center" hidden={current !== "join"}>
            {registration.where.mode === "in_person" ? (
              <>
                <span className="over">In person</span>
                <h2>{registration.where.venue}</h2>
                <p className="fine">Show your pass at the entrance.</p>
                {registration.where.map_url ? (
                  <a className="btn line" href={registration.where.map_url} target="_blank" rel="noopener noreferrer">
                    Get directions
                  </a>
                ) : null}
              </>
            ) : (
              <>
                <span className="over">Live online</span>
                <h2>{registration.where.online_label ?? "Google Meet"}</h2>
                <dl>
                  <dt>Starts</dt>
                  <dd>{registration.when_join}</dd>
                </dl>
                <p className="fine">
                  Your Meet link will appear here and in your email before the session.
                  <br />
                  Keep a laptop and stable internet ready.
                </p>
                {registration.where.meet_issued && registration.where.meet_url ? (
                  <a className="btn line" href={registration.where.meet_url} target="_blank" rel="noopener noreferrer">
                    Join on {registration.where.online_label}
                  </a>
                ) : (
                  <button className="btn line" type="button" disabled>
                    Meet link not yet issued
                  </button>
                )}
              </>
            )}
          </div>
          <div className="view" hidden={current !== "cert"}>
            <div className={unlocked ? "certwrap" : "certwrap locked"} id="certwrap">
              <div className="cert">
                <span className="over">Certificate of Participation</span>
                <span className="fine">Presented to</span>
                <em>{registration.attendee_name}</em>
                <span className="fine">
                  {registration.title}
                  <br />
                  with {registration.host_name} · {registration.language}
                </span>
                <span className="fine">
                  Certificate ID: {registration.certificate_code ?? "Unlocks after you attend"}
                </span>
              </div>
              {unlocked ? null : (
                <div className="lock">
                  <span className="lk">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <rect x="5" y="11" width="14" height="9" rx="2" />
                      <path d="M8 11V8a4 4 0 0 1 8 0v3" />
                    </svg>
                  </span>
                  <b>{ended ? "Your feedback matters" : "Certificate unlocks after the session"}</b>
                  <p>
                    {ended
                      ? `Thanks for joining! Share a quick appreciation for ${first} to unlock and download your certificate.`
                      : "We email your appreciation link automatically when the session ends. Your feedback is required to view and download your certificate."}
                  </p>
                </div>
              )}
            </div>
            <div className="cstatus">
              <span className={ended ? "ok" : undefined}>
                <i />
                <em>
                  {ended
                    ? `Appreciation link emailed automatically to ${email}`
                    : `Appreciation link goes to ${email} automatically when the session ends`}
                </em>
              </span>
              <span>
                <i />
                <em>Need it again? Request the link yourself after the session</em>
              </span>
              <span className={unlocked ? "ok" : undefined}>
                <i />
                <em>
                  {unlocked
                    ? "Feedback received. Certificate unlocked"
                    : "Feedback is compulsory to view or download your certificate"}
                </em>
              </span>
            </div>
            {ended && !unlocked ? (
              <div className="acts">
                <a className="btn dark" href={registration.paths.feedback}>
                  Give feedback
                </a>
              </div>
            ) : null}
          </div>
          <div className="acts" hidden={current === "cert"}>
            <button className="btn dark" type="button">
              Add to Calendar
            </button>
            <button className="btn line" type="button">
              Share pass
            </button>
            <button className="btn line" type="button">
              Download
            </button>
          </div>
        </div>
      </main>
    </section>
  );
}
