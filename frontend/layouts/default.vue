<template>
  <div class="min-h-screen bg-slate-50 text-slate-900">
    <header
      v-if="showNav"
      class="border-b border-slate-200 bg-white"
    >
      <div
        class="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3"
      >
        <nav class="flex flex-wrap items-center gap-1 text-sm font-medium">
          <NuxtLink
            to="/"
            class="rounded-md px-3 py-1.5 text-slate-600 hover:bg-slate-100"
            >Dashboard</NuxtLink
          >
          <NuxtLink
            to="/upload"
            class="rounded-md px-3 py-1.5 text-slate-600 hover:bg-slate-100"
            >Upload</NuxtLink
          >
          <NuxtLink
            to="/candidates"
            class="rounded-md px-3 py-1.5 text-slate-600 hover:bg-slate-100"
            >Candidates</NuxtLink
          >
          <NuxtLink
            to="/jobs"
            class="rounded-md px-3 py-1.5 text-slate-600 hover:bg-slate-100"
            >Jobs</NuxtLink
          >
        </nav>
        <div class="flex items-center gap-2">
          <span
            v-if="auth.user"
            class="text-sm text-slate-500"
            >{{ auth.user.name }}</span
          >
          <button
            type="button"
            class="rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
            @click="auth.logout"
          >
            Log out
          </button>
        </div>
      </div>
    </header>
    <main :class="showNav ? 'mx-auto max-w-6xl p-4 sm:p-6' : ''">
      <slot />
    </main>
  </div>
</template>

<script setup lang="ts">
import { useAuthStore } from "~/stores/auth";

const auth = useAuthStore();
const route = useRoute();

const showNav = computed(() => {
  return route.path !== "/login" && route.path !== "/register";
});
</script>
