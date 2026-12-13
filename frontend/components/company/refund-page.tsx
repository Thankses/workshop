import type { Metadata } from "next";

import { legalUpdatedLabel } from "../../lib/site";
import { CompanyFrame } from "./frame";

export const metadata: Metadata = {
  title: 'Refund & Cancellation Policy',
  description: 'This policy covers every payment made on Thankses. All amounts are in Indian Rupees (₹).',
  alternates: { canonical: "/refund" },
};

export function RefundPage() {
  return (
    <CompanyFrame id="refund">
      <h1>Refund & <em>Cancellation</em> Policy</h1>
<p className="upd">Last updated: {legalUpdatedLabel()}</p>
<p>This policy covers every payment made on Thankses. All amounts are in Indian Rupees (₹).</p>
<div className="sumg">
<div className="cbox"><dt>Appreciation Gifts</dt><dd>Voluntary and <b>non-refundable</b> once processed, except payment errors and unauthorized payments</dd></div>
<div className="cbox"><dt>Platform plans</dt><dd>Cancel anytime before the next billing cycle</dd></div>
<div className="cbox"><dt>Approved refunds</dt><dd>Back to the original payment method in <b>5–7 working days</b></dd></div>
</div>
<h2>1. Appreciation Gifts</h2>
<p>An Appreciation Gift is a <strong>voluntary payment</strong> to show appreciation to a Creator. Once it is successfully processed, it is <strong>not refundable for a change of mind</strong>, including after it has been paid to the Creator. Please check the Creator and the amount before you pay.</p>
<p>We refund the full amount of a gift, including the Facilitation fee and GST in it, if:</p>
<ul><li>you were debited more than once for the same gift;</li><li>you were debited but the gift was not recorded or delivered;</li><li>the amount charged differs from the amount you confirmed;</li><li>we verify that the payment was unauthorized or fraudulent;</li><li>the gift cannot lawfully be paid to the Creator; or</li><li>the law, the RBI, NPCI or card network rules require it.</li></ul>
<p><strong>Monthly gifts:</strong> cancel at any time through your UPI app, bank or card mandate settings, or by writing to us. No further debits are made. Earlier gifts follow the rules above.</p>
<h2>2. Platform subscriptions and B2B plans</h2>
<h3>Cancellation</h3>
<p>You can cancel a Platform Plan at any time from your account, by emailing <a href="mailto:support@thankses.com">support@thankses.com</a>. Cancel <strong>before your next billing date</strong> and you will not be charged again. Your plan stays active until the end of the period you have already paid for.</p>
<h3>Refund eligibility</h3>
<ul><li>A duplicate or accidental repeat payment.</li><li>The service you paid for was not delivered or activated.</li><li>You were charged after a valid cancellation made before the renewal date.</li></ul>
<p>We do not give part-refunds for the unused portion of a period that has already started and been delivered, unless the law requires it.</p>
<h2>3. Workshops and events</h2>
<ul><li>Cancel at least <strong>24 hours before the start</strong> for a full refund.</li><li>Within 24 hours of the start, or after it has begun, the seat fee is not refundable. <strong>If you book less than 24 hours before the start, the fee is non-refundable</strong>, except as stated below.</li><li>A duplicate payment, or a seat that was paid for but not confirmed or access not provided, is refunded in full.</li><li>If Thankses or the host cancels or reschedules, you may choose a full refund or a transfer to the new date.</li></ul>
<h2>4. How to ask for a refund</h2>
<ol><li>Email <a href="mailto:support@thankses.com">support@thankses.com</a>, from your registered email, preferably within 7 days of the payment. We still consider later requests about duplicate, failed or unauthorized payments.</li><li>Include the Razorpay payment ID or UPI reference, the amount, the date and a short reason.</li><li>We acknowledge within 24 hours and give our decision within 7 days. We may ask for proof such as a bank statement screenshot, and we may decline a claim we find to be fraudulent.</li></ol>
<h2>5. Refund timeline</h2>
<p>Verified refunds are processed to the <strong>original payment method</strong> within <strong>5–7 working days</strong> of approval. We do not deduct charges from a refund of a duplicate or failed payment. Your bank or card issuer may take a little longer to show the credit. A refund is always of the amount actually paid, so an Early Bird or coupon price is refunded at the price paid. Where a refund relates to a taxable invoice, we issue a GST credit note for it.</p>
<h2>6. Failed or pending payments</h2>
<p>If money was debited but the payment failed or stayed pending, the amount is normally reversed automatically by your bank within 5–7 working days. If it is not, write to us with the payment details and we will follow up with Razorpay.</p>
<h2>7. Disputes and chargebacks</h2>
<p>Please contact us before raising a chargeback so we can fix the problem faster. Disputes we cannot settle go to our Grievance Officer (see <a href="/terms">Terms & Conditions</a>, clause 19). This policy does not limit your rights under the Consumer Protection Act, 2019, or your bank’s dispute process. You may also call the National Consumer Helpline on <a href="tel:1915">1915</a>.</p>
    </CompanyFrame>
  );
}
