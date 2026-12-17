import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { AppreciateScreen } from "../../../../components/workshop/appreciate-screen";
import { WorkshopFrame } from "../../../../components/workshop/frame";
import { appleSignInEnabled, firebasePublicConfig } from "../../../../lib/public-config";
import { fetchHost } from "../../../../lib/workshop";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ hostSlug: string }>;
}): Promise<Metadata> {
  const { hostSlug } = await params;
  const workshop = await fetchHost(hostSlug);
  return { title: workshop ? `Appreciate ${workshop.host.name}` : "Thankses" };
}

export default async function AppreciatePage({
  params,
}: {
  params: Promise<{ hostSlug: string }>;
}) {
  const { hostSlug } = await params;
  const workshop = await fetchHost(hostSlug);
  if (!workshop) {
    notFound();
  }
  return (
    <WorkshopFrame
      cancelled={false}
      banner={null}
      signedIn={Boolean(workshop.viewer)}
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath={workshop.paths.appreciate}
    >
      <AppreciateScreen workshop={workshop} mode="thanks" backHref={workshop.paths.landing} />
    </WorkshopFrame>
  );
}
