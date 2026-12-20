import { Wizard } from "../../../../../components/workshop/wizard";
import { WorkshopFrame } from "../../../../../components/workshop/frame";
import { adminPath } from "../../../../../lib/admin-path";
import { appleSignInEnabled, firebasePublicConfig } from "../../../../../lib/public-config";

export const dynamic = "force-dynamic";

export default async function EditAdminWorkshopPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <WorkshopFrame
      cancelled={false}
      banner={null}
      signedIn
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath={adminPath(`workshops/${id}/edit`)}
    >
      <Wizard mode="admin" initialStep={2} workshopId={id} />
    </WorkshopFrame>
  );
}
