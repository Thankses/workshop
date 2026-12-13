import type { Metadata } from "next";

import { legalUpdatedLabel } from "../../lib/site";
import { CompanyFrame } from "./frame";

export const metadata: Metadata = {
  title: 'Terms & Conditions',
  description: 'These Terms & Conditions form a binding agreement between you and Thankses, a Sole Proprietorship in India operated by Alin George (Proprietor), trading as Than',
  alternates: { canonical: "/terms" },
};

export function TermsPage() {
  return (
    <CompanyFrame id="terms">
      <h1>Terms & <em>Conditions</em></h1>
<p className="upd">Last updated: {legalUpdatedLabel()}</p>
<p>These Terms & Conditions form a binding agreement between you and Thankses, a Sole Proprietorship in India operated by Alin George (Proprietor), trading as Thankses (“Thankses”, “we”, “us”). By using thankses.com, registering for a workshop or making a payment, you accept these terms and our <a href="/privacy">Privacy Policy</a>.</p>
<p>This document is an electronic record under the Information Technology Act, 2000 and the rules made under it. It is published under Rule 3(1)(b) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021, and needs no physical or digital signature.</p>
<h2>1. Definitions</h2>
<ul><li><strong>Platform</strong>: thankses.com and its pages, QR links and apps.</li><li><strong>Supporter</strong>: a person who sends a message or gift.</li><li><strong>Creator</strong>: a person or organization that receives messages and gifts through the Platform, also called the host on Workshop and event pages.</li><li><strong>Platform Plan</strong>: a paid subscription bought from Thankses.</li><li><strong>Appreciation Gift</strong>: a voluntary payment sent to a Creator to show appreciation, shown with a digital sticker, animation and highlighted comment.</li><li><strong>Workshop</strong>: a live session listed and sold on the Platform.</li><li><strong>Facilitation Fee</strong>: the fee Thankses charges the Creator for facilitating a gift, as set out in clause 5.</li></ul>
<h2>2. Eligibility and accounts</h2>
<ul><li>You must be 18 or older and competent to contract under the Indian Contract Act, 1872. A person under 18 may use the Platform only through a parent or legal guardian, who accepts these terms for them.</li><li>If you act for an organization, you confirm you are authorized to bind it.</li><li>You must give accurate name, email and phone details, keep your sign-in credentials secure, and tell us promptly about unauthorized use. You are responsible for activity on your account.</li><li>Creators must complete KYC through our payment partner before receiving payouts. We may refuse or close an account that fails KYC or screening.</li></ul>
<h2>3. Our role</h2>
<p>Thankses is a technology platform and an intermediary. We connect Supporters and Creators and sell our own Platform Plans and Workshops. Payments are collected and settled by Razorpay, an RBI-authorized payment aggregator, using Razorpay Route to split amounts between Thankses and Creators. Thankses is not a bank, payment aggregator, wallet or money transfer service, does not hold deposits and does not provide financial, investment or tax advice. Creators are independent and are not our employees or agents.</p>
<h2>4. Platform Plans and Workshops</h2>
<ul><li>Prices are in ₹ as shown on the <a href="/pricing">Pricing</a> page and are paid directly to Thankses. We issue GST-compliant invoices or receipts.</li><li>Plans renew at the end of each billing cycle unless cancelled before the renewal date. Recurring charges are made only with your authorization and in line with RBI rules on recurring payments.</li><li>We give at least 30 days’ notice of any price change to an active plan.</li><li>Workshops are educational. We do not guarantee any job, income, marks or other outcome. Third-party tools used in a Workshop need their own accounts and charges unless stated otherwise.</li></ul>
<h2>5. Appreciation Gifts and payouts</h2>
<ul>
<li>An Appreciation Gift is <strong>voluntary</strong>. It is made to appreciate a Creator’s work or session. The Creator owes no goods, service, reward or financial return for it. It is not a loan, investment or charitable donation and carries no tax receipt.</li>
<li>Thankses shows the gift with a digital sticker, a one-time animation and a highlighted comment, at no extra charge. These have no cash value and cannot be resold, transferred or exchanged.</li>
<li>Your name, message and gift amount may be shown publicly on the Creator’s page. Write to us if you want them removed.</li>
<li><strong>Monthly gifts</strong> are charged only if you choose “Make it monthly” and authorize a recurring mandate. The amount and frequency are shown before you authorize. Notices before each debit follow RBI rules on recurring payments. You can cancel at any time, which stops future debits.</li>
<li>Of each gift, <strong>90% belongs to the Creator (the host)</strong> and <strong>10% is retained by Thankses</strong>. The 10% is our Facilitation Fee plus GST at the applicable rate (currently 18%) on that fee, so GST is included in the 10% and the Supporter pays only the gift amount. Example: on a ₹1,000 gift the Creator receives ₹900, and Thankses retains ₹100, made up of a Facilitation Fee of ₹84.75 and GST of ₹15.25. Payment gateway and Razorpay Route charges are borne by Thankses out of its 10%. The Creator’s 90% is paid through Razorpay Route, before any tax that the law requires us to deduct or collect at source.</li>
<li>We issue the Creator a tax invoice for the Facilitation Fee, and a statement showing, for each gift, the gross amount, the Facilitation Fee, GST, any tax deducted at source and the net payout.</li>
<li>Payouts go only to the Creator’s KYC-verified bank account, within 7 working days of a successful payment. If a payout cannot lawfully be made, we refund the Supporter.</li>
<li>We may hold or withhold a payout while we investigate suspected fraud, money laundering, a dispute, a chargeback or a legal request, and we may report suspicious activity to authorities as the law requires.</li>
<li>If a payment is refunded, reversed or charged back, the Facilitation Fee and GST on it are reversed with it, and the Creator’s 90% share may be recovered from the Creator or adjusted against future payouts.</li>
</ul>
<h3>Creator obligations</h3>
<ul>
<li>Complete KYC, give your PAN and, where you have one, your GSTIN, and keep your name, contact and bank details accurate. We may show identification details to Supporters where the law requires.</li>
<li>Do not promise goods, services, prizes, returns or benefits in exchange for a gift, and do not use the Platform to collect loans, donations or personal money transfers.</li>
<li>Amounts you receive are generally taxable income. You are responsible for your own income tax, GST registration, returns and invoices.</li>
<li>Thankses deducts or collects tax at source where the law requires it, including TDS on e-commerce transactions under section 393 of the Income-tax Act, 2025 and TCS under section 52 of the CGST Act, 2017, and shows it in your statement.</li>
</ul>
<h2>6. Prohibited content and activities</h2>
<p>You must not use the Platform for, or in connection with:</p>
<ul><li>illegal goods or services, or any activity that violates Indian law or the law of your location;</li><li>gambling, betting, lotteries, or games of chance for money;</li><li>adult, sexually explicit or obscene content, or any content involving the sexual exploitation of children;</li><li>money laundering, terror financing, fraud, phishing, or collecting payments under false pretences;</li><li>weapons, drugs, tobacco, counterfeit goods or other restricted items;</li><li>charity appeals, donations, crowdfunding, political fundraising, chit funds, multi-level marketing, pyramid schemes, or unlicensed financial or investment services;</li><li>harassment, hate speech, defamation, or violating someone’s privacy or intellectual property;</li><li>uploading malware, scraping, reverse-engineering, or trying to gain unauthorized access to the Platform or to other users’ accounts;</li><li>person-to-person money transfers, remittances, loans, or payments not linked to genuine appreciation or a listed purchase;</li><li>real-money games, cryptocurrency, virtual digital assets, alcohol, or live animals and animal products;</li><li>any category that Razorpay or the RBI does not permit.</li></ul>
<h2>7. Your responsibilities</h2>
<ul><li>Use the Platform lawfully and respectfully, and only for your own account.</li><li>Check the amount and the Creator before you pay.</li><li>Do not upload content you do not have the right to share, and do not post another person’s sensitive personal data without their consent.</li><li>Do not impersonate anyone or create an account for someone else without permission.</li></ul>
<h2>8. Content and intellectual property</h2>
<p>You keep ownership of the messages and material you submit. You give Thankses a non-exclusive, worldwide, royalty-free licence to host and display them on the Platform, including to the Creator you addressed. The Thankses name, logo, software, design and gift stickers are our original artwork and belong to us. You may share a sticker you received to thank a Creator, but you may not sell, alter or pass it off as your own. Other names, such as Claude, belong to their owners and are used only to describe a Workshop. We are independent and not affiliated with them. We may remove content that breaks these terms or the law.</p>
<h3>Content rules and takedown</h3>
<p>You must not host, display, upload or share any information that:</p>
<ul><li>belongs to another person and you have no right to it;</li><li>is obscene, pornographic, paedophilic, invasive of privacy (including bodily privacy), insulting or harassing on the basis of gender, or racially or ethnically objectionable;</li><li>is harmful to children, or relates to money laundering or gambling;</li><li>infringes a patent, trademark, copyright or other proprietary right;</li><li>deceives or misleads about where a message comes from, or is knowingly false or misleading;</li><li>impersonates another person, including by AI-generated or altered audio, images or video that could pass as real;</li><li>threatens the unity, integrity, defence, security or sovereignty of India, friendly relations with other countries or public order, or incites an offence;</li><li>contains a virus or harmful code, or otherwise breaks any law.</li></ul>
<p>If you break these rules we may remove content, suspend or close your account, withhold payouts and report the matter to authorities. You may also be liable under the Information Technology Act, 2000 and other laws. We act on court orders and lawful government notices within the time the IT Rules require. We remind users of these terms and the Privacy Policy at least once every three months.</p>
<h2>9. Communications</h2>
<p>You agree to receive transactional messages about your payments, passes and account by email. You can opt out of promotional messages at any time through the message itself or by writing to us. Promotional messages are sent only if you have agreed to receive them. Important account messages will still be sent.</p>
<h2>10. Third-party services and links</h2>
<p>Payments use Razorpay’s checkout and are also subject to Razorpay’s terms and privacy policy. The Platform may link to third-party sites that we do not control. We are not responsible for them.</p>
<h2>11. Suspension and termination</h2>
<p>We may suspend or close an account, remove content or withhold payouts if you breach these terms, if the law requires it, or if we reasonably suspect misuse. You may stop using the Platform and cancel a Platform Plan at any time as set out in the <a href="/refund">Refund & Cancellation Policy</a>. Clauses that by their nature should continue after termination do continue.</p>
<h2>12. Disclaimers and limits of liability</h2>
<ul><li>The Platform is provided “as is” and “as available”. We do not promise it will be uninterrupted or error-free.</li><li>Thankses is not responsible for what Creators say or do, or for any dispute between a Supporter and a Creator.</li><li>To the extent the law permits, our total liability to you is limited to the higher of the amount of the payment in dispute or the fees you paid to Thankses in the 12 months before the claim, and we are not liable for indirect or consequential loss.</li><li>Nothing in these terms limits liability that cannot be limited by law, or your rights as a consumer under the Consumer Protection Act, 2019.</li><li>We are not liable for delay or failure caused by events beyond our reasonable control, such as outages, natural disasters, epidemics, government action or failures of banks or payment networks.</li></ul>
<h2>13. Indemnity</h2>
<p>To the extent permitted by law, you agree to compensate Thankses for losses, penalties and reasonable costs arising from your breach of these terms or of the law, or a third-party claim based on your content.</p>
<h2>14. International users and sanctions</h2>
<p>Thankses accepts payments in INR only and is operated from India. If you use the Platform from outside India, you are responsible for following the laws of your location. You must not use the Platform if you are a person or entity subject to applicable sanctions.</p>
<h2>15. Privacy, refunds and other policies</h2>
<p>Our <a href="/privacy">Privacy Policy</a>, <a href="/refund">Refund & Cancellation Policy</a>, <a href="/shipping">Shipping & Delivery Policy</a> and <a href="/transparency">Transparency Policy</a> are part of these terms. Workshop registrations also follow the specific terms shown at registration.</p>
<h2>16. Governing law and dispute resolution</h2>
<ul><li>These terms are governed by the laws of India.</li><li>Please first raise any complaint with our Grievance Officer (see clause 19 below).</li><li>A dispute that is not resolved within 30 days will be settled by arbitration under the Arbitration and Conciliation Act, 1996, by a sole arbitrator appointed by mutual consent or, failing that, as the Act provides. The seat is Thiruvananthapuram, Kerala, and the language is English.</li><li>Subject to that, the courts at <strong>Thiruvananthapuram, Kerala, India</strong> have exclusive jurisdiction.</li><li>This clause does not take away a consumer’s right to approach a Consumer Commission under the Consumer Protection Act, 2019.</li></ul>
<h2>17. General</h2>
<ul><li><strong>Severability.</strong> If a part of these terms is held invalid, the rest stays in force.</li><li><strong>No waiver.</strong> Not enforcing a right now does not waive it later.</li><li><strong>Notices.</strong> We may give notice by email or on the Platform. You may write to us at support@thankses.com.</li><li><strong>Changes.</strong> We may update these terms. The date at the top shows the latest version. We will tell you about significant changes by email or on the Platform. Continued use after a change takes effect means you accept it. Changes do not affect payments already made.</li><li><strong>Entire agreement.</strong> These terms and the policies listed above are the whole agreement between you and Thankses.</li></ul>
<h2>18. Business details</h2>
<dl className="cbox idbox">
<div><dt>Legal / trade name</dt><dd>Alin George (Proprietor), trading as Thankses</dd></div>
<div><dt>Constitution</dt><dd>Sole Proprietorship · MSME (Udyam) registered</dd></div>
<div><dt>Registered address</dt><dd>TC 2/3872/64, Loka, Avenue Lane, Sainik Nagar, Kazhakuttam, Thiruvananthapuram, Kerala 695585, India</dd></div>
<div><dt>GSTIN</dt><dd>32AMYPG0428Q1ZK</dd></div>
<div><dt>Udyam registration</dt><dd>UDYAM-KL-12-0153604</dd></div>
<div><dt>Email</dt><dd><a href="mailto:support@thankses.com">support@thankses.com</a></dd></div>
<div><dt>Phone</dt><dd><a href="tel:+919778310646">+91 97783 10646</a></dd></div>
</dl>
<h2>19. Grievance Officer</h2>
<dl className="cbox idbox">
<div><dt>Name</dt><dd>Alin George (Proprietor)</dd></div>
<div><dt>Email</dt><dd><a href="mailto:support@thankses.com?subject=Grievance">support@thankses.com</a> (subject “Grievance”)</dd></div>
<div><dt>Phone</dt><dd><a href="tel:+919778310646">+91 97783 10646</a></dd></div>
<div><dt>Timeline</dt><dd>We acknowledge every complaint within 24 hours with a ticket number and a copy of your complaint, and resolve it within 7 days. Requests to remove unlawful content are resolved within 36 hours. Complaints about intimate, nude or impersonating imagery of a person are acted on within 2 hours.</dd></div>
<div><dt>Appeal</dt><dd>If you are unhappy with our decision on a content or account complaint, you may appeal to the Grievance Appellate Committee at <a href="https://gac.gov.in" target="_blank" rel="noopener noreferrer">gac.gov.in</a> within 30 days.</dd></div>
<div><dt>Consumer helpline</dt><dd>National Consumer Helpline <a href="tel:1915">1915</a></dd></div>
</dl>
<p>You can also reach us through <a href="/contact">Contact Us</a>.</p>
    </CompanyFrame>
  );
}
