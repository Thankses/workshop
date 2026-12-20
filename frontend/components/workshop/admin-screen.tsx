"use client";

import { useEffect, useState } from "react";

import { AdminSignIn } from "../admin-sign-in";
import { ApiError, api } from "../../lib/api";
import { adminPath } from "../../lib/admin-path";
import type { WorkshopRecord } from "../../lib/editor";

export function AdminScreen() {
  const [workshops, setWorkshops] = useState<WorkshopRecord[]>([]);
  const [counts, setCounts] = useState({ hosts: 0, live: 0, other: 0 });
  const [ready, setReady] = useState(false);
  const [locked, setLocked] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    if (!toast) {
      return;
    }
    const timer = window.setTimeout(() => setToast(null), 3200);
    return () => window.clearTimeout(timer);
  }, [toast]);

  async function load() {
    const [summary, workshopList] = await Promise.all([
      api<{ hosts: number; live: number; other: number }>("/admin/summary"),
      api<{ workshops: WorkshopRecord[] }>("/admin/workshops"),
    ]);
    setCounts(summary);
    setWorkshops(workshopList.workshops);
    setReady(true);
  }

  useEffect(() => {
    let gone = false;
    load().catch((error: unknown) => {
      if (gone) {
        return;
      }
      if (error instanceof ApiError && (error.code === "unauthorized" || error.code === "forbidden")) {
        setLocked(true);
        return;
      }
      setToast(error instanceof Error ? error.message : "Something went wrong");
    });
    return () => {
      gone = true;
    };
  }, []);

  async function publish(workshop: WorkshopRecord) {
    const path =
      workshop.status === "published"
        ? `/host/workshops/${workshop.id}/unpublish`
        : `/host/workshops/${workshop.id}/publish`;
    try {
      await api(path, { method: "POST" });
      setToast(workshop.status === "published" ? "Workshop unpublished" : "Workshop published");
      await load();
    } catch (error) {
      setToast(error instanceof Error ? error.message : "Something went wrong");
    }
  }

  if (locked) {
    return (
      <section className="screen" id="admin">
        <header>
          <a className="brand" href="/claude-workshop">
            <img data-logo="" alt="" width={30} height={30} src="/brand/logo.png" />
            Thankses
          </a>
        </header>
        <main>
          <div className="info">
            <div className="badge">
              <span className="over">Admin console</span>
            </div>
            <h1 className="hero">
              <em>Admin</em>
              <span>sign-in</span>
            </h1>
          </div>
          <div className="pay">
            <div className="head">
              <h2>Admin id and password</h2>
            </div>
            <p className="fine">Use the admin id and password from the server settings.</p>
            <AdminSignIn nextPath={adminPath()} variant="dialog" />
          </div>
        </main>
      </section>
    );
  }

  if (!ready) {
    return (
      <section className="screen" id="admin">
        <main>
          <p className="fine">Loading…</p>
        </main>
        {toast ? (
          <div className="toast" role="status">
            {toast}
          </div>
        ) : null}
      </section>
    );
  }

  const current = workshops.find((workshop) => workshop.status === "published") ?? workshops[0] ?? null;
  const live = current?.status === "published";
  const cancelled = current?.status === "cancelled";

  return (
    <section className="screen" id="admin">
      <header>
        <a className="brand" href="/claude-workshop">
          <img data-logo="" alt="" width={30} height={30} src="/brand/logo.png" />
          Thankses
        </a>
      </header>
      <main>
        <div className="info">
          <div className="badge">
            <span className="over">Admin console</span>
          </div>
          <h1 className="hero">
            <em>Current</em>
            <span>session</span>
          </h1>
          <p className="fine">One workshop is hosted. Edit this session. Another host or session can wait until after it runs.</p>
          <dl className="facts">
            <div>
              <dt>Live</dt>
              <dd>{counts.live}</dd>
            </div>
          </dl>
        </div>
        <div className="pay">
          {current ? (
            <>
              <div className="head">
                <div>
                  <span className="over">{live ? "Live" : cancelled ? "Cancelled" : "Draft"}</span>
                  <h2 style={{ marginTop: 6 }}>{current.title}</h2>
                </div>
              </div>
              <p className="fine">
                {current.host_name} · {current.when_label}
              </p>
              <a className="btn red" href={adminPath(`workshops/${current.id}/edit`)}>
                Edit session
              </a>
              {current.status !== "draft" ? (
                <a className="btn line" href={current.public_path}>
                  View session
                </a>
              ) : null}
              {cancelled ? null : (
                <button type="button" className="btn dark" onClick={() => void publish(current)}>
                  {live ? "Unpublish" : "Publish"}
                </button>
              )}
            </>
          ) : (
            <p className="fine">No session is set up yet.</p>
          )}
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
