<template>
  <div v-if="c">
    <!-- Header — always visible -->
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 class="flex items-center gap-2 text-2xl font-semibold text-slate-900">
          {{ c.full_name || "Candidate" }}
          <span
            class="rounded border px-2 py-0.5 text-sm font-medium capitalize"
            :class="{
              'border-green-500 text-green-600': c.status === 'analyzed',
              'border-amber-400 text-amber-500': c.status === 'parsed',
              'border-slate-300 text-slate-400': c.status !== 'analyzed' && c.status !== 'parsed',
            }"
          >{{ c.status }}</span>
        </h1>
        <p class="text-sm text-slate-500">{{ c.email || "—" }} · {{ c.phone || "—" }}</p>
        <p
          v-if="c.position"
          class="mt-0.5 text-sm text-slate-600"
        >
          <span class="text-slate-500">Applying for:</span> {{ c.position }}
        </p>
      </div>
      <div class="flex flex-wrap gap-2">
        <button
          v-if="(c.status === 'parsed' || c.status === 'analyzed') && !isBackgroundAnalysisRunning"
          type="button"
          class="inline-flex min-w-[11.5rem] items-center justify-center gap-2 rounded-md bg-indigo-600 px-3 py-1.5 text-sm text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-70"
          :disabled="busy"
          :aria-busy="busy"
          aria-label="Run full analysis"
          @click="runAnalysis"
        >
          <span
            v-if="busy"
            class="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-white/30 border-t-white"
            aria-hidden="true"
          />
          <span>{{
            busy
              ? busyMode === "match"
                ? "Matching…"
                : "Running…"
              : "Run full analysis"
          }}</span>
        </button>
        <span
          v-else-if="isBackgroundAnalysisRunning"
          class="inline-flex min-w-[11.5rem] items-center justify-center rounded-md border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm text-slate-500"
        >
          Background analysis running…
        </span>
      </div>
    </div>
    <p
      v-if="busy"
      class="mt-1.5 text-sm text-slate-500"
      role="status"
      aria-live="polite"
    >{{
      busyMode === "match"
        ? "Matching candidate to job…"
        : "Running full analysis…"
    }}</p>
    <div v-if="skills.length" class="mt-3 flex flex-wrap gap-1.5">
      <span
        v-for="(skill, i) in skills"
        :key="'hs-' + i"
        class="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-700"
      >{{ skill }}</span>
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
        class="rounded border border-slate-300 bg-white px-2 py-1 text-xs disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="busy"
        @click="match(j.id)"
      >
        {{ j.title }}
      </button>
    </div>
    <p
      v-if="err"
      class="mt-2 text-sm text-red-600"
    >{{ err }}</p>

    <!-- Tab bar -->
    <div class="mt-6 flex border-b border-slate-200">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        type="button"
        class="-mb-px px-4 py-2 text-sm font-medium transition"
        :class="activeTab === tab.key
          ? 'border-b-2 border-indigo-600 text-indigo-600'
          : 'text-slate-500 hover:text-slate-700'"
        @click="activeTab = tab.key"
      >
        {{ tab.label }}
      </button>
    </div>

    <!-- Tab: Profile -->
    <div v-show="activeTab === 'profile'" class="mt-6">
      <div v-if="workHistory.length">
        <h3 class="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Work History</h3>
        <div class="grid gap-3 sm:grid-cols-2">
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

      <div v-if="education.length" class="mt-6">
        <h3 class="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Education</h3>
        <div class="flex flex-wrap gap-2">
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

      <div
        v-if="!workHistory.length && !education.length"
        class="rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm text-slate-400"
      >
        No structured resume data available.
      </div>
    </div>

    <!-- Tab: AI Analysis -->
    <div v-show="activeTab === 'analysis'" class="mt-6">
      <template v-if="a">
        <!-- Primary Insights -->
        <div class="grid grid-cols-4 gap-5">
          <!-- Job Fit — circular ring -->
          <div class="flex flex-col items-center rounded-xl border border-slate-200 bg-white px-4 py-6">
            <p class="text-sm font-semibold text-slate-700">Job Fit</p>
            <div class="relative mt-4 shrink-0">
              <svg viewBox="0 0 100 100" class="h-28 w-28 -rotate-90">
                <circle cx="50" cy="50" r="36" fill="none" stroke="#f1f5f9" stroke-width="9" />
                <circle
                  cx="50" cy="50" r="36"
                  fill="none"
                  stroke-linecap="round"
                  stroke-width="9"
                  :stroke="(a.job_fit_percentage ?? 0) >= 75 ? '#16a34a' : (a.job_fit_percentage ?? 0) >= 50 ? '#f59e0b' : '#dc2626'"
                  :stroke-dasharray="`${((a.job_fit_percentage ?? 0) / 100) * CIRC_JF} ${CIRC_JF}`"
                />
              </svg>
              <div class="absolute inset-0 flex flex-col items-center justify-center">
                <span class="text-2xl font-bold leading-none" :class="scoreColor(a.job_fit_percentage)">
                  {{ a.job_fit_percentage != null ? a.job_fit_percentage : "—" }}
                </span>
                <span v-if="a.job_fit_percentage != null" class="mt-0.5 text-xs text-slate-400">%</span>
              </div>
            </div>
          </div>

          <!-- Credit Score -->
          <div class="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-white px-4 py-6">
            <p class="text-sm font-semibold text-slate-700">Credit Score</p>
            <p
              class="mt-3 min-h-[3.5rem] max-w-[20rem] text-center text-3xl font-bold leading-none"
              :class="dseaDisplayClass"
            >{{ dseaDisplay }}</p>
          </div>

          <!-- Stability -->
          <div class="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-white px-4 py-6">
            <p class="text-sm font-semibold text-slate-700">Stability</p>
            <div class="mt-4 text-5xl font-bold leading-none text-slate-900">
              {{ a.stability_score != null ? a.stability_score : "—" }}
            </div>
            <p class="mt-2 text-xs text-slate-400">/ 100</p>
          </div>

          <!-- Salary Est. -->
          <div class="flex flex-col rounded-xl border border-slate-200 bg-white px-4 py-6">
            <div class="flex items-center justify-between gap-2">
              <p class="text-sm font-semibold text-slate-700">Salary Est.</p>
              <template v-if="a.salary_risk === 'overpaid'">
                <span class="text-xs font-semibold text-red-600">Overpaid</span>
              </template>
              <template v-else-if="a.salary_risk === 'fair'">
                <span class="text-xs font-semibold text-green-600">Fair</span>
              </template>
              <template v-else-if="a.salary_risk === 'underpaid'">
                <span class="text-xs font-semibold text-amber-600">Underpaid</span>
              </template>
            </div>
            <div
              class="mt-auto text-xl font-bold leading-tight"
              :class="{
                'text-red-600':   a.salary_risk === 'overpaid',
                'text-green-600': a.salary_risk === 'fair',
                'text-amber-600': a.salary_risk === 'underpaid',
                'text-slate-900': !a.salary_risk,
              }"
            >
              {{ fmtMoney(a.salary_estimated_min) }} – {{ fmtMoney(a.salary_estimated_max) }}
            </div>
            <p class="mt-1 text-xs text-slate-400">MYR / year</p>
          </div>
        </div>

        <!-- Career History -->
        <div class="mt-6">
          <h3 class="text-xs font-semibold uppercase tracking-wide text-slate-400">Career History</h3>

          <!-- Quick stats -->
          <div class="mt-3 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div class="rounded-xl border border-slate-200 bg-white px-4 py-4">
              <p class="text-sm font-semibold text-slate-700">Job Count</p>
              <p class="mt-1 text-3xl font-bold text-slate-900">{{ a.job_count ?? "—" }}</p>
              <p class="mt-0.5 text-xs text-slate-400">total positions</p>
            </div>
            <div class="rounded-xl border border-slate-200 bg-white px-4 py-4">
              <p class="text-sm font-semibold text-slate-700">Employment Gap</p>
              <p class="mt-1 text-3xl font-bold text-slate-900">
                {{ a.gap_months ?? "—" }}<span v-if="a.gap_months != null" class="ml-1 text-base font-medium text-slate-400">mo</span>
              </p>
              <p class="mt-0.5 text-xs text-slate-400">total gap between roles</p>
            </div>
            <div class="rounded-xl border border-slate-200 bg-white px-4 py-4">
              <p class="text-sm font-semibold text-slate-700">Job-hopping Signal</p>
              <p class="mt-1 text-3xl font-bold text-slate-900">{{ tenureMetrics?.roles_under_12_months ?? "—" }}</p>
              <p v-if="tenureMetrics" class="mt-0.5 text-xs text-slate-400">
                role(s) shorter than {{ tenureMetrics.short_role_threshold_months ?? 12 }} mo
              </p>
            </div>
          </div>

          <!-- Visualizations -->
          <div class="mt-4 grid grid-cols-2 gap-4">
            <!-- Tenure Analysis -->
            <div class="rounded-xl border border-slate-200 bg-white p-5">
              <p class="text-sm font-semibold text-slate-700">Tenure Analysis</p>
              <p class="mt-0.5 text-xs text-slate-400">Duration per role, in months</p>
              <!-- Range bar: track = 0 → max, fill = min → max -->
              <div class="relative mt-5 h-2.5 w-full rounded-full bg-slate-100">
                <div
                  v-if="a.max_tenure_months"
                  class="absolute top-0 h-2.5 rounded-full bg-indigo-200"
                  :style="{
                    left: ((a.min_tenure_months ?? 0) / a.max_tenure_months) * 100 + '%',
                    width: ((a.max_tenure_months - (a.min_tenure_months ?? 0)) / a.max_tenure_months) * 100 + '%',
                  }"
                />
                <div
                  v-if="a.max_tenure_months && a.avg_tenure_months != null"
                  class="absolute top-1/2 h-4 w-1 -translate-y-1/2 rounded-sm bg-indigo-600"
                  :style="{ left: (a.avg_tenure_months / a.max_tenure_months) * 100 + '%' }"
                />
                <div
                  v-if="a.max_tenure_months && tenureMetrics?.median_tenure_months != null"
                  class="absolute top-1/2 h-4 w-1 -translate-y-1/2 rounded-sm bg-violet-500"
                  :style="{ left: (tenureMetrics.median_tenure_months / a.max_tenure_months) * 100 + '%' }"
                />
              </div>
              <!-- Stats row -->
              <div class="mt-4 grid grid-cols-4 gap-3">
                <div>
                  <p class="text-[11px] text-slate-400">Min</p>
                  <p class="mt-0.5 text-lg font-bold leading-none text-slate-900">{{ a.min_tenure_months ?? "—" }}</p>
                  <p class="text-[10px] text-slate-400">mo</p>
                </div>
                <div>
                  <p class="text-[11px] text-slate-400">Max</p>
                  <p class="mt-0.5 text-lg font-bold leading-none text-slate-900">{{ a.max_tenure_months ?? "—" }}</p>
                  <p class="text-[10px] text-slate-400">mo</p>
                </div>
                <div>
                  <p class="flex items-center gap-1 text-[11px] text-slate-400">
                    <span class="inline-block h-2 w-2 shrink-0 rounded-sm bg-indigo-600" />Avg
                  </p>
                  <p class="mt-0.5 text-lg font-bold leading-none text-slate-900">{{ a.avg_tenure_months ?? "—" }}</p>
                  <p class="text-[10px] text-slate-400">mo</p>
                </div>
                <div>
                  <p class="flex items-center gap-1 text-[11px] text-slate-400">
                    <span class="inline-block h-2 w-2 shrink-0 rounded-sm bg-violet-500" />Median
                  </p>
                  <p class="mt-0.5 text-lg font-bold leading-none text-slate-900">{{ tenureMetrics?.median_tenure_months ?? "—" }}</p>
                  <p class="text-[10px] text-slate-400">mo</p>
                </div>
              </div>
            </div>

            <!-- Career Span vs Active Work -->
            <div class="rounded-xl border border-slate-200 bg-white p-5">
              <p class="text-sm font-semibold text-slate-700">Career Span vs Active Work</p>
              <p class="mt-0.5 text-xs text-slate-400">Total career timeline vs time in listed roles</p>
              <!-- Stacked bar -->
              <div class="mt-5 h-6 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  class="h-full rounded-l-full bg-indigo-500 transition-all duration-500"
                  :style="{ width: careerActiveRatio + '%' }"
                />
              </div>
              <!-- Legend -->
              <div class="mt-4 flex items-start gap-6">
                <div>
                  <div class="flex items-center gap-1.5">
                    <span class="h-2.5 w-2.5 shrink-0 rounded-full bg-indigo-500" />
                    <span class="text-xs text-slate-400">Active (in roles)</span>
                  </div>
                  <p class="mt-1 text-2xl font-bold leading-none text-slate-900">
                    {{ tenureMetrics?.total_employed_months ?? "—" }}<span class="ml-1 text-sm font-medium text-slate-400">mo</span>
                  </p>
                </div>
                <div>
                  <div class="flex items-center gap-1.5">
                    <span class="h-2.5 w-2.5 shrink-0 rounded-full bg-slate-200" />
                    <span class="text-xs text-slate-400">Gap</span>
                  </div>
                  <p class="mt-1 text-2xl font-bold leading-none text-slate-900">
                    {{ careerGapMonths }}<span class="ml-1 text-sm font-medium text-slate-400">mo</span>
                  </p>
                </div>
                <div class="ml-auto text-right">
                  <p class="text-xs text-slate-400">Total span</p>
                  <p class="text-lg font-bold text-slate-900">{{ tenureMetrics?.career_span_months ?? "—" }} mo</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Job hopping & working periods + Work experience credibility -->
        <div class="mt-6 grid grid-cols-2 gap-4">
        <!-- Job hopping & working periods -->
        <div
          v-if="tenureRows.length || jobHopping?.outlook || jobHopping?.per_role_working_periods || tenureMetrics?.company_exists !== undefined"
          class="rounded-lg border border-slate-200 bg-white p-4"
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
          <div v-if="tenureRows.length" class="mt-3 overflow-x-auto">
            <table class="w-full min-w-[24rem] border-collapse text-left text-sm">
              <thead>
                <tr class="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <th class="py-2 pr-2 font-medium">Role</th>
                  <th class="py-2 pr-2 font-medium">Company</th>
                  <th class="py-2 pr-2 font-medium">Tenure (mo)</th>
                  <th class="py-2 font-medium">Company Exists Check</th>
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
                  <td class="whitespace-nowrap py-1.5 pr-2 align-top">{{ row.tenure_months }}</td>
                  <td class="whitespace-nowrap py-1.5 align-top">
                    <span
                      v-if="tenureMetrics?.company_exists !== undefined"
                      class="inline-flex rounded px-1.5 py-0.5 text-xs font-medium"
                      :class="tenureMetrics.company_exists ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700'"
                    >
                      {{ tenureMetrics.company_exists ? "Yes" : "No" }}
                    </span>
                    <span v-else class="text-slate-400">—</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Work experience credibility -->
        <div
          v-if="experienceCred"
          class="rounded-lg border border-slate-200 bg-white p-4"
        >
          <h3 class="text-sm font-semibold text-slate-700">Work experience — authenticity &amp; company names</h3>
          <p class="mt-0.5 text-xs text-slate-500">Resume text only. Does not look up companies or call employers.</p>
          <div
            v-if="experienceCred.real_vs_fake || experienceCred.company_exists"
            class="mt-3 flex flex-wrap gap-2"
          >
            <span
              v-if="experienceCred.real_vs_fake"
              class="inline-flex rounded-md bg-slate-100 px-2 py-1 text-xs text-slate-800"
            >
              <span class="text-slate-500">True / fake (signal):&nbsp;</span>
              <span class="font-medium">{{ labelAuthenticity(experienceCred.real_vs_fake) }}</span>
            </span>
            <span
              v-if="experienceCred.company_exists"
              class="inline-flex rounded-md bg-slate-100 px-2 py-1 text-xs text-slate-800"
            >
              <span class="text-slate-500">Company exists (check):&nbsp;</span>
              <span class="font-medium">{{ labelCompanyExists(experienceCred.company_exists) }}</span>
            </span>
          </div>
          <p
            v-if="experienceCred.summary"
            class="mt-2 text-sm leading-relaxed text-slate-600"
          >{{ experienceCred.summary }}</p>
          <div v-if="experienceCred.inconsistencies?.length" class="mt-3">
            <p class="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">Inconsistencies or concerns</p>
            <ul class="space-y-1">
              <li
                v-for="(it, i) in experienceCred.inconsistencies"
                :key="'ic-' + i"
                class="flex gap-2 text-sm text-slate-700"
              >
                <span class="mt-0.5 shrink-0 text-amber-500">•</span>
                <span>{{ it }}</span>
              </li>
            </ul>
          </div>
          <p
            v-if="experienceCred.limitations"
            class="mt-3 border-t border-slate-100 pt-2 text-xs leading-relaxed text-slate-500"
          >{{ experienceCred.limitations }}</p>
        </div>
        </div><!-- end grid -->

        <!-- Job Fit Detail -->
        <div v-if="jobFit" class="mt-6 rounded-lg border border-slate-200 bg-white p-4">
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
        <div v-if="stabilityDetail" class="mt-4 rounded-lg border border-slate-200 bg-white p-4">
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
        <!-- <div v-if="salaryDetail?.reasoning" class="mt-4 rounded-lg border border-slate-200 bg-white p-4">
          <h3 class="text-sm font-semibold text-slate-700">Salary Detail</h3>
          <p class="mt-2 text-sm leading-relaxed text-slate-600">{{ salaryDetail.reasoning }}</p>
        </div> -->

        <!-- Credit Score Breakdown -->
        <!-- <div v-if="creditDetail" class="mt-4 rounded-lg border border-slate-200 bg-white p-4">
          <h3 class="text-sm font-semibold text-slate-700">Credit Score Breakdown</h3>
          <div class="mt-4 flex flex-col items-center gap-6 sm:flex-row sm:items-start">
            <div class="relative shrink-0">
              <svg viewBox="0 0 100 100" class="h-40 w-40 -rotate-90">
                <circle cx="50" cy="50" r="35" fill="none" stroke="#f1f5f9" stroke-width="10" />
                <circle
                  v-for="seg in donutSegments"
                  :key="seg.label"
                  cx="50" cy="50" r="35"
                  fill="none"
                  :stroke="seg.color"
                  stroke-width="10"
                  stroke-linecap="butt"
                  :stroke-dasharray="`${seg.arc} ${CIRC}`"
                  stroke-dashoffset="0"
                  :transform="`rotate(${seg.startAngle} 50 50)`"
                />
              </svg>
              <div class="absolute inset-0 flex flex-col items-center justify-center">
                <span class="text-2xl font-bold text-slate-900 leading-none text-center text-sm px-2">{{ dseaDisplay }}</span>
              </div>
            </div>
            <div class="w-full space-y-2.5">
              <div
                v-for="seg in donutSegments"
                :key="'lg-' + seg.label"
                class="flex items-center justify-between gap-3"
              >
                <div class="flex items-center gap-2 min-w-0">
                  <span class="h-2.5 w-2.5 shrink-0 rounded-full" :style="{ background: seg.color }" />
                  <span class="truncate text-xs text-slate-600">{{ seg.label }}</span>
                  <span class="text-xs text-slate-400">(×{{ seg.weightLabel }})</span>
                </div>
                <div class="shrink-0 text-right">
                  <span class="text-xs font-semibold text-slate-800">{{ seg.score.toFixed(1) }}</span>
                  <span class="text-xs text-slate-400"> → +{{ seg.contribution.toFixed(1) }}</span>
                </div>
              </div>
            </div>
          </div>
        </div> -->
      </template>

      <!-- No analysis yet -->
      <div
        v-else-if="c.status === 'parsed' || c.status === 'analyzed'"
        class="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900"
      >
        <p class="font-medium">No analysis report yet</p>
        <p class="mt-1 text-amber-800/90">
          Parsing only extracts the resume. Click <strong>Run</strong> (or a job under "Match to job") to generate scores and salary estimates.
        </p>
      </div>
      <div
        v-else-if="c.status === 'failed'"
        class="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-900"
      >
        Resume parsing failed (e.g. file could not be read, or Gemini API error). Re-upload or check your API key.
      </div>
    </div>
  </div>
  <p
    v-else
    class="text-slate-500"
  >Loading…</p>
