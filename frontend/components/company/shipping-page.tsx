import type { Metadata } from "next";

import { legalUpdatedLabel } from "../../lib/site";
import { CompanyFrame } from "./frame";

export const metadata: Metadata = {
  title: 'Shipping & Delivery Policy',
  description: 'Everything Thankses sells is delivered electronically. We do not ship physical goods, so there are no shipping charges, couriers or customs.',
  alternates: { canonical: "/shipping" },
};

export function ShippingPage() {
  return (
    <CompanyFrame id="shipping">
      <h1>Shipping & <em>Delivery</em> Policy</h1>
<p className="upd">Last updated: {legalUpdatedLabel()}</p>
<p>Everything Thankses sells is delivered <strong>electronically</strong>. We do not ship physical goods, so there are no shipping charges, couriers or customs.</p>
<h2>1. Delivery timelines</h2>
<dl className="cbox feeBox">
<div><dt>Appreciation Gifts and messages</dt><dd>The message, sticker and highlighted comment appear on the creator’s Thankses page straight after payment is confirmed. The creator’s payout follows the settlement timeline in the <a href="/terms">Terms</a>.</dd></div>
<div><dt>Platform Plans</dt><dd>Activated within 24 hours of payment confirmation, usually within minutes, with an email confirmation.</dd></div>
<div><dt>Workshop seats</dt><dd>Your entry pass and receipt are available as soon as payment succeeds. The joining link is emailed before the session starts.</dd></div>
</dl>
<h2>2. How we deliver</h2>
<p>By email to the address you gave us, and on the Platform after you sign in. Please check your spam folder and make sure your email address is correct. We are not responsible for a delivery that fails because of a wrong address or a full inbox.</p>
<h2>3. Delivery problems</h2>
<p>If you have paid and have not received access within the time above, write to us at <a href="mailto:support@thankses.com">support@thankses.com</a> with your payment reference. We will fix it or refund you under the <a href="/refund">Refund & Cancellation Policy</a>.</p>
<h2>4. Where we deliver</h2>
<p>Online, anywhere your payment method is accepted. Prices and payments are in INR. There is no international shipping because nothing is physically shipped.</p>
    </CompanyFrame>
  );
}
