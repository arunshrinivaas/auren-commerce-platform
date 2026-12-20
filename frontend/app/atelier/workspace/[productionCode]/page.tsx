import { AtelierOrderDetailView } from "@/components/atelier/AtelierOrderDetailView";

export const dynamic = "force-dynamic";

interface AtelierOrderDetailPageProps {
  params: Promise<{ productionCode: string }>;
}

export default async function AtelierOrderDetailPage({
  params,
}: AtelierOrderDetailPageProps) {
  const { productionCode } = await params;
  return <AtelierOrderDetailView productionCode={productionCode} />;
}
