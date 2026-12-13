import { copyrightYear } from "../../lib/site";

const COMPANY = [
  ["About Us", "/about"],
  ["Pricing & Services", "/pricing"],
  ["Contact Us", "/contact"],
] as const;

const POLICIES = [
  ["Terms & Conditions", "/terms"],
  ["Privacy Policy", "/privacy"],
  ["Refund & Cancellation Policy", "/refund"],
  ["Shipping & Delivery Policy", "/shipping"],
  ["Transparency Policy", "/transparency"],
] as const;

export function CompanyFooter() {
  const year = copyrightYear();
  return (
    <footer className="foot">
      <div className="fgrid">
        <div className="fcol fbrand">
          <b className="lf-brand">Thankses</b>
          <p>Makes Appreciation Happen.</p>
        </div>
        <div className="fcol">
          <h4>Company</h4>
          {COMPANY.map(([label, href]) => (
            <a key={href} href={href}>
              {label}
            </a>
          ))}
        </div>
        <div className="fcol">
          <h4>Policies</h4>
          {POLICIES.map(([label, href]) => (
            <a key={href} href={href}>
              {label}
            </a>
          ))}
        </div>
      </div>
      <div className="fbase">
        <span>© {year} Thankses. All rights reserved.</span>
        <span>All prices in INR (₹) · Payments secured by Razorpay · We never store card or UPI credentials</span>
      </div>
    </footer>
  );
}
