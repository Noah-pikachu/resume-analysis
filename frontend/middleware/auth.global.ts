export default defineNuxtRouteMiddleware((to) => {
  if (to.path === "/login" || to.path === "/register") {
    return;
  }
  const c = useCookie("hr_token");
  if (!c.value) {
    return navigateTo("/login");
  }
});
