import type { Metadata } from "next";

import { CompanyFrame } from "./frame";

export const metadata: Metadata = {
  title: 'Contact us',
  description: 'Email: support@thankses.com (subject “Grievance”)',
  alternates: { canonical: "/contact" },
};

export function ContactPage() {
  return (
    <CompanyFrame id="contact">
      <h1>Contact <em>us</em></h1>
<h2>Grievance</h2>
<p>Email: <a href="mailto:support@thankses.com?subject=Grievance">support@thankses.com</a> (subject “Grievance”)</p>
<p>Phone: <a href="tel:+919778310646">+91 97783 10646</a></p>
    </CompanyFrame>
  );
}
