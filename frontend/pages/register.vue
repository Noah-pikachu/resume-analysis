<template>
  <div class="mx-auto flex min-h-screen max-w-md flex-col justify-center p-4">
    <h1 class="text-2xl font-semibold text-slate-900">Create account</h1>
    <p class="mt-1 text-sm text-slate-500">For HR and hiring teams</p>
    <form
      class="mt-6 space-y-4"
      @submit.prevent="submit"
    >
      <div>
        <label class="block text-sm font-medium text-slate-700">Name</label>
        <input
          v-model="name"
          type="text"
          required
          class="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
        />
      </div>
      <div>
        <label class="block text-sm font-medium text-slate-700">Email</label>
        <input
          v-model="email"
          type="email"
          required
          class="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
        />
      </div>
      <div>
        <label class="block text-sm font-medium text-slate-700">Password (min 6)</label>
        <input
          v-model="password"
          type="password"
          required
          minlength="6"
          class="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
        />
      </div>
      <p
        v-if="err"
        class="text-sm text-red-600"
        >{{ err }}</p
      >
      <button
        type="submit"
        class="w-full rounded-md bg-indigo-600 py-2 text-sm font-medium text-white hover:bg-indigo-500"
        :disabled="loading"
      >
        {{ loading ? "…" : "Register" }}
      </button>
    </form>
    <p class="mt-4 text-center text-sm text-slate-500">
      Already have an account?
      <NuxtLink
        to="/login"
        class="text-indigo-600 hover:underline"
        >Sign in</NuxtLink
      >
    </p>
  </div>
</template>

<script setup lang="ts">
const name = ref("");
const email = ref("");
const password = ref("");
const err = ref("");
const loading = ref(false);
const auth = useAuthStore();
const c = useCookie("hr_token");

onMounted(() => {
  if (c.value) {
    navigateTo("/");
  }
});

async function submit() {
  err.value = "";
  loading.value = true;
  try {
    await auth.register(email.value, password.value, name.value);
    await navigateTo("/");
  } catch (e: unknown) {
    err.value = (e as Error)?.message || "Registration failed";
  } finally {
    loading.value = false;
  }
}
</script>