</template>

<script setup lang="ts">
type WorkEntry = { company: string; title: string; start: string; end: string; responsibilities: string };
type EduEntry = { institution: string; degree: string; year?: string };

type C = {
  id: number;
  full_name: string;
  position: string | null;
  ic: string | null;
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
  company_exists?: boolean;
};
type JobHoppingDetail = { outlook?: string; per_role_working_periods?: string };
type WorkExperienceCredibility = {
  real_vs_fake?: string;
  company_exists?: string;
  summary?: string;
  inconsistencies?: string[];
  limitations?: string;
};
type StabilityDetail = {
  summary?: string;
  factors?: string[];
  job_hopping?: JobHoppingDetail;
  career_tenure_metrics?: CareerTenureMetrics;
  work_experience_credibility?: WorkExperienceCredibility;
};
type SalaryDetail = { reasoning?: string };
type CreditDetail = {
  stability: number;
  job_fit: number;
  salary_match_score: number;
  career_progression: number;
  resume_composite?: number;
  dsea_tier?: string | null;
  dsea_score_adjustment?: number;
  dsea_fetched?: boolean;
};
type LoanHistoryDsea = {
  fetched?: boolean;
  skipped?: boolean;
  reason?: string;
  tier?: string;
  score_adjustment?: number;
  active_overdue_duration?: number;
  blacklisted_count?: number;
  error?: string;
  source?: string;
  api_msg?: string;
  api_code?: number;
};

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
  loan_history?: { dsea?: LoanHistoryDsea } & Record<string, unknown>;
};
type J = { id: number; title: string };

