"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ApiError, api, clearCsrf, type Profile } from "../../lib/api";
import type { FirebaseConfig } from "../../lib/firebase";
import { adminPath } from "../../lib/admin-path";
import { SignInDialog } from "./sign-in-dialog";
import {
  draftFrom,
  emptyDraft,
  type EditorWorkshop,
  type HostRecord,
  type WorkshopDraft,
  type WorkshopRecord,
} from "../../lib/editor";

const HOST_REQUIRED = "Add the host\u2019s name, email and phone";
const EMAIL_INVALID = "Enter a valid email";
const SELECT_HOST = "Select a host or add a new one";
const WORKSHOP_REQUIRED = "Add the title, date and timings";
const END_AFTER_START = "End time must be after the start";
const VENUE_REQUIRED = "Add the venue";
const MAP_HTTPS = "Map link must start with https://";
const PRICES_REQUIRED = "Add the standard and early bird prices";
const EARLY_LOWER = "Early bird must be lower than standard";
const EARLY_DATE = "Early bird must end on or before the workshop date";
const MEET_LINK = "Use a Google Meet or Zoom link (https://\u2026)";
const STEPS = ["Host details", "Workshop details", "Content", "Preview & publish"];
const MODES = [
  ["in_person", "In person"],
  ["online", "Online"],
  ["hybrid", "Hybrid"],
] as const;

function validEmail(value: string): boolean {
  return /^\S+@\S+\.\S+$/.test(value.trim());
}

function workshopError(draft: WorkshopDraft): string | null {
  if (!draft.title.trim() || !draft.date || !draft.starts || !draft.ends) {
    return WORKSHOP_REQUIRED;
  }
  if (draft.ends <= draft.starts) {
    return END_AFTER_START;
  }
  if (draft.mode !== "online" && !draft.venue.trim()) {
    return VENUE_REQUIRED;
  }
  if (draft.map_url.trim() && !draft.map_url.trim().startsWith("https://")) {
    return MAP_HTTPS;
  }
  if (draft.standard_rupees <= 0 || draft.early_rupees <= 0) {
    return PRICES_REQUIRED;
  }
  if (draft.early_rupees >= draft.standard_rupees) {
    return EARLY_LOWER;
  }
  if (!draft.early_ends || draft.early_ends > draft.date) {
    return EARLY_DATE;
  }
  if (
    draft.mode !== "in_person" &&
    draft.meet_url.trim() &&
    !/^https:\/\/([\w-]+\.)*(meet\.google\.com|zoom\.us|zoom\.com)\//.test(draft.meet_url.trim())
  ) {
    return MEET_LINK;
  }
  return null;
}

