import { notFound, redirect } from "next/navigation";

import { ConfirmationScreen } from "../../../../components/workshop/confirmation-screen";
import { WorkshopFrame } from "../../../../components/workshop/frame";
import { appleSignInEnabled, firebasePublicConfig } from "../../../../lib/public-config";
import { fetchRegistration, type RegistrationPage } from "../../../../lib/workshop";

export const dynamic = "force-dynamic";

export default async function CertificatePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const nextPath = `/registrations/${id}/certificate`;
  const response = await fetchRegistration(id);
  if (response.status === 401) {
    redirect(`/signin?next=${encodeURIComponent(nextPath)}`);
  }
  if (!response.ok) {
    notFound();
  }
  const registration = (await response.json()) as RegistrationPage;
  return (
    <WorkshopFrame
      cancelled={false}
      banner={null}
      signedIn
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath={nextPath}
    >
      <ConfirmationScreen registration={registration} tab="cert" />
    </WorkshopFrame>
  );
}
