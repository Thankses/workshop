"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ApiError, api } from "../../lib/api";
import { adminPath } from "../../lib/admin-path";
import type { HostRecord } from "../../lib/editor";

export function HostProfile({ hostId }: { hostId: string }) {
  const router = useRouter();
  const [host, setHost] = useState<HostRecord | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    if (!toast) {
      return;
    }
    const timer = window.setTimeout(() => setToast(null), 3200);
    return () => window.clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    let gone = false;
    api<{ host: HostRecord }>(`/admin/hosts/${hostId}`)
      .then((body) => {
        if (!gone) {
          setHost(body.host);
        }
      })
      .catch((error: unknown) => {
        if (gone) {
          return;
        }
        if (error instanceof ApiError && (error.code === "unauthorized" || error.code === "forbidden")) {
          router.replace(adminPath());
          return;
        }
        setToast(error instanceof Error ? error.message : "Something went wrong");
      });
    return () => {
      gone = true;
    };
  }, [hostId, router]);

  async function save() {
    if (!host) {
      return;
    }
    try {
      const saved = await api<{ host: HostRecord }>(`/admin/hosts/${host.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          name: host.name,
          headline: host.headline,
          email: host.email,
          phone: host.phone,
          linkedin: host.linkedin ?? "",
          bio: host.bio ?? "",
          github: host.github ?? "",
          x: host.x ?? "",
          youtube: host.youtube ?? "",
          website: host.website ?? "",
        }),
      });
      setHost(saved.host);
      setToast("Host profile saved");
    } catch (error) {
      setToast(error instanceof Error ? error.message : "Something went wrong");
    }
  }

  if (!host) {
    return (
      <section className="screen" id="admin">
        <main>
          <p className="fine">Loading…</p>
        </main>
      </section>
    );
  }

  return (
    <section className="screen" id="admin">
      <header>
        <a className="brand" href="/claude-workshop">
          <img data-logo="" alt="" width={30} height={30} src="/brand/logo.png" />
          Thankses
        </a>
        <a className="quiet" href={adminPath()}>
          Admin console →
        </a>
      </header>
      <main>
        <div className="info">
          <div className="badge">
            <span className="over">Host profile · {host.added_by}</span>
          </div>
          <h1 className="hero">
            <em>{host.initials}</em>
            <span>{host.name}</span>
          </h1>
          <p className="fine">Photo upload arrives with the media library. Until then, initials stand in.</p>
        </div>
        <div className="pay">
          <div className="hfld">
            <ProfileField label="Full name" value={host.name} onChange={(name) => setHost({ ...host, name })} />
            <ProfileField label="Headline" value={host.headline} onChange={(headline) => setHost({ ...host, headline })} />
            <label className="field">
              <span>Bio</span>
              <textarea value={host.bio ?? ""} onChange={(event) => setHost({ ...host, bio: event.target.value })} />
            </label>
            <ProfileField label="Email" value={host.email} onChange={(email) => setHost({ ...host, email })} />
            <ProfileField label="Phone" value={host.phone} onChange={(phone) => setHost({ ...host, phone })} />
            <ProfileField
              label="LinkedIn"
              value={host.linkedin ?? ""}
              onChange={(linkedin) => setHost({ ...host, linkedin })}
            />
            <ProfileField label="GitHub" value={host.github ?? ""} onChange={(github) => setHost({ ...host, github })} />
            <ProfileField label="X" value={host.x ?? ""} onChange={(x) => setHost({ ...host, x })} />
            <ProfileField label="YouTube" value={host.youtube ?? ""} onChange={(youtube) => setHost({ ...host, youtube })} />
            <ProfileField
              label="Website"
              value={host.website ?? ""}
              onChange={(website) => setHost({ ...host, website })}
            />
          </div>
          <button type="button" className="btn red" onClick={() => void save()}>
            Save profile
          </button>
        </div>
      </main>
      {toast ? (
        <div className="toast" role="status">
          {toast}
        </div>
      ) : null}
    </section>
  );
}

function ProfileField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <input value={value} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}
