import type { ReactNode } from "react";

import { CompanyFooter } from "../company/footer";
import type { HostCard, Section, WorkshopPage } from "../../lib/workshop";
import { GitHubIcon, LinkedInIcon, MeetIcon, PinIcon, ToolIcon, WhatsAppIcon } from "./icons";

export function Brand({ workshop }: { workshop: WorkshopPage }) {
  return (
    <a className="brand" href={workshop.paths.landing}>
      <img data-logo="" alt="" width={30} height={30} src={workshop.logo_url} />
      Thankses
    </a>
  );
}

export function Face({ host, label }: { host: HostCard; label?: string }) {
  if (!host.photo_url) {
    return <div className="ini">{host.initials}</div>;
  }
  return <img data-face="" alt={label ?? host.name} src={host.photo_url} />;
}

export function Facts({ workshop }: { workshop: WorkshopPage }) {
  return (
    <dl className="facts where">
      <div>
        <dt>When</dt>
        <dd>
          {workshop.when.day}
          <br />
          {workshop.when.time}
        </dd>
      </div>
      <div>
        <dt>Where</dt>
        <dd>
          {workshop.where.map_url ? (
            <a className="place" href={workshop.where.map_url} target="_blank" rel="noopener noreferrer" title="Open in Google Maps">
              <PinIcon />
              <span>{workshop.where.venue}</span>
            </a>
          ) : null}
          {workshop.where.online_href ? (
            <a
              className="place"
              href={workshop.where.online_href}
              target="_blank"
              rel="noopener noreferrer"
              title="Your joining link is emailed after you register"
            >
              <MeetIcon />
              <span>{workshop.where.online_label}</span>
            </a>
          ) : null}
        </dd>
      </div>
      <div>
        <dt>Language</dt>
        <dd>{workshop.language}</dd>
      </div>
    </dl>
  );
}

export function PriceLink({
  workshop,
  href,
  label,
}: {
  workshop: WorkshopPage;
  href: string;
  label: string;
}) {
  const price = workshop.early_open ? (
    <b className="pr">
      <s>{workshop.prices.standard}</s>
      <span>{workshop.prices.early}</span>
    </b>
  ) : (
    <b className="pr">
      <span>{workshop.prices.standard}</span>
    </b>
  );
  return (
    <a className="btn red reg" href={href}>
      {workshop.early_open ? (
        <small className="dl">
          <span>LIMITED EARLY BIRD SEATS</span>
          <span>ENDS ON: {workshop.early_banner}</span>
        </small>
      ) : null}
      <span className="cta">
        {label}
        {price}
      </span>
    </a>
  );
}

export function EarlyNote({ workshop }: { workshop: WorkshopPage }) {
  if (!workshop.early_open) {
    return null;
  }
  return (
    <a className="early" href={`${workshop.paths.register}?plan=early`}>
      <span className="eb">Early Bird Benefit</span>
      <span className="ed">Featured in Testimonials with your profile →</span>
    </a>
  );
}

export function Socials({
  host,
  appreciate,
  logo = true,
}: {
  host: HostCard;
  appreciate: string;
  logo?: boolean;
}) {
  const more = [host.x, host.youtube, host.website].some(Boolean);
  return (
    <div className="socials">
      {logo ? (
        <a href={appreciate} aria-label={`${host.first_name}’s Thankses profile`} title={`View ${host.first_name}’s profile`}>
          <img data-logo="" alt="" width={32} height={32} src="/brand/logo.png" />
        </a>
      ) : null}
      {host.linkedin ? (
        <a href={host.linkedin} target="_blank" rel="noopener noreferrer" aria-label="LinkedIn">
          <LinkedInIcon />
        </a>
      ) : null}
      {host.github ? (
        <a href={host.github} target="_blank" rel="noopener noreferrer" aria-label="GitHub">
          <GitHubIcon />
        </a>
      ) : null}
      {more ? (
        <details>
          <summary aria-label="More links">⋯</summary>
          <div>
            {host.x ? (
              <a href={host.x} target="_blank" rel="noopener noreferrer">
                X (Twitter)
              </a>
            ) : null}
            {host.youtube ? (
              <a href={host.youtube} target="_blank" rel="noopener noreferrer">
                YouTube
              </a>
            ) : null}
            {host.website ? (
              <a href={host.website} target="_blank" rel="noopener noreferrer">
                Website
              </a>
            ) : null}
          </div>
        </details>
      ) : null}
    </div>
  );
}

export function Tools({ section }: { section: Section }) {
  return (
    <div className="tools">
      {section.points.map((point, index) => (
        <article className={`tool t${index + 1}`} key={point.title}>
          <span className="ti">
            <ToolIcon name={point.icon} />
          </span>
          {point.kicker ? <span className="k">{point.kicker}</span> : null}
          <h3>{point.title}</h3>
          {point.body ? <p>{point.body}</p> : null}
          {point.footnote ? <span className="f">{point.footnote}</span> : null}
        </article>
      ))}
    </div>
  );
}

export function Heading({ upright, accent }: { upright: string; accent: string | null }) {
  return (
    <h2>
      {upright}
      {accent ? (
        <>
          {" "}
          <em>{accent}</em>
        </>
      ) : null}
    </h2>
  );
}

