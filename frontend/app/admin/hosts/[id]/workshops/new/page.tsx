import { EditCurrentSession } from "../../../../../../components/workshop/edit-current";
import { WorkshopFrame } from "../../../../../../components/workshop/frame";
import { adminPath } from "../../../../../../lib/admin-path";
import { appleSignInEnabled, firebasePublicConfig } from "../../../../../../lib/public-config";

export const dynamic = "force-dynamic";

export default function HostOnBehalfPage() {
  return (
    <WorkshopFrame
      cancelled={false}
      banner={null}
      signedIn
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath={adminPath()}
    >
      <EditCurrentSession />
    </WorkshopFrame>
  );
}