const route = useRoute();
const { get, post } = useApi();
const c = ref<C | null>(null);
const a = ref<A | null>(null);
const jobs = ref<J[]>([]);
const err = ref("");
const busy = ref(false);
const busyMode = ref<"full" | "match" | null>(null);
const id = computed(() => Number(route.params.id));

const tabs = [
  { key: "analysis", label: "AI Analysis" },
  { key: "profile", label: "Profile" },
] as const;
type TabKey = typeof tabs[number]["key"];
const activeTab = ref<TabKey>("analysis");

const workHistory = computed<WorkEntry[]>(() => c.value?.structured_data?.work_history ?? []);
const education = computed<EduEntry[]>(() => c.value?.structured_data?.education ?? []);
const skills = computed<string[]>(() => c.value?.structured_data?.skills ?? []);

const jobFit = computed<JobFitDetail | null>(() => a.value?.job_fit_detail ?? null);
const stabilityDetail = computed<StabilityDetail | null>(() => a.value?.stability_detail ?? null);
const jobHopping = computed<JobHoppingDetail | null>(() => stabilityDetail.value?.job_hopping ?? null);
const tenureMetrics = computed<CareerTenureMetrics | null>(() => stabilityDetail.value?.career_tenure_metrics ?? null);
const tenureRows = computed<PerRoleTenure[]>(() => tenureMetrics.value?.per_role_tenures ?? []);
const experienceCred = computed<WorkExperienceCredibility | null>(
  () => stabilityDetail.value?.work_experience_credibility ?? null,
);
const salaryDetail = computed<SalaryDetail | null>(() => a.value?.salary_detail ?? null);
const creditDetail = computed<CreditDetail | null>(() => a.value?.credit_score_detail ?? null);

