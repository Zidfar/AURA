import { createFileRoute, useNavigate, Outlet } from "@tanstack/react-router";
import { useEffect, useState, useMemo } from "react";
import { supabase } from "@/integrations/supabase/client";
import {
  CATEGORY_LABEL, CATEGORY_ICON, STATUS_LABEL, STATUS_TONE, URGENCY_LABEL,
} from "@/lib/reports";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import { Loader2, Search, MapPin, CalendarDays, ChevronRight } from "lucide-react";

export const Route = createFileRoute("/_app/admin/reports")({
  head: () => ({ meta: [{ title: "Kelola Laporan" }] }),
  component: AdminReportsPage,
});

interface Report {
  id: string;
  category: keyof typeof CATEGORY_LABEL;
  title: string;
  description: string;
  status: keyof typeof STATUS_LABEL;
  urgency: keyof typeof URGENCY_LABEL;
  address: string | null;
  created_at: string;
}

export default function AdminReportsPage() {
  const navigate = useNavigate();
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [filterStatus, setFilterStatus] = useState("all");
  const [filterCategory, setFilterCategory] = useState("all");

  useEffect(() => {
    const fetch = async () => {
      const { data, error } = await supabase
        .from("reports")
        .select("id,category,title,description,status,urgency,address,created_at")
        .order("created_at", { ascending: false });
      if (error) return;
      setReports((data ?? []) as Report[]);
      setLoading(false);
    };
    fetch();

    const ch = supabase
      .channel("reports-list")
      .on("postgres_changes", { event: "*", schema: "public", table: "reports" }, fetch)
      .subscribe();
    return () => { supabase.removeChannel(ch); };
  }, []);

  const filtered = useMemo(() => reports.filter((r) =>
    (filterStatus === "all" || r.status === filterStatus) &&
    (filterCategory === "all" || r.category === filterCategory) &&
    (r.title.toLowerCase().includes(search.toLowerCase()) ||
      (r.address ?? "").toLowerCase().includes(search.toLowerCase()))
  ), [reports, filterStatus, filterCategory, search]);

  return (
    <div className="space-y-5">
      {/* Header */}
      <div>
        <h2 className="text-xl font-bold tracking-tight md:text-2xl">Kelola Laporan</h2>
        <p className="text-sm text-muted-foreground">{reports.length} total laporan masuk</p>
      </div>

      {/* Filters */}
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Cari judul atau lokasi..."
            className="pl-9"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <Select value={filterStatus} onValueChange={setFilterStatus}>
          <SelectTrigger className="h-9 w-full sm:w-44"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Semua Status</SelectItem>
            {Object.entries(STATUS_LABEL).map(([k, v]) => (
              <SelectItem key={k} value={k}>{v}</SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={filterCategory} onValueChange={setFilterCategory}>
          <SelectTrigger className="h-9 w-full sm:w-44"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Semua Kategori</SelectItem>
            {Object.entries(CATEGORY_LABEL).map(([k, v]) => (
              <SelectItem key={k} value={k}>{v}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* List */}
      {loading ? (
        <div className="flex h-64 items-center justify-center">
          <Loader2 className="h-7 w-7 animate-spin text-primary" />
        </div>
      ) : filtered.length === 0 ? (
        <Card className="flex h-40 items-center justify-center text-sm text-muted-foreground italic">
          Tidak ada laporan ditemukan.
        </Card>
      ) : (
        <div className="space-y-2">
          {filtered.map((r) => {
            const Icon = CATEGORY_ICON[r.category as keyof typeof CATEGORY_ICON];
            const date = new Date(r.created_at).toLocaleDateString("id-ID", {
              day: "numeric", month: "short", year: "numeric",
            });
            return (
              <Card
                key={r.id}
                className="flex cursor-pointer items-center gap-3 border border-border p-3 transition-all hover:bg-secondary/20 hover:shadow-md active:scale-[0.995] md:p-4"
                onClick={() => navigate({ to: "/admin/reports/$id", params: { id: r.id } })}
              >
                {/* Icon */}
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                  <Icon className="h-4 w-4 text-primary" />
                </div>

                {/* Content */}
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="truncate text-sm font-semibold">{r.title}</p>
                    <Badge variant="outline" className={`shrink-0 text-[10px] px-1.5 ${STATUS_TONE[r.status as keyof typeof STATUS_LABEL]}`}>
                      {STATUS_LABEL[r.status as keyof typeof STATUS_LABEL]}
                    </Badge>
                  </div>
                  <p className="mt-0.5 line-clamp-1 text-xs text-muted-foreground">{r.description}</p>
                  <div className="mt-1.5 flex flex-wrap items-center gap-3 text-[10px] text-muted-foreground">
                    <span className="flex items-center gap-1">
                      <MapPin className="h-3 w-3" />{r.address || "GPS Location"}
                    </span>
                    <span className="flex items-center gap-1">
                      <CalendarDays className="h-3 w-3" />{date}
                    </span>
                    <span className="rounded-full bg-secondary/60 px-2 py-0.5">
                      {URGENCY_LABEL[r.urgency as keyof typeof URGENCY_LABEL]}
                    </span>
                  </div>
                </div>

                <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}