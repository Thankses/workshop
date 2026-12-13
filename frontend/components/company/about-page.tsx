import type { Metadata } from "next";

import { legalUpdatedLabel } from "../../lib/site";
import { CompanyFrame } from "./frame";

export const metadata: Metadata = {
  title: 'About Thankses',
  description: 'Thankses (“Makes Appreciation Happen”) is a gratitude and creator appreciation platform. We help people say a proper thank-you to the creators, teachers and hos',
  alternates: { canonical: "/about" },
};

export function AboutPage() {
  return (
    <CompanyFrame id="about">
      <h1>About <em>Thankses</em></h1>
<p className="upd">Last updated: {legalUpdatedLabel()}</p>
<p>Thankses (<em>“Makes Appreciation Happen”</em>) is a gratitude and creator appreciation platform. We help people say a proper thank-you to the creators, teachers and hosts who made their day better, and we help organizations run appreciation programs of their own.</p>
<h2>Our mission</h2>
<p>A kind message is easy to send and just as easy to lose. Our mission is to make appreciation visible, personal and rewarding: a thank-you that reaches the right person, can carry a small gift if you wish, and is celebrated rather than buried in a chat thread.</p>
<h2>What Thankses does</h2>
<ul>
<li><strong>Creator appreciation.</strong> Supporters send a rating, a written message and, if they choose, a monetary Appreciation Gift to a creator’s Thankses page. The creator receives the message and 90% of the gift. The other 10% is Thankses’ Facilitation fee and GST.</li>
<li><strong>Platform plans.</strong> Individuals and organizations subscribe to Thankses directly to run appreciation pages and appreciation links for their events, classes and teams.</li>
<li><strong>Workshops.</strong> We also list live learning sessions, such as <em>Master Claude.ai, Claude Code & Claude Ship</em>, with registration and payment through the same secure checkout.</li>
</ul>
<h2>How it works</h2>
<h3>For supporters</h3>
<ol>
<li>Open a creator’s Thankses link or scan their QR code.</li>
<li>Rate the experience and write a few words of thanks.</li>
<li>Optionally add an Appreciation Gift (₹199, ₹499, ₹999 or a custom amount) to get a one-time animation and a highlighted comment.</li>
<li>Pay securely through Razorpay using UPI, cards or net banking. The creator is notified straight away.</li>
</ol>
<h3>For creators</h3>
<ol>
<li>Create a profile and complete KYC so payouts can be linked to your bank account.</li>
<li>Share your link at events, counters and classes.</li>
<li>Receive messages and gifts. Your 90% share of each gift is settled to your account through Razorpay Route.</li>
</ol>
<h2>Who we are</h2>
<p>Thankses is operated as a <strong>Sole Proprietorship in India</strong>, based in <strong>Kerala</strong>, by Alin George (Proprietor), trading as Thankses. The business began operating on October 5, 2026 and is registered as a Micro Enterprise (services) under Udyam, with GST registration in Kerala.</p>
<p>Our full business details are in the <a href="/terms">Terms & Conditions</a>.</p>
<h2>What we promise</h2>
<ul>
<li>Clear pricing in Indian Rupees (₹), with fees shown before you pay.</li>
<li>A gift is always voluntary. It is never a condition for receiving anything from a Creator.</li>
<li>We never store your card or UPI credentials. Razorpay handles payments.</li>
<li>Real people answer our support mail. See <a href="/contact">Contact Us</a> and our <a href="/transparency">Transparency Policy</a>.</li>
</ul>
    </CompanyFrame>
  );
}
