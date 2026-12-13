import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { WorkshopFrame } from "../../../components/workshop/frame";
import { LandingScreen } from "../../../components/workshop/landing";
import { appleSignInEnabled, firebasePublicConfig } from "../../../lib/public-config";
import { fetchWorkshop } from "../../../lib/workshop";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const workshop = await fetchWorkshop(slug);
  return { title: workshop ? `${workshop.title} · Thankses` : "Thankses" };
}

export default async function WorkshopPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const workshop = await fetchWorkshop(slug);
  if (!workshop) {
    notFound();
  }
  return (
    <WorkshopFrame
      cancelled={workshop.status === "cancelled"}
      banner={workshop.cancelled_banner}
      signedIn={Boolean(workshop.viewer)}
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath={workshop.paths.landing}
    >
      <LandingScreen workshop={workshop} />
    </WorkshopFrame>
  );
}
