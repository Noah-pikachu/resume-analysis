<template>
  <div>
    <h1 class="text-2xl font-semibold text-slate-900">Job positions</h1>
    <p class="mt-1 text-sm text-slate-500">Target roles for matching</p>
    <form
      class="mt-4 flex max-w-2xl flex-col gap-3"
      @submit.prevent="create"
    >
      <div>
        <label class="block text-xs text-slate-500">Title</label>
        <input
          v-model="form.title"
          class="w-full rounded-md border border-slate-300 px-3 py-2"
          required
        />
      </div>
      <div>
        <label class="block text-xs text-slate-500">Description</label>
        <textarea
          v-model="form.description"
          class="h-32 w-full rounded-md border border-slate-300 px-3 py-2"
        />
      </div>
      <div class="flex gap-2">
        <div>
          <label class="block text-xs text-slate-500">Min salary (optional)</label>
          <input
            v-model.number="form.salary_min"
            type="number"
            class="w-32 rounded-md border border-slate-300 px-3 py-1.5"
          />
        </div>
        <div>
          <label class="block text-xs text-slate-500">Max salary (optional)</label>
          <input
            v-model.number="form.salary_max"
            type="number"
            class="w-32 rounded-md border border-slate-300 px-3 py-1.5"
          />
        </div>
      </div>
      <button
        type="submit"
        class="w-fit rounded-md bg-indigo-600 px-4 py-2 text-sm text-white"
        :disabled="saving"
      >
        {{ saving ? "…" : "Add job" }}
      </button>
    </form>
    <p
      v-if="formErr"
      class="mt-2 text-sm text-red-600"
      >{{ formErr }}</p
    >
    <h2 class="mt-8 text-sm font-medium uppercase text-slate-500">List</h2>
    <ul
      v-if="items.length"
      class="mt-2 space-y-2"
    >
      <li
        v-for="j in items"
        :key="j.id"
        class="flex items-center justify-between rounded border border-slate-200 bg-white px-3 py-2"
      >
        <NuxtLink
          :to="`/jobs/${j.id}`"
          class="text-indigo-600 hover:underline"
          >{{ j.title }}</NuxtLink
        >
        <button
          type="button"
          class="text-sm text-red-600"
          @click="remove(j.id)"
        >
          Delete
        </button>
      </li>
    </ul>
    <p
      v-else
      class="mt-2 text-sm text-slate-500"
    >
      No job positions
    </p>
  </div>
</template>

<script setup lang="ts">
type J = {
  id: number;
  title: string;
  description: string;
  salary_min: number | null;
  salary_max: number | null;
  created_at: string;
};

const { get, post, del } = useApi();
const items = ref<J[]>([]);
const form = reactive({ title: "", description: "", salary_min: null as number | null, salary_max: null as number | null });
const formErr = ref("");
const saving = ref(false);

async function load() {
  items.value = await get<J[]>("/api/jobs");
}

onMounted(load);

async function create() {
  formErr.value = "";
  saving.value = true;
  try {
    await post("/api/jobs", {
      title: form.title,
      description: form.description,
      salary_min: form.salary_min,
      salary_max: form.salary_max,
    });
    form.title = "";
    form.description = "";
    form.salary_min = null;
    form.salary_max = null;
    await load();
  } catch (e: unknown) {
    formErr.value = String(e);
  } finally {
    saving.value = false;
  }
}

async function remove(id: number) {
  if (!confirm("Delete?")) {
    return;
  }
  await del(`/api/jobs/${id}`);
  await load();
}
</script>
