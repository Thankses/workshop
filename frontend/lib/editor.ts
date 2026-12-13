export type HostRecord = {
  id: string;
  name: string;
  headline: string;
  bio: string | null;
  email: string;
  phone: string;
  linkedin: string | null;
  github: string | null;
  x: string | null;
  youtube: string | null;
  website: string | null;
  slug: string;
  initials: string | null;
  added_by: string;
  workshop_count: number;
  version: number;
};

export type WorkshopRecord = {
  id: string;
  title: string;
  slug: string;
  status: string;
  host_id: string;
  host_name: string;
  created_by: string;
  when_label: string;
  public_path: string;
  edit_path: string;
  version: number;
};

export type EditorWorkshop = {
  id: string;
  version: number;
  status: string;
  slug: string;
  created_by: string;
  title: string;
  description: string;
  topics: string;
  date: string;
  seats: number;
  starts: string;
  ends: string;
  mode: string;
  mode_label: string;
  venue: string;
  map_url: string;
  meet_url: string;
  language: string;
  standard_rupees: number;
  early_rupees: number;
  early_ends: string;
  why_headline: string;
  why_intro: string;
  why: string;
  help_headline: string;
  help_intro: string;
  help: string;
  registered: number;
  host: HostRecord;
  when_label: string;
  public_path: string;
  public_url: string;
  edit_path: string;
};

export type WorkshopDraft = {
  title: string;
  description: string;
  topics: string;
  date: string;
  seats: number;
  starts: string;
  ends: string;
  mode: string;
  venue: string;
  map_url: string;
  meet_url: string;
  language: string;
  standard_rupees: number;
  early_rupees: number;
  early_ends: string;
  why_headline: string;
  why_intro: string;
  why: string;
  help_headline: string;
  help_intro: string;
  help: string;
};

export const emptyDraft = (): WorkshopDraft => ({
  title: "",
  description: "",
  topics: "",
  date: "",
  seats: 50,
  starts: "",
  ends: "",
  mode: "in_person",
  venue: "",
  map_url: "",
  meet_url: "",
  language: "English",
  standard_rupees: 0,
  early_rupees: 0,
  early_ends: "",
  why_headline: "",
  why_intro: "",
  why: "",
  help_headline: "",
  help_intro: "",
  help: "",
});

export function draftFrom(workshop: EditorWorkshop): WorkshopDraft {
  return {
    title: workshop.title,
    description: workshop.description,
    topics: workshop.topics,
    date: workshop.date,
    seats: workshop.seats,
    starts: workshop.starts,
    ends: workshop.ends,
    mode: workshop.mode,
    venue: workshop.venue,
    map_url: workshop.map_url,
    meet_url: workshop.meet_url,
    language: workshop.language,
    standard_rupees: workshop.standard_rupees,
    early_rupees: workshop.early_rupees,
    early_ends: workshop.early_ends,
    why_headline: workshop.why_headline,
    why_intro: workshop.why_intro,
    why: workshop.why,
    help_headline: workshop.help_headline,
    help_intro: workshop.help_intro,
    help: workshop.help,
  };
}