const dseaDisplay = computed(() => {
  const d = a.value?.loan_history?.dsea;
  if (!d) return "—";
  // Legacy rows: backend used errors before defaulting to Low.
  if (d.error) return "Low";
  const raw = String(d.tier ?? "").trim();
  if (!raw) return "—";
  const normalized = raw.charAt(0).toUpperCase() + raw.slice(1).toLowerCase();
  return ["Low", "Medium", "High", "Critical"].includes(normalized) ? normalized : "—";
});

const dseaDisplayClass = computed(() => {
  if (dseaDisplay.value === "Low") return "text-green-600";
  if (dseaDisplay.value === "Medium") return "text-yellow-600";
  if (dseaDisplay.value === "High") return "text-orange-600";
  if (dseaDisplay.value === "Critical") return "text-red-600";
  return "text-slate-900";
});

const isBackgroundAnalysisRunning = computed(() => c.value?.status === "parsed" && !a.value);

const CIRC = 2 * Math.PI * 35;    // circumference for r=35 (credit score donut)
const CIRC_JF = 2 * Math.PI * 36; // circumference for r=36 (job fit ring)

const careerActiveRatio = computed(() => {
  const span = tenureMetrics.value?.career_span_months;
  const active = tenureMetrics.value?.total_employed_months;
  if (!span) return 0;
  return Math.min(100, Math.round(((active ?? 0) / span) * 100));
});

