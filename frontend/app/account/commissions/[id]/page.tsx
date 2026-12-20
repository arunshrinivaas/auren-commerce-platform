import { BespokeCommissionDetailView } from "@/components/bespoke/BespokeCommissionDetailView";

export const dynamic = "force-dynamic";

interface CommissionDetailPageProps {
  params: Promise<{ id: string }>;
}

export default async function AccountCommissionDetailPage({
  params,
}: CommissionDetailPageProps) {
  const { id } = await params;
  return <BespokeCommissionDetailView commissionId={id} />;
}
