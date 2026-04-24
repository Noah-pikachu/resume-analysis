<template>
  <div v-if="j">
    <h1 class="text-2xl font-semibold text-slate-900">{{ j.title }}</h1>
    <p class="mt-1 text-sm text-slate-500">
      Salary: {{ j.salary_min != null || j.salary_max != null ? [j.salary_min, j.salary_max].filter((x) => x != null).join(" – ") : "—" }} MYR
    </p>
    <h2 class="mt-4 text-sm font-medium text-slate-600">Description</h2>
    <p class="mt-1 whitespace-pre-wrap text-sm text-slate-800">{{ j.description || "—" }}</p>
    <h2 class="mt-8 text-sm font-medium uppercase text-slate-500">Candidates with analysis for this job</h2>
    <ul
      v-if="matches.length"
      class="mt-2"
    >
      <li
        v-for="m in matches"
        :key="m.id"
        class="py-1"
      >
        <NuxtLink
          :to="`/candidates/${m.id}`"
          class="text-indigo-600 hover:underline"
          >{{ m.full_name }}</NuxtLink
        >
        <span class="ml-2 text-xs text-slate-500">{{ m.status }}</span>
      </li>
    </ul>
    <p
      v-else
      class="text-sm text-slate-500"
    >
      No matches yet. Run "Match to job" from a candidate.
    </p>
  </div>
</template>

<script setup lang="ts">
const route = useRoute();
const { get } = useApi();
type Job = {
  id: number;
  title: string;
  description: string;
  salary_min: number | null;
  salary_max: number | null;
};

type M = { id: number; full_name: string; status: string };

const j = ref<Job | null>(null);
const matches = ref<M[]>([]);
const id = computed(() => Number(route.params.id));

onMounted(async () => {
  j.value = await get<Job>(`/api/jobs/${id.value}`);
  matches.value = await get<M[]>(`/api/jobs/${id.value}/matches`);
});
</script>
