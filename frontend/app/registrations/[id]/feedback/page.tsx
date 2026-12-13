import { notFound, redirect } from "next/navigation";

import { AppreciateScreen } from "../../../../components/workshop/appreciate-screen";
import { WorkshopFrame } from "../../../../components/workshop/frame";
import { appleSignInEnabled, firebasePublicConfig } from "../../../../lib/public-config";
import { fetchRegistration, fetchWorkshop, type RegistrationPage } from "../../../../lib/workshop";

export const dynamic = "force-dynamic";

export default async function FeedbackPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const nextPath = `/registrations/${id}/feedback`;
  const response = await fetchRegistration(id);
  if (response.status === 401) {
    redirect(`/signin?next=${encodeURIComponent(nextPath)}`);
  }
  if (!response.ok) {
    notFound();
  }
  const registration = (await response.json()) as RegistrationPage;
  const workshop = await fetchWorkshop(registration.workshop_slug);
  if (!workshop) {
    notFound();
  }
  return (
    <WorkshopFrame
      cancelled={false}
      banner={null}
      signedIn
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath={nextPath}
    >
      <AppreciateScreen workshop={workshop} mode="feedback" backHref={registration.paths.landing} />
    </WorkshopFrame>
  );
}
