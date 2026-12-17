import type { WorkshopPage } from "../../lib/workshop";
import { HeartIcon } from "./icons";
import {
  Brand,
  Details,
  Dock,
  EarlyNote,
  Face,
  Facts,
  Footer,
  PriceLink,
  SectionBlock,
  ShareBlock,
  ThanksCount,
} from "./pieces";
import { SignOutButton } from "./sign-out-button";

const buyQuery = (workshop: WorkshopPage) =>
  `${workshop.paths.register}?plan=${workshop.early_open ? "early" : "standard"}`;

export function LandingScreen({ workshop }: { workshop: WorkshopPage }) {
  const buy = buyQuery(workshop);
  return (
    <section className="screen" id="landing">
      <header>
        <Brand workshop={workshop} />
        <nav className="top">
          <button className="wide" data-jump="sessions" type="button">
            What’s inside
          </button>
          <a className="wide" href={workshop.paths.register}>
            Register
          </a>
          {workshop.viewer ? (
            <SignOutButton />
          ) : (
            <button data-act="signin" className="signlabel" type="button">
              Sign in
            </button>
          )}
        </nav>
      </header>
      <main>
        <div className="copy">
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
            {workshop.hero.landing_lines.map((line) => (
              <span key={line}>{line}</span>
            ))}
            <small>
              with <b>{workshop.host.name}</b>
              <span className="exp">{workshop.host.role_line}</span>
            </small>
          </h1>
          <Facts workshop={workshop} />
          <div className="row buy">
            <PriceLink workshop={workshop} href={buy} label="Register Your Seat Now" />
            <EarlyNote workshop={workshop} />
          </div>
        </div>
        <div className="stage">
          <a className="portrait" href={workshop.paths.appreciate} aria-label={`View ${workshop.host.first_name}’s profile`}>
            <Face host={workshop.host} />
          </a>
          <a className="count float" href={workshop.paths.appreciate}>
            <HeartIcon />
            <ThanksCount label={workshop.host.thanks_label} />
          </a>
          <div className="under">
            <div>
              <b>{workshop.host.name}</b>
              <span>{workshop.host.role_line}</span>
            </div>
          </div>
        </div>
      </main>
      {workshop.why ? (
        <SectionBlock section={workshop.why} over="Why join">
          {workshop.gains.length > 0 ? (
            <ul className="gains">
              {workshop.gains.map((gain) => (
                <li key={gain.title}>
                  <b>{gain.title}</b>
                  {gain.body}
                </li>
              ))}
            </ul>
          ) : null}
        </SectionBlock>
      ) : null}
      {workshop.help ? <SectionBlock section={workshop.help} id="helps" over="How it helps" /> : null}
      <div className="proof">
        <div className="proof-copy">
          <span className="over">Certificate</span>
          <h2>
            {workshop.certificate.upright}
            {workshop.certificate.accent ? (
              <>
                {" "}
                <em>{workshop.certificate.accent}</em>
              </>
            ) : null}
          </h2>
          {workshop.certificate.body ? <p>{workshop.certificate.body}</p> : null}
          <PriceLink workshop={workshop} href={buy} label="Register Your Seat Now" />
          <EarlyNote workshop={workshop} />
        </div>
        <figure className="diploma" aria-label="Sample certificate">
          <div className="frame">
            <span className="mark" aria-hidden="true">
              SAMPLE
            </span>
            <div className="dl-brand">
              <img data-logo="" alt="" width={30} height={30} src={workshop.logo_url} />
              <b>Thankses</b>
            </div>
            <span className="dl-title">Certificate of Participation</span>
            <span className="dl-small">This is to certify that</span>
            <em>Your Name</em>
            <span className="dl-small">took part in the live workshop</span>
            <strong>{workshop.title}</strong>
            <div className="dl-foot">
              <span>
                <b>{workshop.host.name}</b>Workshop Host
              </span>
              <span>
                <b>{workshop.when.diploma}</b>
                {workshop.language}
              </span>
            </div>
            <span className="dl-id">Certificate ID: THX-CERT-SAMPLE-0001</span>
          </div>
          <figcaption>Sample. Unlocked after you attend and share your feedback.</figcaption>
        </figure>
      </div>
      <ShareBlock workshop={workshop} />
      <Details workshop={workshop} terms={false} />
      <Footer workshop={workshop} />
      <Dock>
        <PriceLink workshop={workshop} href={buy} label="Register Your Seat Now" />
        <EarlyNote workshop={workshop} />
      </Dock>
    </section>
  );
}
