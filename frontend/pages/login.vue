<template>
  <div class="mx-auto flex min-h-screen max-w-md flex-col justify-center p-4">
    <h1 class="text-2xl font-semibold text-slate-900">Sign in</h1>
    <p class="mt-1 text-sm text-slate-500">HR resume analysis</p>
    <form
      class="mt-6 space-y-4"
      @submit.prevent="submit"
    >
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
        <label class="block text-sm font-medium text-slate-700">Password</label>
        <input
          v-model="password"
          type="password"
          required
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
        {{ loading ? "…" : "Sign in" }}
      </button>
    </form>
    <p class="mt-4 text-center text-sm text-slate-500">
      No account?
      <NuxtLink
        to="/register"
        class="text-indigo-600 hover:underline"
        >Register</NuxtLink
      >
    </p>
  </div>
</template>

<script setup lang="ts">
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
    await auth.login(email.value, password.value);
    await navigateTo("/");
  } catch (e: unknown) {
    err.value = (e as Error)?.message || "Login failed";
  } finally {
    loading.value = false;
  }
}
</script>
