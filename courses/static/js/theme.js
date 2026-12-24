// Loaded before the page is drawn, so the right theme shows from the start.
(() => {
  const system = window.matchMedia('(prefers-color-scheme: dark)');
  const saved = () => {
    try {
      return localStorage.getItem('theme');
    } catch {
      return null;
    }
  };
  const apply = () => {
    const theme = saved() || (system.matches ? 'dark' : 'light');
    document.documentElement.dataset.theme = theme;
  };
  apply();
  system.addEventListener('change', apply);
})();
