import { defineStore } from "pinia";

type User = { id: number; email: string; name: string };

export const useAuthStore = defineStore("auth", {
  state: () => ({
    token: null as string | null,
    user: null as User | null,
  }),
  actions: {
    setToken(t: string | null) {
      this.token = t;
      const c = useCookie("hr_token", { maxAge: 60 * 60 * 24 * 30, sameSite: "lax" });
      c.value = t || null;
    },
    async fetchMe() {
      const { public: pub } = useRuntimeConfig();
      if (!this.token) return;
      this.user = await $fetch<User>(`${pub.apiBase}/api/auth/me`, {
        credentials: "omit",
        headers: { Authorization: `Bearer ${this.token}` },
      });
    },
    async login(email: string, password: string) {
      const { public: pub } = useRuntimeConfig();
      const res = await $fetch<{ access_token: string }>(`${pub.apiBase}/api/auth/login`, {
        method: "POST",
        credentials: "omit",
        body: { email, password },
      });
      this.setToken(res.access_token);
      await this.fetchMe();
    },
    async register(email: string, password: string, name: string) {
      const { public: pub } = useRuntimeConfig();
      await $fetch(`${pub.apiBase}/api/auth/register`, {
        method: "POST",
        credentials: "omit",
        body: { email, password, name },
      });
      await this.login(email, password);
    },
    logout() {
      this.setToken(null);
      this.user = null;
      navigateTo("/login");
    },
    initFromCookie() {
      const c = useCookie("hr_token");
      if (c.value) {
        this.token = c.value;
      }
    },
  },
});
