import type { Metadata } from "next";

import { legalUpdatedLabel } from "../../lib/site";
import { CompanyFrame } from "./frame";

export const metadata: Metadata = {
  title: 'Transparency Policy',
  description: 'This page says plainly how Thankses works and earns, so you can decide with the full picture.',
  alternates: { canonical: "/transparency" },
};

export function TransparencyPage() {
  return (
    <CompanyFrame id="transparency">
      <h1>Transparency <em>Policy</em></h1>
<p className="upd">Last updated: {legalUpdatedLabel()}</p>
<p>This page says plainly how Thankses works and earns, so you can decide with the full picture.</p>
<h2>1. How the money moves</h2>
<ol><li>A supporter pays through Razorpay’s secure checkout.</li><li>Razorpay Route splits the payment: Thankses’ 10% (the Facilitation fee and GST) goes to Thankses and the remaining 90% goes to the creator’s verified bank account.</li><li>The creator’s share is not Thankses income and is not used for any other purpose.</li></ol>
<h2>2. What Thankses earns</h2>
<ul><li>Platform Plan subscriptions and Workshop seat fees, as shown on the <a href="/pricing">Pricing</a> page.</li><li>10% of each Appreciation Gift, which is our Facilitation fee plus the GST on it. The host receives the other 90%.</li><li>We do not sell personal data and do not show third-party advertising.</li></ul>
<h2>3. Ratings, messages and testimonials</h2>
<ul><li>Ratings and messages on the live service come from real supporters. We do not buy, write or edit reviews.</li><li>A workshop certificate needs feedback. Any rating, high or low, unlocks it.</li><li>Testimonials are shown only with the person’s permission, and they can withdraw it at any time.</li><li>Figures and sample messages shown in demos or mock-ups are labelled as demos.</li></ul>
<h2>4. Offers and pricing</h2>
<p>Discounts and early-bird prices show their real end date and stop being offered when it passes. We do not use false urgency, hidden charges or pre-ticked extras. The price you see is the price you pay, including taxes.</p>
<h2>5. Independence and results</h2>
<ul><li>Workshops are independent. We are not affiliated with, or endorsed by, Anthropic or any other tool maker we teach.</li><li>We cannot promise jobs, income or exam results. Learning outcomes depend on you.</li></ul>
<h2>6. Who is behind Thankses</h2>
<p>Thankses is a Sole Proprietorship registered in India. Our full business details are in the <a href="/terms">Terms & Conditions</a>.</p>
<h2>7. Questions and complaints</h2>
<p>Complaints go to our Grievance Officer. See <a href="/terms">Terms & Conditions</a>, clause 19.</p>
    </CompanyFrame>
  );
}
