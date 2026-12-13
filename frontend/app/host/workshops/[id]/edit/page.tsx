import { Wizard } from "../../../../../components/workshop/wizard";
import { WorkshopFrame } from "../../../../../components/workshop/frame";
import { appleSignInEnabled, firebasePublicConfig } from "../../../../../lib/public-config";

export const dynamic = "force-dynamic";

export default async function EditHostWorkshopPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <WorkshopFrame
      cancelled={false}
      banner={null}
      signedIn
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath={`/host/workshops/${id}/edit`}
    >
      <Wizard
        mode="host"
        initialStep={2}
        workshopId={id}
        config={firebasePublicConfig()}
        appleEnabled={appleSignInEnabled()}
        nextPath={`/host/workshops/${id}/edit`}
      />
    </WorkshopFrame>
  );
}