export function ShareBlock({ workshop }: { workshop: WorkshopPage }) {
  const group = workshop.whatsapp_url;
  return (
    <div className="shareev" data-sec="share">
      <span className="over">Share this event</span>
      <h2>
        Bring a friend <em>along.</em>
      </h2>
      <div className="shs">
        <a className="sh" data-share="wa" target="_blank" rel="noopener noreferrer" href={workshop.share.whatsapp}>
          <WhatsAppIcon />
          <span>WhatsApp</span>
        </a>
        <a className="sh" data-share="li" target="_blank" rel="noopener noreferrer" href={workshop.share.linkedin}>
          <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
            <rect x="3" y="8" width="18" height="12" rx="3" />
            <path d="M8 8V5h8v3" />
          </svg>
          <span>LinkedIn</span>
        </a>
        <a className="sh" data-share="x" target="_blank" rel="noopener noreferrer" href={workshop.share.x}>
          <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
            <path d="M5 5l14 14M19 5L5 19" />
          </svg>
          <span>X</span>
        </a>
        <a className="sh" data-share="fb" target="_blank" rel="noopener noreferrer" href={workshop.share.facebook}>
          <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="9" cy="8" r="3.500" />
            <path d="M2.500 20a6.500 6.500 0 0 1 13 0M16 5a3.500 3.500 0 0 1 0 6M18 14a6 6 0 0 1 3.500 6" />
          </svg>
          <span>Facebook</span>
        </a>
        <button type="button" className="sh" data-act="copyev" data-copy={workshop.share.copy}>
          <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
            <rect x="8" y="8" width="12" height="12" rx="3" />
            <path d="M16 5H7a3 3 0 0 0-3 3v9" />
          </svg>
          <span>Copy</span>
        </button>
      </div>
      <GroupLink href={group} />
      <small className="wanote">Optional. Other members can see your phone number.</small>
    </div>
  );
}

export function GroupLink({ href, compact }: { href: string | null; compact?: boolean }) {
  return (
    <a className={compact ? "walink" : "wabtn"} data-wagroup="" href={href ?? "#"} target="_blank" rel="noopener noreferrer">
      <WhatsAppIcon />
      <span>{compact ? "WhatsApp group" : "Join WhatsApp group"}</span>
    </a>
  );
}

export function Footer({ workshop }: { workshop: WorkshopPage }) {
  return (
    <>
      <CompanyFooter />
      {workshop.whatsapp_url ? <GroupLink href={workshop.whatsapp_url} compact /> : null}
    </>
  );
}

export function Details({ workshop, terms }: { workshop: WorkshopPage; terms: boolean }) {
  const sessions = workshop.sessions.length > 0;
  const cover = workshop.cover.length > 0;
  const faq = workshop.faq.length > 0;
  const showTerms = terms && workshop.terms.clauses.length > 0;
  if (!sessions && !cover && !faq && !showTerms) {
    return null;
  }
  return (
    <div className="inside" id={terms ? "inside" : undefined}>
      <nav className="jump" aria-label="Workshop details">
        <div className="tabs">
          {sessions ? <button data-jump="sessions">Sessions</button> : null}
          {cover ? <button data-jump="cover">You’ll cover</button> : null}
          {faq ? <button data-jump="faq">FAQ</button> : null}
          {showTerms ? <button data-jump="terms">Terms</button> : null}
        </div>
      </nav>
      {sessions ? (
        <div className="block panel" data-sec="sessions">
          <h2>Sessions</h2>
          <div>
            {workshop.sessions.map((session) => (
              <section key={session.n}>
                <h3>
                  {session.n}. {session.title}
                </h3>
                {session.body}
              </section>
            ))}
            {workshop.session_note ? <p className="note">{workshop.session_note}</p> : null}
          </div>
        </div>
      ) : null}
      {cover ? (
        <div className="block panel" data-sec="cover">
          <h2>You’ll cover</h2>
          <div>
            {workshop.cover.map((item) => (
              <section key={item.title}>
                <h3>{item.title}</h3>
                {item.body}
              </section>
            ))}
          </div>
        </div>
      ) : null}
      {faq ? (
        <div className="block panel" data-sec="faq">
          <h2>FAQ</h2>
          <div>
            {workshop.faq.map((item) => (
              <details key={item.question}>
                <summary>{item.question}</summary>
                {item.answer}
              </details>
            ))}
          </div>
        </div>
      ) : null}
      {showTerms ? (
        <div className="block panel" data-sec="terms">
          <h2>Terms and Conditions</h2>
          <div>
            <ol>
              {workshop.terms.clauses.map((clause) => (
                <li key={clause.heading}>
                  <h3>{clause.heading}</h3>
                  {clause.body}
                </li>
              ))}
            </ol>
            <p className="note">{workshop.terms.note}</p>
          </div>
        </div>
      ) : null}
    </div>
  );
}

export function SectionBlock({
  section,
  id,
  over,
  children,
}: {
  section: Section;
  id?: string;
  over: string;
  children?: ReactNode;
}) {
  if (section.points.length === 0 && !section.upright) {
    return null;
  }
  return (
    <div className={id === "helps" ? "why helps" : "why"} data-sec={id}>
      <div className="sec-head">
        <span className="over">{over}</span>
        <Heading upright={section.upright} accent={section.accent} />
        {section.intro ? <p>{section.intro}</p> : null}
      </div>
      <Tools section={section} />
      {children}
      {id === "helps" ? (
        <p className="nopromise">
          This workshop builds skills only. It does not offer or guarantee an internship, job, interview or placement.
        </p>
      ) : null}
    </div>
  );
}

export function ThanksCount({ label }: { label: string }) {
  return <span data-count="">{label}</span>;
}

export function Dock({ children }: { children: ReactNode }) {
  return <div className="dock">{children}</div>;
}
