<template>
  <div>
    <h1 class="text-2xl font-semibold text-slate-900">Compare</h1>
    <p class="text-sm text-slate-500">Add ?ids=1&ids=2&ids=3 to the URL or use checkboxes on the list page.</p>
    <p
      v-if="err"
      class="mt-2 text-sm text-red-600"
      >{{ err }}</p
    >
    <div
      v-if="rows.length"
      class="mt-6 overflow-x-auto"
    >
      <table class="w-full min-w-[640px] border-collapse text-left text-sm">
        <thead>
          <tr class="border-b border-slate-200 text-slate-500">
            <th class="py-2 pr-2">Name</th>
            <th class="py-2 pr-2">Job fit</th>
            <th class="py-2 pr-2">Salary (MYR)</th>
            <th class="py-2 pr-2">Stability</th>
            <th class="py-2 pr-2">Credit</th>
            <th class="py-2 pr-2">Jobs / tenure / gaps</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="r in rows"
            :key="r.candidate_id"
            class="border-b border-slate-100"
          >
            <td class="py-2 pr-2 font-medium text-slate-800">{{ r.full_name }}</td>
            <td class="pr-2">
              <template v-if="r.analysis">
                {{ r.analysis.job_fit_percentage != null ? r.analysis.job_fit_percentage + "%" : "—" }}
              </template>
              <span
                v-else
                class="text-amber-600"
                >No analysis</span
              >
            </td>
            <td class="pr-2 text-slate-600">
              <span v-if="r.analysis && r.analysis.salary_estimated_min != null">
                {{ r.analysis.salary_estimated_min?.toFixed(0) }} – {{ r.analysis.salary_estimated_max?.toFixed(0) }}
              </span>
              <span v-else>—</span>
            </td>
            <td class="pr-2">{{ r.analysis?.stability_score ?? "—" }}</td>
            <td class="pr-2">{{ r.analysis?.candidate_credit_score ?? "—" }}</td>
            <td class="pr-2 text-slate-600 text-xs">
              <span v-if="r.analysis">
                {{ r.analysis.job_count }} / {{ r.analysis.avg_tenure_months }}m / {{ r.analysis.gap_months }}m
              </span>
              <span v-else>—</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
type An = {
  job_fit_percentage: number | null;
  salary_estimated_min: number | null;
  salary_estimated_max: number | null;
  job_count: number | null;
  avg_tenure_months: number | null;
  gap_months: number | null;
  stability_score: number | null;
  candidate_credit_score: number | null;
};

type Row = { candidate_id: number; full_name: string; analysis: An | null | undefined };

const route = useRoute();
const { get } = useApi();
const rows = ref<Row[]>([]);
const err = ref("");

onMounted(async () => {
  const idParam = route.query.ids;
  const list = Array.isArray(idParam) ? idParam : idParam != null ? [idParam] : [];
  const ids = list
    .map((x) => {
      if (x == null) {
        return NaN;
      }
      if (Array.isArray(x)) {
        return Number(x[0]);
      }
      return Number(x);
    })
    .filter((n) => !Number.isNaN(n));
  if (ids.length < 2) {
    err.value = "Need at least two ?ids= in the URL (e.g. from candidate list 'Compare').";
    return;
  }
  const qs = new URLSearchParams();
  for (const n of ids) {
    qs.append("ids", String(n));
  }
  try {
    rows.value = await get<Row[]>(`/api/analysis/compare?${qs.toString()}`);
  } catch (e: unknown) {
    err.value = String(e);
  }
});
</script>
