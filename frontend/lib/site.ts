/** Published legal copy date. Pages and the sitemap read this instead of a pasted sentence. */
export const legalPublishedOn = "2026-12-13";

export function legalUpdatedLabel(iso = legalPublishedOn): string {
  const [year, month, day] = iso.split("-").map(Number);
  return new Intl.DateTimeFormat("en-US", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(year, month - 1, day)));
}

export function copyrightYear(now = new Date()): number {
  return now.getFullYear();
}
