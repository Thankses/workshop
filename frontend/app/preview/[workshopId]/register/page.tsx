import { PreviewShell } from "../../../../components/workshop/preview-shell";
import { RegisterScreen } from "../../../../components/workshop/register-screen";

export const dynamic = "force-dynamic";

export default async function PreviewRegisterPage({
  params,
  searchParams,
}: {
  params: Promise<{ workshopId: string }>;
  searchParams: Promise<{ plan?: string }>;
}) {
  const { workshopId } = await params;
  const query = await searchParams;
  return (
    <PreviewShell id={workshopId} nextPath={`/preview/${workshopId}/register`}>
      {(workshop) => <RegisterScreen workshop={workshop} plan={query.plan ?? null} />}
    </PreviewShell>
  );
}
