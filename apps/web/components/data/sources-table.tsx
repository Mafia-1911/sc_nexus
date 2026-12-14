import { Provenance } from "@/components/data-badge";
import { SourcesBoard } from "@/components/data/sources-board";
import { ErrorNote } from "@/components/kpi-strip";
import { Card, CardFooter, CardHeader } from "@/components/ui/card";
import { api } from "@/lib/api/server";

/** Source registry (05 §4 Data & Models): mode, two-strikes state, freshness, rows, licence and
 *  what each source gives us; filter by status in the client board. */
export async function SourcesTable() {
  const { data, error } = await (await api()).GET("/api/v1/sources");
  if (error || !data) return <ErrorNote what="sources" />;
  const rows = data.data.filter((s) => s.tier !== "P2");
  return (
    <Card>
      <CardHeader
        title="Data sources"
        subtitle="Every source the platform reads, the mode it runs in, whether it can be trusted right now, and exactly what we take from it"
      />
      <SourcesBoard rows={rows} />
      <CardFooter>
        <Provenance meta={data.meta} />
      </CardFooter>
    </Card>
  );
}
