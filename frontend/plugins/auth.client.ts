export default defineNuxtPlugin(async () => {
  const auth = useAuthStore();
  auth.initFromCookie();
  if (auth.token) {
    try {
      await auth.fetchMe();
    } catch {
      auth.setToken(null);
    }
  }
});
