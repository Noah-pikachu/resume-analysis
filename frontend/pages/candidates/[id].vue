<template>
  <div v-if="c">
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 class="text-2xl font-semibold text-slate-900">
          {{ c.full_name || "Candidate" }}
        </h1>
        <p class="text-sm text-slate-500">{{ c.email || "—" }} · {{ c.phone || "—" }}</p>
        <p class="text-xs text-slate-400">Status: {{ c.status }}</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <button
          v-if="c.status === 'parsed' || c.status === 'analyzed'"
          type="button"
          class="rounded-md bg-indigo-600 px-3 py-1.5 text-sm text-white"
          :disabled="busy"
          @click="runAnalysis"
        >
          {{ busy ? "…" : "Run full analysis" }}
        </button>
      </div>
    </div>
    <div
      v-if="jobs.length"
      class="mt-3 flex flex-wrap gap-2"
    >
      <span class="text-sm text-slate-600">Match to job:</span>
      <button
        v-for="j in jobs"
        :key="'m-' + j.id"
        type="button"
        class="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
        :disabled="busy"
        @click="match(j.id)"
      >
        {{ j.title }}
      </button>
    </div>
    <p
      v-if="err"
      class="mt-2 text-sm text-red-600"
      >{{ err }}</p
    >

    <!-- Resume structured display -->
    <h2 class="mt-6 text-sm font-medium uppercase text-slate-500">Resume</h2>

    <div v-if="workHistory.length" class="mt-4">
      <h3 class="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Work History</h3>
      <div class="space-y-3">
        <div
          v-for="(job, i) in workHistory"
          :key="'w-' + i"
          class="rounded-lg border border-slate-200 bg-white p-4"
        >
          <div class="flex flex-wrap items-baseline justify-between gap-1">
            <span class="font-semibold text-slate-900">{{ job.title }}</span>
            <span class="text-xs text-slate-400">{{ job.start }} – {{ job.end }}</span>
          </div>
          <div class="mt-0.5 text-sm font-medium text-indigo-600">{{ job.company }}</div>
          <p
            v-if="job.responsibilities"
            class="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-600"
          >{{ job.responsibilities }}</p>
        </div>
      </div>
    </div>

    <div v-if="education.length" class="mt-4">
      <h3 class="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Education</h3>
      <div class="space-y-2">
        <div
          v-for="(edu, i) in education"
          :key="'e-' + i"
          class="rounded-lg border border-slate-200 bg-white p-3"
        >
          <div class="font-semibold text-slate-900">{{ edu.institution }}</div>
          <div class="text-sm text-slate-600">
            {{ edu.degree }}<span v-if="edu.year"> · {{ edu.year }}</span>
          </div>
        </div>
      </div>
    </div>

    <div v-if="skills.length" class="mt-4">
      <h3 class="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Skills</h3>
      <div class="flex flex-wrap gap-2">
        <span
          v-for="(skill, i) in skills"
          :key="'s-' + i"
          class="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-700"
        >{{ skill }}</span>
      </div>
    </div>

    <div
      v-if="!workHistory.length && !education.length && !skills.length"
      class="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm text-slate-400"
    >
      No structured resume data available.
    </div>

    <!-- Analysis scores -->
    <h2
      v-if="a"
      class="mt-8 text-sm font-medium uppercase text-slate-500"
    >
      Analysis
    </h2>
    <div
      v-if="a"
      class="mt-3 grid gap-4 sm:grid-cols-2"
    >
      <div class="rounded-lg border border-slate-200 bg-white p-3">
        <div class="text-2xl font-bold text-slate-900">
          {{ a.candidate_credit_score != null ? a.candidate_credit_score : "—" }}
        </div>
        <div class="text-xs text-slate-500">Credit score</div>
      </div>
      <div class="rounded-lg border border-slate-200 bg-white p-3">
        <div class="text-2xl font-bold text-slate-900">
          {{ a.job_fit_percentage != null ? a.job_fit_percentage + "%" : "—" }}
        </div>
        <div class="text-xs text-slate-500">Job fit</div>
      </div>
      <div class="rounded-lg border border-slate-200 bg-white p-3">
        <div class="text-2xl font-bold text-slate-900">
          {{ fmtMoney(a.salary_estimated_min) }} – {{ fmtMoney(a.salary_estimated_max) }} MYR
        </div>
        <div class="text-xs text-slate-500">Salary (est.) · {{ a.salary_risk || "—" }}</div>
      </div>
      <div class="rounded-lg border border-slate-200 bg-white p-3">
        <div class="text-2xl font-bold text-slate-900">
          {{ a.stability_score != null ? a.stability_score : "—" }}
        </div>
        <div class="text-xs text-slate-500">Stability</div>
      </div>
    </div>
    <div
      v-if="a"
      class="mt-4 space-y-2 text-sm"
    >
      <p>
        <span class="text-slate-500">Jobs:</span> {{ a.job_count }} ·
        <span class="text-slate-500">Min / max tenure (mo):</span> {{ a.min_tenure_months }} / {{ a.max_tenure_months }} ·
        <span class="text-slate-500">Avg (mo):</span> {{ a.avg_tenure_months }} ·
        <span
          v-if="tenureMetrics?.median_tenure_months != null"
        ><span class="text-slate-500">Median (mo):</span> {{ tenureMetrics.median_tenure_months }} ·
        </span>
        <span class="text-slate-500">Gaps (mo):</span> {{ a.gap_months }}
      </p>
      <p v-if="tenureMetrics && (a.job_count ?? 0) > 0" class="text-slate-700">
        <span class="text-slate-500">Job-hopping signal:</span>
        {{ tenureMetrics.roles_under_12_months }} role(s) &lt; {{ tenureMetrics.short_role_threshold_months ?? 12 }} mo
        <span
          v-if="tenureMetrics.career_span_months != null"
        > · <span class="text-slate-500">Career span (first→last, mo):</span> {{ tenureMetrics.career_span_months }}</span>
        <span
          v-if="tenureMetrics.total_employed_months != null"
        > · <span class="text-slate-500">Total time in listed roles (mo):</span> {{ tenureMetrics.total_employed_months }}</span>
      </p>
    </div>

    <!-- Job hopping & working periods -->
    <div
      v-if="a && (tenureRows.length || jobHopping?.outlook || jobHopping?.per_role_working_periods)"
      class="mt-6 rounded-lg border border-slate-200 bg-white p-4"
    >
      <h3 class="text-sm font-semibold text-slate-700">Job hopping &amp; working periods</h3>
      <p
        v-if="jobHopping?.outlook"
        class="mt-2 text-sm leading-relaxed text-slate-600"
      >{{ jobHopping.outlook }}</p>
      <p
        v-if="jobHopping?.per_role_working_periods"
        class="mt-2 text-sm leading-relaxed text-slate-600"
      >{{ jobHopping.per_role_working_periods }}</p>
      <div
        v-if="tenureRows.length"
        class="mt-3 overflow-x-auto"
      >
        <table class="w-full min-w-[24rem] border-collapse text-left text-sm">
          <thead>
            <tr class="border-b border-slate-200 text-xs uppercase text-slate-500">
              <th class="py-2 pr-2 font-medium">Role</th>
              <th class="py-2 pr-2 font-medium">Company</th>
              <th class="py-2 font-medium">Tenure (mo)</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(row, i) in tenureRows"
              :key="'t-' + i"
              class="border-b border-slate-100 text-slate-700"
            >
              <td class="max-w-xs py-1.5 pr-2 align-top">{{ row.title }}</td>
              <td class="max-w-xs py-1.5 pr-2 align-top text-slate-600">{{ row.company }}</td>
              <td class="whitespace-nowrap py-1.5 align-top">{{ row.tenure_months }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Job Fit Detail -->
    <div v-if="a && jobFit" class="mt-6 rounded-lg border border-slate-200 bg-white p-4">
      <h3 class="text-sm font-semibold text-slate-700">Job Fit Detail</h3>
      <p v-if="jobFit.summary" class="mt-2 text-sm leading-relaxed text-slate-600">{{ jobFit.summary }}</p>
      <div v-if="jobFit.strengths?.length" class="mt-3">
        <p class="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">Strengths</p>
        <ul class="space-y-1">
          <li
            v-for="(s, i) in jobFit.strengths"
            :key="'str-' + i"
            class="flex gap-2 text-sm text-slate-700"
          >
            <span class="mt-0.5 shrink-0 text-green-500">✓</span>
            <span>{{ s }}</span>
          </li>
        </ul>
      </div>
      <div v-if="jobFit.gaps?.length" class="mt-3">
        <p class="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">Gaps</p>
        <ul class="space-y-1">
          <li
            v-for="(g, i) in jobFit.gaps"
            :key="'gap-' + i"
            class="flex gap-2 text-sm text-slate-700"
          >
            <span class="mt-0.5 shrink-0 text-amber-500">!</span>
            <span>{{ g }}</span>
          </li>
        </ul>
      </div>
    </div>

    <!-- Stability Detail -->
    <div v-if="a && stabilityDetail" class="mt-4 rounded-lg border border-slate-200 bg-white p-4">
      <h3 class="text-sm font-semibold text-slate-700">Stability Detail</h3>
      <p v-if="stabilityDetail.summary" class="mt-2 text-sm leading-relaxed text-slate-600">{{ stabilityDetail.summary }}</p>
      <ul v-if="stabilityDetail.factors?.length" class="mt-3 space-y-1">
        <li
          v-for="(f, i) in stabilityDetail.factors"
          :key="'fac-' + i"
          class="flex gap-2 text-sm text-slate-700"
        >
          <span class="mt-0.5 shrink-0 text-slate-400">·</span>
          <span>{{ f }}</span>
        </li>
      </ul>
    </div>

    <!-- Salary Detail -->
    <div v-if="a && salaryDetail?.reasoning" class="mt-4 rounded-lg border border-slate-200 bg-white p-4">
      <h3 class="text-sm font-semibold text-slate-700">Salary Detail</h3>
      <p class="mt-2 text-sm leading-relaxed text-slate-600">{{ salaryDetail.reasoning }}</p>
    </div>

    <!-- Credit Score Breakdown -->
    <div v-if="a && creditDetail" class="mt-4 rounded-lg border border-slate-200 bg-white p-4">
      <h3 class="text-sm font-semibold text-slate-700">Credit Score Breakdown</h3>
      <div class="mt-3 space-y-3">
        <div
          v-for="row in creditRows"
          :key="row.label"
        >
          <div class="mb-1 flex items-center justify-between">
            <span class="text-xs text-slate-600">
              {{ row.label }}
              <span class="text-slate-400">(×{{ row.weight }})</span>
            </span>
            <span class="text-xs font-semibold text-slate-800">
              {{ row.score.toFixed(1) }}
              <span class="font-normal text-slate-400">→ +{{ row.contribution.toFixed(1) }}</span>
            </span>
          </div>
          <div class="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              class="h-full rounded-full bg-indigo-500 transition-all"
              :style="{ width: Math.min(100, row.score) + '%' }"
            />
          </div>
        </div>
      </div>
      <div class="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
        <span class="text-sm font-medium text-slate-700">Total</span>
        <span class="text-lg font-bold text-slate-900">{{ a.candidate_credit_score ?? "—" }}</span>
      </div>
    </div>

    <div
      v-else-if="c && (c.status === 'parsed' || c.status === 'analyzed')"
      class="mt-6 rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900"
    >
      <p class="font-medium">No analysis report yet</p>
      <p class="mt-1 text-amber-800/90">
        Parsing only extracts the resume. Click <strong>Run full analysis</strong> (or a job under "Match to job") to generate scores and salary estimates.
      </p>
    </div>
    <div
      v-else-if="c && c.status === 'failed'"
      class="mt-6 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-900"
    >
      Resume parsing failed (e.g. file could not be read, or Gemini API error). Re-upload or check your API key.
    </div>
  </div>
  <p
    v-else
    class="text-slate-500"
    >Loading…</p
  >
</template>

<script setup lang="ts">
type WorkEntry = { company: string; title: string; start: string; end: string; responsibilities: string };
type EduEntry = { institution: string; degree: string; year?: string };

type C = {
  id: number;
  full_name: string;
  email: string | null;
  phone: string | null;
  structured_data: {
    work_history?: WorkEntry[];
    education?: EduEntry[];
    skills?: string[];
  };
  status: string;
};
type JobFitDetail = { summary?: string; strengths?: string[]; gaps?: string[] };
type PerRoleTenure = { company: string; title: string; tenure_months: number };
type CareerTenureMetrics = {
  short_role_threshold_months?: number;
  roles_under_12_months?: number;
  total_employed_months?: number;
  median_tenure_months?: number;
  career_span_months?: number;
  per_role_tenures?: PerRoleTenure[];
};
type JobHoppingDetail = { outlook?: string; per_role_working_periods?: string };
type StabilityDetail = {
  summary?: string;
  factors?: string[];
  job_hopping?: JobHoppingDetail;
  career_tenure_metrics?: CareerTenureMetrics;
};
type SalaryDetail = { reasoning?: string };
type CreditDetail = { stability: number; job_fit: number; salary_match_score: number; career_progression: number };

type A = {
  candidate_id: number;
  job_fit_percentage: number | null;
  salary_estimated_min: number | null;
  salary_estimated_max: number | null;
  salary_risk: string | null;
  job_count: number | null;
  min_tenure_months: number | null;
  max_tenure_months: number | null;
  avg_tenure_months: number | null;
  gap_months: number | null;
  stability_score: number | null;
  candidate_credit_score: number | null;
  job_fit_detail: JobFitDetail;
  stability_detail: StabilityDetail;
  salary_detail: SalaryDetail;
  credit_score_detail: CreditDetail;
};
type J = { id: number; title: string };

const route = useRoute();
const { get, post } = useApi();
const c = ref<C | null>(null);
const a = ref<A | null>(null);
const jobs = ref<J[]>([]);
const err = ref("");
const busy = ref(false);
const id = computed(() => Number(route.params.id));

const workHistory = computed<WorkEntry[]>(() => c.value?.structured_data?.work_history ?? []);
const education = computed<EduEntry[]>(() => c.value?.structured_data?.education ?? []);
const skills = computed<string[]>(() => c.value?.structured_data?.skills ?? []);

const jobFit = computed<JobFitDetail | null>(() => a.value?.job_fit_detail ?? null);
const stabilityDetail = computed<StabilityDetail | null>(() => a.value?.stability_detail ?? null);
const jobHopping = computed<JobHoppingDetail | null>(
  () => stabilityDetail.value?.job_hopping ?? null,
);
const tenureMetrics = computed<CareerTenureMetrics | null>(
  () => stabilityDetail.value?.career_tenure_metrics ?? null,
);
const tenureRows = computed<PerRoleTenure[]>(() => tenureMetrics.value?.per_role_tenures ?? []);
const salaryDetail = computed<SalaryDetail | null>(() => a.value?.salary_detail ?? null);
const creditDetail = computed<CreditDetail | null>(() => a.value?.credit_score_detail ?? null);

const creditRows = computed(() => {
  const d = creditDetail.value;
  if (!d) return [];
  return [
    { label: "Stability", weight: "0.40", score: d.stability ?? 0, contribution: (d.stability ?? 0) * 0.40 },
    { label: "Job Fit", weight: "0.30", score: d.job_fit ?? 0, contribution: (d.job_fit ?? 0) * 0.30 },
    { label: "Salary Match", weight: "0.15", score: d.salary_match_score ?? 0, contribution: (d.salary_match_score ?? 0) * 0.15 },
    { label: "Career Progression", weight: "0.15", score: d.career_progression ?? 0, contribution: (d.career_progression ?? 0) * 0.15 },
  ];
});

function fmtMoney(n: number | null) {
  if (n == null) {
    return "—";
  }
  return n.toLocaleString("en-MY", { maximumFractionDigits: 0 });
}

async function load() {
  c.value = await get<C>(`/api/resumes/${id.value}`);
  const report = await get<A | null>(`/api/analysis/${id.value}`);
  a.value = report;
  jobs.value = await get<J[]>(`/api/jobs`);
}

onMounted(load);

async function runAnalysis() {
  err.value = "";
  busy.value = true;
  try {
    await post<A>(`/api/analysis/run/${id.value}`);
    await load();
  } catch (e: unknown) {
    err.value = String((e as Error)?.data || (e as Error)?.message || e);
  } finally {
    busy.value = false;
  }
}

async function match(jobId: number) {
  err.value = "";
  busy.value = true;
  try {
    await post<A>(`/api/analysis/match/${id.value}/${jobId}`);
    await load();
  } catch (e: unknown) {
    err.value = String((e as Error)?.data || (e as Error)?.message || e);
  } finally {
    busy.value = false;
  }
}
</script>
