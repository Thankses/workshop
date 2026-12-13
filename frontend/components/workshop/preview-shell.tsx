import { notFound, redirect } from "next/navigation";
import type { ReactNode } from "react";

import { fetchPreview, type WorkshopPage, type WorkshopPreview } from "../../lib/workshop";
import { appleSignInEnabled, firebasePublicConfig } from "../../lib/public-config";
import { PreviewBar } from "./preview-bar";
import { WorkshopFrame } from "./frame";

export async function PreviewShell({
  id,
  nextPath,
  children,
}: {
  id: string;
  nextPath: string;
  children: (workshop: WorkshopPage) => ReactNode;
}) {
  const response = await fetchPreview(id);
  if (response.status === 401) {
    redirect(`/signin?next=${encodeURIComponent(nextPath)}`);
  }
  if (response.status === 403 || response.status === 404) {
    notFound();
  }
  if (!response.ok) {
    throw new Error("Preview could not be loaded");
  }
  const workshop = (await response.json()) as WorkshopPreview;
  return (
    <WorkshopFrame
      cancelled={workshop.status === "cancelled"}
      banner={workshop.cancelled_banner}
      signedIn
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath={nextPath}
    >
      <PreviewBar
        workshopId={workshop.id}
        label={workshop.preview.label}
        editPath={workshop.preview.edit_path}
        canPublish={workshop.preview.can_publish}
      />
      {children(workshop)}
    </WorkshopFrame>
  );
}
