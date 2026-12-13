import type { ReactNode } from "react";

import { CompanyFooter } from "./footer";

export function CompanyFrame({ id, children }: { id: string; children: ReactNode }) {
  return (
    <div id="app">
      <section className="screen" id={id}>
        <header>
          <a className="brand" href="/">
            <img data-logo="" alt="" width={30} height={30} src="/brand/logo.png" />
            Thankses
          </a>
          <a className="back" href="/">
            ← Back to home
          </a>
        </header>
        <main className="lg">
          <article className="legal">{children}</article>
        </main>
        <CompanyFooter />
      </section>
    </div>
  );
}
