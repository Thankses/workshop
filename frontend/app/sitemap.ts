import type { MetadataRoute } from "next";

import { legalPublishedOn } from "../lib/site";

const PAGES = ["about", "pricing", "contact", "terms", "privacy", "refund", "shipping", "transparency"];

export default function sitemap(): MetadataRoute.Sitemap {
  return PAGES.map((page) => ({
    url: `/${page}`,
    lastModified: new Date(`${legalPublishedOn}T00:00:00+05:30`),
  }));
}
