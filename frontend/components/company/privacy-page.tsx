import type { Metadata } from "next";

import { legalUpdatedLabel } from "../../lib/site";
import { CompanyFrame } from "./frame";

export const metadata: Metadata = {
  title: 'Privacy Policy',
  description: 'This policy explains how Thankses (operated by Alin George (Proprietor), trading as Thankses, a Sole Proprietorship in Kerala, India) collects and uses personal',
  alternates: { canonical: "/privacy" },
};

export function PrivacyPage() {
  return (
    <CompanyFrame id="privacy">
      <h1>Privacy <em>Policy</em></h1>
<p className="upd">Last updated: {legalUpdatedLabel()}</p>
<p>This policy explains how Thankses (operated by Alin George (Proprietor), trading as Thankses, a Sole Proprietorship in Kerala, India) collects and uses personal data. We follow section 43A of the Information Technology Act, 2000 and the SPDI Rules, 2011, which apply today, and we have built this policy around the Digital Personal Data Protection Act, 2023 (“DPDP Act”) and the DPDP Rules, 2025, whose main duties apply from May 13, 2027. For the DPDP Act, we are the <strong>Data Fiduciary</strong>.</p>
<h2>1. Data we collect</h2>
<ul>
<li><strong>Identity and contact:</strong> name, email address and phone number.</li>
<li><strong>Account and profile:</strong> display name, photo, social links and, for Creators, KYC details needed for payouts.</li>
<li><strong>Payment metadata:</strong> order and payment IDs, amount, date, status and payment method type. We do <strong>not</strong> receive or store card numbers, CVV, UPI PINs or net banking passwords.</li>
<li><strong>Your content:</strong> ratings, messages and gifts you send or receive, and testimonials you agree to share.</li>
<li><strong>Student coupon data:</strong> college or institution name and its Google Maps link.</li>
<li><strong>Technical data:</strong> IP address, device and browser type, and basic usage logs.</li>
<li><strong>Support messages:</strong> what you send us by email.</li>
</ul>
<h2>2. Why we use it</h2>
<ul><li>To create your account and deliver gifts, Workshops and Platform Plans.</li><li>To confirm payments, split payouts, issue invoices and receipts, and process refunds.</li><li>To send passes, links, certificates and service messages.</li><li>To prevent fraud and misuse, and to meet legal, tax and accounting duties.</li><li>To answer questions and improve the Platform.</li></ul>
<p>We process your data with your consent, or for the limited legitimate uses the law allows, such as complying with a legal duty. You can withdraw consent at any time. We do not sell your personal data.</p>
<h2>3. Payments and Razorpay</h2>
<p>Payments are handled by Razorpay, which collects your card, UPI or net banking details on its own secure pages. <strong>Thankses does not store your card or UPI credentials.</strong> Razorpay acts under its own privacy policy and security standards, including PCI DSS. Creators’ KYC and bank details are collected and verified by Razorpay for Razorpay Route payouts.</p>
<h2>4. Who sees your data</h2>
<ul><li><strong>Creators</strong> see your name, message and gift amount when you send them appreciation. These may also be shown publicly on the Creator’s page.</li><li><strong>Workshop hosts</strong> receive attendee names and contact details needed to run the session.</li><li><strong>WhatsApp groups</strong> are optional. If you join one, other members can see your phone number.</li><li><strong>Service providers</strong> such as Razorpay, hosting, email and font delivery (Google Fonts) process data only to provide their service to us.</li><li><strong>Authorities and courts</strong> where we are legally required to share it, including CERT-In and law enforcement.</li></ul>
<p>Some providers may process data outside India where the law allows.</p>
<h2>5. How long we keep it</h2>
<p>We keep personal data only as long as needed for the purposes above. Payment, invoice and tax records are kept for the period Indian law requires. Registration details are also kept for 180 days after an account is closed, as the IT Rules require. After that, data is deleted or anonymised.</p>
<h2>6. Security and breaches</h2>
<p>We use encrypted connections, access controls and the minimum of personal data. No system is perfectly secure. If a personal data breach affects you, we will tell you and the authorities as the law requires, including CERT-In and the Data Protection Board of India.</p>
<h2>7. Your rights</h2>
<p>You may:</p>
<ul><li>ask for a summary of the personal data we hold and how it is used;</li><li>ask us to correct, complete or update your data;</li><li>ask us to erase your data, and withdraw your consent at any time, as easily as you gave it, by email;</li><li>nominate someone to exercise your rights if you die or become incapacitated;</li><li>use our grievance process, and complain to the Data Protection Board of India if it is unresolved.</li></ul>
<h3>Data deletion requests</h3>
<p>Email <a href="mailto:support@thankses.com">support@thankses.com</a> from your registered address with the subject “Data deletion request”. We verify your identity and complete the request within 30 days. We may keep records that the law requires us to retain, such as payment and tax records, and will tell you if we do.</p>
<h2>8. Children</h2>
<p>Thankses is not meant for anyone under 18 without verifiable consent from a parent or guardian. We do not track, profile or send targeted advertising to children. If you believe a child has given us data without consent, contact us and we will delete it.</p>
<h2>9. Cookies and local storage</h2>
<p>We use essential cookies and your browser’s local storage to keep you signed in and remember choices. We do not use advertising cookies. You can clear or block them in your browser, though some features may stop working.</p>
<h2>10. Visitors from outside India</h2>
<ul><li><strong>EEA and UK:</strong> our legal bases are contract, legitimate interests, legal obligation and your consent. You may ask for access, correction, erasure, restriction, portability or objection, and you may complain to your local data protection authority. Your data is processed in India.</li><li><strong>California:</strong> we do not sell or share personal information for cross-context behavioural advertising.</li></ul>
<h2>11. Changes to this policy</h2>
<p>We will update this policy as our service or the law changes. The date at the top shows the latest version.</p>
<h2>12. Grievance Officer</h2>
<p>Alin George (Proprietor) · <a href="mailto:support@thankses.com">support@thankses.com</a> · <a href="tel:+919778310646">+91 97783 10646</a>. Timelines and appeals are set out in <a href="/terms">Terms & Conditions</a> (clause 19).</p>
    </CompanyFrame>
  );
}
