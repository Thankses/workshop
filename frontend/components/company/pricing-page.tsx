import type { Metadata } from "next";

import { legalUpdatedLabel } from "../../lib/site";
import { CompanyFrame } from "./frame";
import { Sticker } from "./sticker";

export const metadata: Metadata = {
  title: 'Pricing & services',
  description: 'Thankses has two kinds of payment. Platform plans and workshop seats are paid to Thankses. A gift sent to a creator (the host) is paid through Thankses: 90% goe',
  alternates: { canonical: "/pricing" },
};

export function PricingPage() {
  return (
    <CompanyFrame id="pricing">
      <h1>Pricing & <em>services</em></h1>
<p className="upd">Last updated: {legalUpdatedLabel()}</p>
<p>Thankses has two kinds of payment. Platform plans and workshop seats are paid to Thankses. A gift sent to a creator (the host) is paid through Thankses: 90% goes to the creator and 10% is retained by Thankses as its Facilitation fee and GST. All prices are in Indian Rupees (₹).</p>
<div className="pcards">
<section className="plan"><span className="over">Platform plan · paid to Thankses</span><div className="price">₹2,500<small>per month</small></div>
<p>For individuals, institutions and businesses that want to run their own appreciation program. Inclusive of 18% GST.</p>
<ul><li>Branded appreciation page and shareable link</li><li>Appreciation inbox with ratings and messages</li><li>Email support</li></ul>
<p className="fine">Cancel anytime before your next billing date. See the <a href="/refund">Refund & Cancellation Policy</a>.</p></section>
</div>
<h2>Creator appreciation</h2>
<p>Supporters choose how much to send. There is no minimum for a thank-you message. For an Appreciation Gift, three suggested tiers are offered, plus a custom amount.</p>
<div className="tiers"><span data-tier="1"><Sticker kind="coffee" />Coffee<b>₹199</b></span><span data-tier="2"><Sticker kind="pizza" />Pizza<b>₹499</b></span><span data-tier="3"><Sticker kind="trophy" variant="gold" />Generous<b>₹999</b></span><span><Sticker kind="gift" />Custom<b>Your choice</b></span></div>
<p>Every gift comes with an original Thankses sticker that matches its value: a coffee sticker up to ₹498, a pizza sticker from ₹499, and a trophy from ₹999 that changes colour as the amount grows (gold from ₹999, sapphire from ₹2,000, ruby from ₹5,000, diamond from ₹10,000). Supporters pick the amount and use Buy and Send. The sticker, one-time animation and highlighted comment come with the gift at no extra charge and have no cash value.</p>
<dl className="cbox feeBox">
<div><dt>Goes to the creator (host)</dt><dd>90% of each gift, before any tax that the law requires us to deduct or collect at source</dd></div>
<div><dt>Facilitation fee and GST</dt><dd>10% of each gift is retained by Thankses. This 10% is our Facilitation fee plus GST at 18% on that fee, so GST is included in it and the supporter pays only the gift amount. Example: on a ₹1,000 gift the creator receives ₹900, and Thankses retains ₹100, made up of a Facilitation fee of ₹84.75 and GST of ₹15.25.</dd></div>
<div><dt>Payment gateway and Route charges</dt><dd>Borne by Thankses out of its 10%. Nothing more is deducted from the creator’s 90% for gateway or Route charges.</dd></div>
<div><dt>Settlement</dt><dd>Split by Razorpay Route to the creator’s verified bank account within 7 working days</dd></div>
</dl>
<p>An Appreciation Gift is a voluntary gift to a creator. It is not a purchase of goods or services, and it is non-refundable once processed. See the <a href="/refund">Refund & Cancellation Policy</a>.</p>
<h2>Payment methods and taxes</h2>
<ul><li>UPI, debit and credit cards, and net banking, processed by Razorpay. Prices and payments are in INR only.</li><li>GST: we issue GST-compliant invoices or receipts for amounts paid to Thankses, and a tax invoice to the creator for the Facilitation fee. Our GSTIN is shown in the <a href="/terms">Terms & Conditions</a>.</li><li>Thankses never sees or stores your card number, CVV or UPI PIN.</li></ul>
    </CompanyFrame>
  );
}
