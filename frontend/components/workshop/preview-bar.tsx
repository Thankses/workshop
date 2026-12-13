"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { api } from "../../lib/api";
import type { EditorWorkshop } from "../../lib/editor";

export function PreviewBar({
  workshopId,
  label,
  editPath,
  canPublish,
}: {
  workshopId: string;
  label: string;
  editPath: string;
  canPublish: boolean;
}) {
  const router = useRouter();
  const [done, setDone] = useState<EditorWorkshop | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  async function publish() {
    try {
      const live = await api<EditorWorkshop>(`/host/workshops/${workshopId}/publish`, { method: "POST" });
      setDone(live);
    } catch (error) {
      setToast(error instanceof Error ? error.message : "Something went wrong");
    }
  }

  return (
    <>
      <div className="pvbar" id="pvBar">
        <span>{label}</span>
        <button type="button" onClick={() => router.push(editPath)}>
          Edit
        </button>
        {canPublish ? (
          <button type="button" className="pub" onClick={() => void publish()}>
            Publish
          </button>
        ) : null}
      </div>
      {toast ? (
        <div className="toast" role="status">
          {toast}
        </div>
      ) : null}
      {done ? (
        <div className="veil">
          <div className="dialog small">
            <b>Workshop published</b>
            <span className="fine">
              {done.title} is now live.
              <br />
              {done.public_url}
            </span>
            <a className="btn dark" href={done.public_path}>
              View workshop page
            </a>
            <button type="button" className="text" onClick={() => setDone(null)}>
              Done
            </button>
          </div>
        </div>
      ) : null}
    </>
  );
}
