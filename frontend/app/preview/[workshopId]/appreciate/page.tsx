import { AppreciateScreen } from "../../../../components/workshop/appreciate-screen";
import { PreviewShell } from "../../../../components/workshop/preview-shell";

export const dynamic = "force-dynamic";

export default async function PreviewAppreciatePage({
  params,
}: {
  params: Promise<{ workshopId: string }>;
}) {
  const { workshopId } = await params;
  return (
    <PreviewShell id={workshopId} nextPath={`/preview/${workshopId}/appreciate`}>
      {(workshop) => (
        <AppreciateScreen workshop={workshop} mode="thanks" backHref={`/preview/${workshopId}`} />
      )}
    </PreviewShell>
  );
}
