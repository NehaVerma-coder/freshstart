import TracePanel from "@/components/TracePanel";

export default function HomePage() {
  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-8 md:flex-row md:items-start">
      <section aria-labelledby="page-title" className="flex-1 rounded-lg border bg-white p-6">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
          FreshStart · Slice 0 Scaffold
        </p>
        <h1 id="page-title" className="mt-1 text-2xl font-bold text-slate-900">
          Offer Inbox Guard
        </h1>
        <p className="mt-2 text-sm text-slate-700">
          No fake offer gets in, no real one gets missed. Start a fixture or live run once Slice
          1–3 nodes are wired.
        </p>
      </section>
      <TracePanel events={[]} />
    </main>
  );
}