const careerGapMonths = computed(() => {
  const span = tenureMetrics.value?.career_span_months;
  const active = tenureMetrics.value?.total_employed_months;
  if (span == null) return "—";
  return span - (active ?? 0);
});

const donutSegments = computed(() => {
  const d = creditDetail.value;
  if (!d) return [];
  const defs = [
    { label: "Stability",          weightLabel: "0.40", weight: 0.40, score: d.stability ?? 0,          color: "#4f46e5" },
    { label: "Job Fit",            weightLabel: "0.30", weight: 0.30, score: d.job_fit ?? 0,            color: "#7c3aed" },
    { label: "Salary Match",       weightLabel: "0.15", weight: 0.15, score: d.salary_match_score ?? 0, color: "#0ea5e9" },
    { label: "Career Progression", weightLabel: "0.15", weight: 0.15, score: d.career_progression ?? 0, color: "#10b981" },
  ];
  let cumulative = 0;
  return defs.map(row => {
    const contribution = row.score * row.weight;
    const arc = (contribution / 100) * CIRC;
    const startAngle = (cumulative / 100) * 360;
    cumulative += contribution;
    return { ...row, contribution, arc, startAngle };
  });
});

function scoreColor(n: number | null) {
  if (n == null) return "text-slate-900";
  if (n >= 75) return "text-green-600";
  if (n >= 50) return "text-amber-500";
  return "text-red-600";
}

