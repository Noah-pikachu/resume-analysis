<template>
  <div>
    <h1 class="text-2xl font-semibold text-slate-900">Candidates</h1>
    <p class="mt-1 text-sm text-slate-500">Search, filter, and run analysis</p>
    <div class="mt-4 flex flex-wrap items-end gap-3">
      <div>
        <label class="block text-xs text-slate-500">Search</label>
        <input
          v-model="q"
          class="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
          placeholder="Name, email, position, or IC"
          @keyup.enter="load"
        />
      </div>
      <div>
        <label class="block text-xs text-slate-500">Status</label>
        <select
          v-model="st"
          class="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
        >
          <option value="">All</option>
          <option value="pending">Pending</option>
          <option value="parsed">Parsed</option>
          <option value="analyzed">Analyzed</option>
          <option value="failed">Failed</option>
        </select>
      </div>
      <button
        type="button"
        class="rounded-md bg-slate-800 px-3 py-1.5 text-sm text-white"
        @click="load"
      >
        Search
      </button>
    </div>
    <p
      v-if="err"
      class="mt-2 text-sm text-red-600"
      >{{ err }}</p
    >
    <div class="mt-6 overflow-x-auto">
      <table
        v-if="items.length"
        class="w-full border-collapse text-left text-sm"
      >
        <thead>
          <tr class="border-b border-slate-200 text-slate-500">
            <th class="py-2 pr-4">
              <input
                v-model="selectAll"
                type="checkbox"
                @change="toggleAll"
              />
            </th>
            <th class="py-2 pr-4">Name</th>
            <th class="py-2 pr-4">Position</th>
            <!-- <th class="py-2 pr-4">IC</th> -->
            <th class="py-2 pr-4">Status</th>
            <th class="py-2 pr-4">Email</th>
            <th class="py-2 pr-4">Created</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="c in items"
            :key="c.id"
            class="border-b border-slate-100"
          >
            <td class="py-2 pr-4">
              <input
                v-model="selected"
                :value="c.id"
                type="checkbox"
              />
            </td>
            <td class="pr-4">
              <NuxtLink
                :to="`/candidates/${c.id}`"
                class="text-indigo-600 hover:underline"
                >{{ c.full_name || "Unnamed" }}</NuxtLink
              >
            </td>
            <td class="max-w-[12rem] truncate pr-4 text-slate-600" :title="c.position || undefined">{{
              c.position || "—"
            }}</td>
            <!-- <td class="max-w-[9rem] truncate pr-4 font-mono text-xs text-slate-600" :title="c.ic || undefined">{{
              c.ic || "—"
            }}</td> -->
            <td class="pr-4 text-slate-600">{{ c.status }}</td>
            <td class="pr-4 text-slate-600">{{ c.email || "—" }}</td>
            <td class="text-slate-500">
              {{ format(c.created_at) }}
            </td>
          </tr>
        </tbody>
      </table>
      <p
        v-else
        class="text-sm text-slate-500"
        >No candidates</p
      >
    </div>
    <div
      v-if="total > pageSize"
      class="mt-4 flex items-center gap-2 text-sm"
    >
      <button
        type="button"
        :disabled="page < 2"
        class="rounded border px-2 py-0.5 disabled:opacity-40"
        @click="prev"
      >
        Prev
      </button>
      <span>Page {{ page }} / {{ totalPages }}</span>
      <button
        type="button"
        :disabled="page >= totalPages"
        class="rounded border px-2 py-0.5 disabled:opacity-40"
        @click="next"
      >
        Next
      </button>
    </div>
    <div
      v-if="selected.length >= 2"
      class="mt-4"
    >
      <NuxtLink
        :to="compareLink"
        class="inline-block rounded-md bg-indigo-600 px-4 py-2 text-sm text-white"
      >
        Compare {{ selected.length }} candidates
      </NuxtLink
      >
    </div>
  </div>
</template>

<script setup lang="ts">
type C = {
  id: number;
  full_name: string;
  position: string | null;
  ic: string | null;
  email: string | null;
  status: string;
  created_at: string;
};

const { get } = useApi();
const err = ref("");
const items = ref<C[]>([]);
const total = ref(0);
const page = ref(1);
const pageSize = 20;
const q = ref("");
const st = ref("");
const selected = ref<number[]>([]);
const selectAll = ref(false);

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)));

const compareLink = computed(() => {
  const p = new URLSearchParams();
  for (const id of selected.value) {
    p.append("ids", String(id));
  }
  return `/candidates/compare?${p.toString()}`;
});

function format(iso: string) {
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

function toggleAll() {
  if (selectAll.value) {
    selected.value = items.value.map((c) => c.id);
  } else {
    selected.value = [];
  }
}

async function load() {
  err.value = "";
  try {
    const qs = new URLSearchParams({
      page: String(page.value),
      page_size: String(pageSize),
    });
    if (q.value) {
      qs.set("search", q.value);
    }
    if (st.value) {
      qs.set("status", st.value);
    }
    const r = await get<{ items: C[]; total: number; total_pages: number }>(
      `/api/resumes?${qs.toString()}`,
    );
    items.value = r.items;
    total.value = r.total;
  } catch (e: unknown) {
    err.value = String(e);
  }
}

onMounted(load);

function prev() {
  page.value = Math.max(1, page.value - 1);
  void load();
}

function next() {
  page.value = Math.min(totalPages.value, page.value + 1);
  void load();
}
</script>
