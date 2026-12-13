import { LandingScreen } from "../../../components/workshop/landing";
import { PreviewShell } from "../../../components/workshop/preview-shell";

export const dynamic = "force-dynamic";

export default async function PreviewPage({ params }: { params: Promise<{ workshopId: string }> }) {
  const { workshopId } = await params;
  return (
    <PreviewShell id={workshopId} nextPath={`/preview/${workshopId}`}>
      {(workshop) => <LandingScreen workshop={workshop} />}
    </PreviewShell>
  );
}