function fmtMoney(n: number | null) {
  if (n == null) return "—";
  return n.toLocaleString("en-MY", { maximumFractionDigits: 0 });
}

const _authenticityLabels: Record<string, string> = {
  unable_to_detect: "Unable to detect",
  inconclusive: "Inconclusive",
  generally_plausible: "Generally plausible (resume text)",
  possible_red_flags: "Possible red flags (needs review)",
};
const _companyExistsLabels: Record<string, string> = {
  unable_to_verify: "Unable to verify",
  unable_to_detect: "Unable to detect (no / insufficient data)",
};

function labelAuthenticity(v: string | undefined) {
  if (!v) return "—";
  return _authenticityLabels[v] || v.replace(/_/g, " ");
}

function labelCompanyExists(v: string | undefined) {
  if (!v) return "—";
  return _companyExistsLabels[v] || v.replace(/_/g, " ");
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
  busyMode.value = "full";
  busy.value = true;
  try {
    await post<A>(`/api/analysis/run/${id.value}`);
    await load();
    activeTab.value = "analysis";
  } catch (e: unknown) {
    err.value = String((e as Error)?.data || (e as Error)?.message || e);
  } finally {
    busy.value = false;
    busyMode.value = null;
  }
}

async function match(jobId: number) {
  err.value = "";
  busyMode.value = "match";
  busy.value = true;
  try {
    await post<A>(`/api/analysis/match/${id.value}/${jobId}`);
    await load();
    activeTab.value = "analysis";
  } catch (e: unknown) {
    err.value = String((e as Error)?.data || (e as Error)?.message || e);
  } finally {
    busy.value = false;
    busyMode.value = null;
  }
}
</script>