export function Wizard({
  mode,
  initialStep,
  workshopId,
  hostId,
  newHost,
  config,
  appleEnabled,
  nextPath,
}: {
  mode: "host" | "admin";
  initialStep: number;
  workshopId?: string;
  hostId?: string;
  newHost?: boolean;
  config?: FirebaseConfig | null;
  appleEnabled?: boolean;
  nextPath?: string;
}) {
  const router = useRouter();
  const admin = mode === "admin";
  const [step, setStep] = useState(initialStep);
  const [ready, setReady] = useState(false);
  const [locked, setLocked] = useState(false);
  const [accountEmail, setAccountEmail] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [hosts, setHosts] = useState<HostRecord[]>([]);
  const [workshops, setWorkshops] = useState<WorkshopRecord[]>([]);
  const [selectedHost, setSelectedHost] = useState(newHost ? "new" : hostId ?? "");
  const [adding, setAdding] = useState(Boolean(newHost));
  const [name, setName] = useState("");
  const [headline, setHeadline] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [linkedin, setLinkedin] = useState("");
  const [draft, setDraft] = useState<WorkshopDraft>(emptyDraft);
  const [saved, setSaved] = useState<EditorWorkshop | null>(null);
  const [published, setPublished] = useState<EditorWorkshop | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [pendingSave, setPendingSave] = useState<"preview" | "publish" | null>(null);

  useEffect(() => {
    if (!toast) {
      return;
    }
    const timer = window.setTimeout(() => setToast(null), 3200);
    return () => window.clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    let gone = false;
    async function load() {
      try {
        const me = await api<Profile>("/me");
        if (gone) {
          return;
        }
        setAccountEmail(me.email);
        setIsAdmin(me.roles.includes("admin"));
        if (admin && !me.roles.includes("admin")) {
          router.replace(adminPath());
          return;
        }
        if (!admin) {
          setName(me.name);
          setEmail(me.email);
          setPhone(me.phone_e164 ?? "");
          try {
            const mine = await api<{ host: HostRecord }>("/hosts/me");
            if (gone) {
              return;
            }
            setName(mine.host.name);
            setHeadline(mine.host.headline === "Workshop Host" ? "" : mine.host.headline);
            setEmail(mine.host.email);
            setPhone(mine.host.phone);
            setLinkedin(mine.host.linkedin ?? "");
            const list = await api<{ workshops: WorkshopRecord[] }>("/hosts/me/workshops");
            if (!gone) {
              setWorkshops(list.workshops);
            }
          } catch (error) {
            if (!(error instanceof ApiError) || error.code !== "not_found") {
              throw error;
            }
          }
        } else {
          const list = await api<{ hosts: HostRecord[] }>("/admin/hosts");
          if (!gone) {
            setHosts(list.hosts);
          }
        }
        if (workshopId) {
          const editor = await api<EditorWorkshop>(`/host/workshops/${workshopId}`);
          if (gone) {
            return;
          }
          setSaved(editor);
          setDraft(draftFrom(editor));
          setSelectedHost(editor.host.id);
        }
        setReady(true);
      } catch (error) {
        if (error instanceof ApiError && error.code === "unauthorized") {
          if (!admin) {
            setLocked(true);
            return;
          }
          router.replace(adminPath());
          return;
        }
        setToast(error instanceof Error ? error.message : "Something went wrong");
      }
    }
    void load();
    return () => {
      gone = true;
    };
  }, [admin, router, workshopId]);

  function hostError(): string | null {
    if (admin && !adding && !selectedHost) {
      return SELECT_HOST;
    }
    if (!admin || adding) {
      if (!name.trim() || !email.trim() || !phone.trim()) {
        return HOST_REQUIRED;
      }
      if (!validEmail(email)) {
        return EMAIL_INVALID;
      }
    }
    return null;
  }

  async function saveHost(): Promise<string> {
    const body = { name, headline, email, phone, linkedin };
    if (admin && adding) {
      const created = await api<{ host: HostRecord }>("/admin/hosts", {
        method: "POST",
        body: JSON.stringify(body),
      });
      setAdding(false);
      setSelectedHost(created.host.id);
      setHosts((current) => [...current, created.host]);
      return created.host.id;
    }
    if (!admin) {
      await api("/hosts", { method: "POST", body: JSON.stringify(body) });
    }
    return selectedHost;
  }

  async function saveWorkshop(host: string, confirm = false): Promise<EditorWorkshop> {
    const body = {
      ...draft,
      version: saved?.version,
      confirm_schedule: confirm,
    };
    if (!saved) {
      const path = admin ? `/admin/hosts/${host}/workshops` : "/host/workshops";
      const created = await api<EditorWorkshop>(path, {
        method: "POST",
        body: JSON.stringify(body),
      });
      setSaved(created);
      setDraft(draftFrom(created));
      return created;
    }
    const updated = await api<EditorWorkshop>(`/host/workshops/${saved.id}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    });
    setSaved(updated);
    setDraft(draftFrom(updated));
    return updated;
  }

  async function onContinue() {
    const message = step === 1 ? hostError() : workshopError(draft);
    if (message) {
      setToast(message);
      return;
    }
    try {
      if (step === 1) {
        await saveHost();
      } else if (step >= 2) {
        const editor = await saveWorkshop(selectedHost || (await saveHost()));
        if (!workshopId && window.location.pathname !== editor.edit_path) {
          window.history.replaceState(null, "", editor.edit_path);
        }
      }
      setStep((current) => Math.min(4, current + 1));
    } catch (error) {
      if (error instanceof ApiError && error.code === "schedule_change") {
        setConfirming(true);
        setPendingSave(null);
        return;
      }
      setToast(error instanceof Error ? error.message : "Something went wrong");
    }
  }

  async function onPreview() {
    const message = workshopError(draft);
    if (message) {
      setToast(message);
      return;
    }
    try {
      const editor = await saveWorkshop(selectedHost || (await saveHost()));
      const href = editor.status === "published" ? editor.public_path : `/preview/${editor.id}`;
      router.push(href);
    } catch (error) {
      if (error instanceof ApiError && error.code === "schedule_change") {
        setPendingSave("preview");
        setConfirming(true);
        return;
      }
      setToast(error instanceof Error ? error.message : "Something went wrong");
    }
  }

  async function onPublish() {
    const message = workshopError(draft);
    if (message) {
      setToast(message);
      return;
    }
    try {
      const editor = await saveWorkshop(selectedHost || (await saveHost()));
      if (editor.status === "published") {
        setToast("Changes saved · the live page is updated");
        router.push(editor.public_path);
        return;
      }
      const live = await api<EditorWorkshop>(`/host/workshops/${editor.id}/publish`, { method: "POST" });
      setSaved(live);
      setPublished(live);
    } catch (error) {
      if (error instanceof ApiError && error.code === "schedule_change") {
        setPendingSave("publish");
        setConfirming(true);
        return;
      }
      setToast(error instanceof Error ? error.message : "Something went wrong");
    }
  }

  async function confirmSchedule() {
    setConfirming(false);
    try {
      const editor = await saveWorkshop(selectedHost || (await saveHost()), true);
      if (pendingSave === "preview") {
        router.push(editor.status === "published" ? editor.public_path : `/preview/${editor.id}`);
      } else if (pendingSave === "publish") {
        if (editor.status === "published") {
          setToast("Changes saved · the live page is updated");
          router.push(editor.public_path);
        } else {
          const live = await api<EditorWorkshop>(`/host/workshops/${editor.id}/publish`, {
            method: "POST",
          });
          setSaved(live);
          setPublished(live);
        }
      } else {
        setStep((current) => Math.min(4, current + 1));
      }
    } catch (error) {
      setToast(error instanceof Error ? error.message : "Something went wrong");
    } finally {
      setPendingSave(null);
    }
  }

  async function signOut() {
    try {
      await api("/auth/sign-out", { method: "POST" });
      clearCsrf();
      window.location.assign(nextPath ?? "/host");
    } catch (error) {
      setToast(error instanceof Error ? error.message : "Something went wrong");
    }
  }

  if (!admin && locked) {
    return (
      <section className="screen" id="host">
        <header>
          <a className="brand" href="/claude-workshop">
            <img data-logo="" alt="" width={30} height={30} src="/brand/logo.png" />
            Thankses
          </a>
        </header>
        <main>
          <div className="info">
            <div className="badge">
              <span className="over">Become a host · Free to list</span>
            </div>
            <h1 className="hero">
              <em>Host</em>
              <span>sign-in</span>
            </h1>
          </div>
          <div className="pay">
            <div className="head">
              <h2>Sign in to continue</h2>
            </div>
            <p className="fine">Use Google, email, or the admin id and password.</p>
            <SignInDialog
              embedded
              config={config ?? null}
              appleEnabled={appleEnabled ?? false}
              nextPath={nextPath ?? "/host"}
              allowAdmin={admin}
            />
          </div>
        </main>
      </section>
    );
  }

  const hostName =
    admin && !adding ? hosts.find((host) => host.id === selectedHost)?.name ?? saved?.host.name : name;
  const where =
    draft.mode === "online"
      ? "Online"
      : `${draft.venue || "Venue"}${draft.mode === "hybrid" ? " & Online" : ""}`;

  if (!ready) {
    return (
      <section className="screen" id="host">
        <main>
          <p className="fine">Loading…</p>
        </main>
      </section>
    );
  }

  return (
    <section className="screen" id={admin ? "admin" : "host"}>
      <header>
        <a className="brand" href="/claude-workshop">
          <img data-logo="" alt="" width={30} height={30} src="/brand/logo.png" />
          Thankses
        </a>
        {isAdmin ? (
          <a className="quiet" href={adminPath()}>
            Current session →
          </a>
        ) : null}
        {!admin && accountEmail ? (
          <button type="button" className="quiet" onClick={() => void signOut()}>
            Sign out {accountEmail}
          </button>
        ) : null}
      </header>
      <main>
        <div className="info">
          <div className="badge">
            <span className="over">Become a host · Free to list</span>
          </div>
          <h1 className="hero">
            <em>Host</em>
            <span>your own</span>
            <span>workshop</span>
            <small>
              on <b>Thankses</b>
            </small>
          </h1>
          <dl className="facts">
            <div>
              <dt>Step 1</dt>
              <dd>Host details</dd>
            </div>
            <div>
              <dt>Step 2</dt>
              <dd>Workshop</dd>
            </div>
            <div>
              <dt>Step 3</dt>
              <dd>Publish</dd>
            </div>
          </dl>
        </div>
        <div className="pay" id="hCard">
          <div className="head">
            <div>
              <span className="over">
                {admin ? "Hosting as admin" : "Host registration"} · {step}/4
              </span>
              <h2 style={{ marginTop: 6, fontSize: 20 }}>{STEPS[step - 1]}</h2>
            </div>
          </div>
          <div className="tabs" role="tablist">
            {STEPS.map((label, index) => (
              <button
                key={label}
                type="button"
                role="tab"
                aria-selected={step === index + 1}
                onClick={() => {
                  if (index + 1 < step) {
                    setStep(index + 1);
                  }
                }}
              >
                {label.split(" ")[0]}
              </button>
            ))}
          </div>
          {step === 1 ? (
            <>
              <p className="fine">
                {workshopId
                  ? "This session stays with its current host. Another host or session is not added here."
                  : admin
                    ? "Select the host this workshop is for."
                    : saved || workshops.length
                      ? "You’re registered as a host. Update your profile if needed."
                      : "Register as a host. It takes a minute and is free."}
              </p>
              {admin && !workshopId ? (
                <div className="hc">
                  {hosts.map((host) => (
                    <button
                      key={host.id}
                      type="button"
                      aria-pressed={!adding && selectedHost === host.id}
                      onClick={() => {
                        setAdding(false);
                        setSelectedHost(host.id);
                      }}
                    >
                      {host.name}
                    </button>
                  ))}
                </div>
              ) : null}
              {!admin || adding ? (
                <div className="hfld">
                  <Field label="Full name" value={name} placeholder="Meera Nair" onChange={setName} />
                  <Field label="Headline" value={headline} placeholder="Product Designer" onChange={setHeadline} />
                  <div className="hgrid">
                    <Field label="Email" value={email} placeholder="meera@studio.in" type="email" onChange={setEmail} />
                    <Field label="Phone" value={phone} placeholder="+91 98765 43210" type="tel" onChange={setPhone} />
                  </div>
                  <Field
                    label="LinkedIn (optional)"
                    value={linkedin}
                    placeholder="linkedin.com/in/…"
                    onChange={setLinkedin}
                  />
                </div>
              ) : null}
            </>
          ) : null}
          {step === 2 ? (
            <div className="hfld">
              <Field
                label="Workshop title"
                value={draft.title}
                placeholder="Master Excel for your first job"
                onChange={(value) => setDraft({ ...draft, title: value })}
              />
              <label className="field">
                <span>Description</span>
                <textarea
                  maxLength={240}
                  placeholder="What attendees will learn"
                  value={draft.description}
                  onChange={(event) => setDraft({ ...draft, description: event.target.value })}
                />
              </label>
              <label className="field">
                <span>What you’ll cover (one per line)</span>
                <textarea
                  maxLength={300}
                  placeholder={"Pivot tables\nFormulas that save time"}
                  value={draft.topics}
                  onChange={(event) => setDraft({ ...draft, topics: event.target.value })}
                />
              </label>
              <div className="hgrid">
                <Field label="Date" value={draft.date} type="date" onChange={(value) => setDraft({ ...draft, date: value })} />
                <Field
                  label="Seats"
                  value={String(draft.seats)}
                  type="number"
                  placeholder="50"
                  onChange={(value) => setDraft({ ...draft, seats: Number(value) || 0 })}
                />
              </div>
              <div className="hgrid">
                <Field label="Starts" value={draft.starts} type="time" onChange={(value) => setDraft({ ...draft, starts: value })} />
                <Field label="Ends" value={draft.ends} type="time" onChange={(value) => setDraft({ ...draft, ends: value })} />
              </div>
              <div className="hc">
                {MODES.map(([value, label]) => (
                  <button
                    key={value}
                    type="button"
                    aria-pressed={draft.mode === value}
                    onClick={() => setDraft({ ...draft, mode: value })}
                  >
                    {label}
                  </button>
                ))}
              </div>
              {draft.mode !== "in_person" ? (
                <Field
                  label="Meeting link · Google Meet or Zoom"
                  value={draft.meet_url}
                  type="url"
                  placeholder="https://meet.google.com/… or https://zoom.us/j/…"
                  onChange={(value) => setDraft({ ...draft, meet_url: value })}
                />
              ) : null}
              {draft.mode !== "online" ? (
                <>
                  <Field
                    label="Venue (shown on the map)"
                    value={draft.venue}
                    placeholder="Indiranagar, Bengaluru"
                    onChange={(value) => setDraft({ ...draft, venue: value })}
                  />
                  <Field
                    label="Map link (optional)"
                    value={draft.map_url}
                    type="url"
                    placeholder="https://maps.app.goo.gl/…"
                    onChange={(value) => setDraft({ ...draft, map_url: value })}
                  />
                </>
              ) : null}
              <Field
                label="Language"
                value={draft.language}
                placeholder="English"
                onChange={(value) => setDraft({ ...draft, language: value })}
              />
              <div className="hgrid">
                <Field
                  label="Standard price (₹)"
                  value={draft.standard_rupees ? String(draft.standard_rupees) : ""}
                  type="number"
                  placeholder="249"
                  onChange={(value) => setDraft({ ...draft, standard_rupees: Number(value) || 0 })}
                />
                <Field
                  label="Early bird (₹)"
                  value={draft.early_rupees ? String(draft.early_rupees) : ""}
                  type="number"
                  placeholder="199"
                  onChange={(value) => setDraft({ ...draft, early_rupees: Number(value) || 0 })}
                />
              </div>
              <Field
                label="Early bird ends"
                value={draft.early_ends}
                type="date"
                onChange={(value) => setDraft({ ...draft, early_ends: value })}
              />
            </div>
          ) : null}
          {step === 3 ? (
            <>
              <p className="fine">
                These sections appear on your workshop page. Write one point per line as “Title: description”, up to 3.
                Leave a section blank to skip it.
              </p>
              <div className="hfld">
                <span className="over">Why join</span>
                <Field
                  label="Headline"
                  value={draft.why_headline}
                  placeholder="Three tools. One morning."
                  onChange={(value) => setDraft({ ...draft, why_headline: value })}
                />
                <Field
                  label="Intro (optional)"
                  value={draft.why_intro}
                  placeholder="For students from any stream"
                  onChange={(value) => setDraft({ ...draft, why_intro: value })}
                />
                <label className="field">
                  <span>Reasons</span>
                  <textarea
                    maxLength={400}
                    style={{ height: 96 }}
                    placeholder={"Learn live: Ask your questions in the open Q&A\nTake it with you: A starter kit to keep practising"}
                    value={draft.why}
                    onChange={(event) => setDraft({ ...draft, why: event.target.value })}
                  />
                </label>
                <span className="over" style={{ marginTop: 8 }}>
                  How it helps
                </span>
                <Field
                  label="Headline"
                  value={draft.help_headline}
                  placeholder="Beyond the morning. Your next step."
                  onChange={(value) => setDraft({ ...draft, help_headline: value })}
                />
                <Field
                  label="Intro (optional)"
                  value={draft.help_intro}
                  placeholder="Skills you can carry into what comes next"
                  onChange={(value) => setDraft({ ...draft, help_intro: value })}
                />
                <label className="field">
                  <span>Outcomes</span>
                  <textarea
                    maxLength={400}
                    style={{ height: 96 }}
                    placeholder={"Build a portfolio piece: Finish one real project\nInterview ready: Explain what you built"}
                    value={draft.help}
                    onChange={(event) => setDraft({ ...draft, help: event.target.value })}
                  />
                </label>
              </div>
            </>
          ) : null}
          {step === 4 ? (
            <>
              <Review label="Host" value={hostName || ""} />
              <Review label="Workshop" value={draft.title} />
              <Review label="When" value={`${draft.date} · ${draft.starts} – ${draft.ends}`} />
              <Review label="Where" value={where} />
              <Review label="Language" value={draft.language} />
              <Review label="Seats" value={String(draft.seats)} />
              <Review
                label="Price"
                value={`₹${draft.standard_rupees} · early bird ₹${draft.early_rupees} till ${draft.early_ends}`}
              />
              <Review label="Published by" value={admin ? "Admin" : "Host"} />
              {draft.mode !== "in_person" && draft.meet_url ? <Review label="Join link" value={draft.meet_url.includes("zoom.") ? "Zoom" : "Google Meet"} /> : null}
              {draft.mode !== "online" && draft.venue ? (
                <>
                  <iframe
                    className="map"
                    title="Location map"
                    loading="lazy"
                    src={`https://www.google.com/maps?q=${encodeURIComponent(draft.venue)}&output=embed`}
                  />
                  <a
                    className="text"
                    style={{ alignSelf: "flex-start" }}
                    href={draft.map_url || `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(draft.venue)}`}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    Open map link
                  </a>
                </>
              ) : null}
              <p className="fine">
                Open the full preview to see it on the same pages as every workshop: landing, register, pass and
                appreciation.
              </p>
            </>
          ) : null}
          {step < 4 ? (
            <button type="button" className="btn red" onClick={() => void onContinue()}>
              Continue
            </button>
          ) : (
            <>
              <button type="button" className="btn dark" onClick={() => void onPreview()}>
                Preview page
              </button>
              <button type="button" className="btn red" onClick={() => void onPublish()}>
                {saved?.status === "published" ? "Save changes" : "Publish workshop"}
              </button>
            </>
          )}
          {step > 1 ? (
            <button type="button" className="text" style={{ alignSelf: "center" }} onClick={() => setStep(step - 1)}>
              Back
            </button>
          ) : null}
        </div>
      </main>
      {toast ? (
        <div className="toast" role="status">
          {toast}
        </div>
      ) : null}
      {published ? (
        <div className="veil">
          <div className="dialog small">
            <span className="tick">
              <svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M5 12.5l4.5 4.5L19 7.5" />
              </svg>
            </span>
            <b>Workshop published</b>
            <span className="fine">
              {published.title} is now live.
              <br />
              {published.public_url}
            </span>
            <a className="btn dark" href={published.public_path}>
              View workshop page
            </a>
            <a className="text" href={admin ? adminPath() : "/host"}>
              {admin ? "Back to admin" : "Done"}
            </a>
          </div>
        </div>
      ) : null}
      {confirming ? (
        <div className="veil">
          <div className="dialog small">
            <b>Update the schedule?</b>
            <span className="fine">
              This changes the date, time, venue or meeting link for people who already registered.
            </span>
            <button type="button" className="btn red" onClick={() => void confirmSchedule()}>
              Confirm
            </button>
            <button type="button" className="text" onClick={() => setConfirming(false)}>
              Back
            </button>
          </div>
        </div>
      ) : null}
    </section>
  );
}

function Field({
  label,
  value,
  onChange,
  placeholder,
  type = "text",
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  type?: string;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <input type={type} value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function Review({ label, value }: { label: string; value: string }) {
  return (
    <div className="item">
      <span>{label}</span>
      <b>{value}</b>
    </div>
  );
}
