import { AdminScreen } from "../../components/workshop/admin-screen";
import { WorkshopFrame } from "../../components/workshop/frame";
import { appleSignInEnabled, firebasePublicConfig } from "../../lib/public-config";

export const dynamic = "force-dynamic";

export default function AdminPage() {
  return (
    <WorkshopFrame
      cancelled={false}
      banner={null}
      signedIn
      config={firebasePublicConfig()}
      appleEnabled={appleSignInEnabled()}
      nextPath="/admin"
    >
      <AdminScreen />
    </WorkshopFrame>
  );
}
