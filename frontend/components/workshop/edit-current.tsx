"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { api } from "../../lib/api";
import type { WorkshopRecord } from "../../lib/editor";

export function EditCurrentSession() {
  const router = useRouter();

  useEffect(() => {
    let gone = false;
    api<{ workshops: WorkshopRecord[] }>("/admin/workshops")
      .then((list) => {
        if (gone) {
          return;
        }
        const current = list.workshops.find((workshop) => workshop.status === "published") ?? list.workshops[0];
        router.replace(current ? `/admin/workshops/${current.id}/edit` : "/admin");
      })
      .catch(() => {
        if (!gone) {
          router.replace("/admin");
        }
      });
    return () => {
      gone = true;
    };
  }, [router]);

  return (
    <section className="screen" id="admin">
      <main>
        <p className="fine">Loading…</p>
      </main>
    </section>
  );
}
