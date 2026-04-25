<template>
  <div>
    <h1 class="text-2xl font-semibold text-slate-900">Dashboard</h1>
    <p class="mt-1 text-sm text-slate-500">Overview of candidates and recent uploads</p>
    <div class="mt-6 grid gap-4 sm:grid-cols-2">
      <div class="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <div class="text-3xl font-bold text-slate-900">
          {{ total }}
        </div>
        <div class="text-sm text-slate-500">Total candidates</div>
      </div>
      <div class="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <NuxtLink
          to="/upload"
          class="text-indigo-600 hover:underline"
        >
          Upload resumes
        </NuxtLink
        >
        <p class="mt-1 text-sm text-slate-500">PDF or Word documents</p>
      </div>
    </div>
    <h2 class="mt-8 text-lg font-medium text-slate-900">Recent candidates</h2>
    <ul
      v-if="items.length"
      class="mt-3 divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white"
    >
      <li
        v-for="c in items"
        :key="c.id"
        class="px-4 py-3"
      >
        <NuxtLink
          :to="`/candidates/${c.id}`"
          class="font-medium text-indigo-600 hover:underline"
          >{{ c.full_name || "Unnamed" }}</NuxtLink
        >
        <span
          v-if="c.position"
          class="ml-2 text-xs text-slate-600"
        >· {{ c.position }}</span>
        <span class="ml-2 text-xs text-slate-500">{{ c.status }}</span>
      </li>
    </ul>
    <p
      v-else
      class="mt-3 text-sm text-slate-500"
    >
      No candidates yet. Upload a resume to get started.
    </p>
  </div>
</template>

<script setup lang="ts">
type C = { id: number; full_name: string; position: string | null; status: string };
const { get } = useApi();
const total = ref(0);
const items = ref<C[]>([]);

onMounted(async () => {
  const r = await get<{
    items: C[];
    total: number;
  }>("/api/resumes?page=1&page_size=5");
  total.value = r.total;
  items.value = r.items;
});
</script>
