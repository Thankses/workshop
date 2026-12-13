import { notFound, redirect } from "next/navigation";

import { ConfirmationScreen } from "../../../components/workshop/confirmation-screen";
import { WorkshopFrame } from "../../../components/workshop/frame";
import { appleSignInEnabled, firebasePublicConfig } from "../../../lib/public-config";
import { fetchRegistration, type RegistrationPage } from "../../../lib/workshop";

export const dynamic = "force-dynamic";

async function load(id: string, nextPath: string): Promise<RegistrationPage> {
  const response = await fetchRegistration(id);
  if (response.status === 401) {
    redirect(`/signin?next=${encodeURIComponent(nextPath)}`);
  }
  if (response.status === 404 || response.status === 403) {
    notFound();
  }
  if (!response.ok) {
    throw new Error("Registration could not be loaded");
  }
  return (await response.json()) as RegistrationPage;
}

export default async function ConfirmationPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const registration = await load(id, `/registrations/${id}`);
  return (
    <WorkshopFrame
      cancelled={false}
      banner={null}
      signedIn
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath={`/registrations/${id}`}
    >
      <ConfirmationScreen registration={registration} tab="pass" />
    </WorkshopFrame>
  );
}
