import { cookies } from "next/headers";

import { apiUpstream } from "./upstream";

export type Point = {
  kicker: string | null;
  title: string;
  body: string | null;
  footnote: string | null;
  icon: string;
};

export type Section = {
  upright: string;
  accent: string | null;
  intro: string | null;
  points: Point[];
};

export type HostCard = {
  slug: string;
  name: string;
  first_name: string;
  headline: string;
  role_line: string;
  photo_url: string | null;
  initials: string | null;
  thanks_count: number;
  thanks_label: string;
  linkedin: string | null;
  github: string | null;
  x: string | null;
  youtube: string | null;
  website: string | null;
};

export type Where = {
  mode: string;
  venue: string | null;
  map_url: string | null;
  online_label: string | null;
  online_href: string | null;
  summary: string;
  meet_issued: boolean;
  meet_url: string | null;
};

export type WorkshopPage = {
  slug: string;
  title: string;
  status: string;
  cancelled_banner: string | null;
  hero: { accent: string; landing_lines: string[]; register: string };
  badge: string | null;
  host: HostCard;
  logo_url: string;
  when: { day: string; time: string; pass: string; join: string; diploma: string; starts_at: string };
  where: Where;
  language: string;
  early_open: boolean;
  early_day: string;
  early_banner: string;
  checkout_test_mode: boolean;
  prices: { standard: string; early: string };
  why: Section | null;
  help: Section | null;
  gains: { title: string; body: string | null }[];
  certificate: { upright: string; accent: string | null; body: string | null };
  share: { url: string; text: string; copy: string; whatsapp: string; linkedin: string; x: string; facebook: string };
  whatsapp_url: string | null;
  sessions: { n: number; title: string; body: string }[];
  session_note: string | null;
  cover: { title: string; body: string }[];
  faq: { question: string; answer: string }[];
  terms: { note: string; clauses: { heading: string; body: string }[] };
  viewer: { signed_in: boolean; name: string; email: string; phone: string; registration_id: string | null } | null;
  paths: {
    landing: string;
    register: string;
    helps: string;
    share: string;
    sessions: string;
    faq: string;
    terms: string;
    appreciate: string;
    host: string;
  };
};

export type RegistrationPage = {
  id: string;
  status: string;
  attendee_name: string;
  email: string;
  phone: string;
  amount: string;
  seat: number | null;
  pass_code: string | null;
  pass_token: string | null;
  receipt: string | null;
  title: string;
  language: string;
  host_name: string;
  host_first: string;
  host_slug: string;
  workshop_slug: string;
  logo_url: string;
  when_pass: string;
  when_join: string;
  where_summary: string;
  where: Where;
  whatsapp_url: string | null;
  session_ended: boolean;
  feedback: boolean;
  certificate_code: string | null;
  paths: { landing: string; register: string; appreciate: string; feedback: string };
};

function upstream(): string {
  return apiUpstream();
}

async function cookieHeader(): Promise<string> {
  const jar = await cookies();
  return jar.toString();
}

function isJson(response: Response): boolean {
  return (response.headers.get("content-type") ?? "").includes("application/json");
}

async function readJson<T>(response: Response, missing: string): Promise<T> {
  if (!isJson(response)) {
    throw new Error(missing);
  }
  return (await response.json()) as T;
}

export async function fetchWorkshop(slug: string): Promise<WorkshopPage | null> {
  let response: Response;
  try {
    response = await fetch(`${upstream()}/api/v1/workshops/${encodeURIComponent(slug)}`, {
      headers: { cookie: await cookieHeader() },
      cache: "no-store",
      redirect: "manual",
    });
  } catch {
    throw new Error("Workshop could not be loaded");
  }
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error("Workshop could not be loaded");
  }
  return readJson<WorkshopPage>(response, "Workshop could not be loaded");
}

export async function fetchHost(slug: string): Promise<WorkshopPage | null> {
  let response: Response;
  try {
    response = await fetch(`${upstream()}/api/v1/hosts/${encodeURIComponent(slug)}`, {
      headers: { cookie: await cookieHeader() },
      cache: "no-store",
      redirect: "manual",
    });
  } catch {
    throw new Error("Host could not be loaded");
  }
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error("Host could not be loaded");
  }
  return readJson<WorkshopPage>(response, "Host could not be loaded");
}

export type WorkshopPreview = WorkshopPage & {
  id: string;
  preview: { label: string; edit_path: string; can_publish: boolean };
};

export async function fetchPreview(id: string): Promise<Response> {
  return fetch(`${upstream()}/api/v1/preview/${encodeURIComponent(id)}`, {
    headers: { cookie: await cookieHeader() },
    cache: "no-store",
  });
}

export async function fetchRegistration(id: string): Promise<Response> {
  return fetch(`${upstream()}/api/v1/registrations/${encodeURIComponent(id)}`, {
    headers: { cookie: await cookieHeader() },
    cache: "no-store",
  });
}
