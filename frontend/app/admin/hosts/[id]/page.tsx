import { HostProfile } from "../../../../components/workshop/host-profile";
import { WorkshopFrame } from "../../../../components/workshop/frame";
import { adminPath } from "../../../../lib/admin-path";
import { appleSignInEnabled, firebasePublicConfig } from "../../../../lib/public-config";

export const dynamic = "force-dynamic";

export default async function AdminHostPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <WorkshopFrame
      cancelled={false}
      banner={null}
      signedIn
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath={adminPath(`hosts/${id}`)}
    >
      <HostProfile hostId={id} />
    </WorkshopFrame>
  );
}
