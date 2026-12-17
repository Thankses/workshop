import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { WorkshopFrame } from "../../../../components/workshop/frame";
import { RegisterScreen } from "../../../../components/workshop/register-screen";
import { appleSignInEnabled, firebasePublicConfig } from "../../../../lib/public-config";
import { fetchWorkshop } from "../../../../lib/workshop";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const workshop = await fetchWorkshop(slug);
  return { title: workshop ? `Register · ${workshop.title}` : "Thankses" };
}

export default async function RegisterPage({
  params,
  searchParams,
}: {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{ plan?: string }>;
}) {
  const { slug } = await params;
  const query = await searchParams;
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
      nextPath={`${workshop.paths.register}${query.plan ? `?plan=${query.plan}` : ""}`}
    >
      <RegisterScreen
        workshop={workshop}
        plan={query.plan ?? null}
        config={firebasePublicConfig()}
        appleEnabled={appleSignInEnabled()}
      />
    </WorkshopFrame>
  );
}
