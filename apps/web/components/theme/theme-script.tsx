/**
 * Applies the owner's stored theme before first paint.
 *
 * The generated token layer themes from `prefers-color-scheme` when `<html>` has no `data-theme`, so
 * a dark-mode visitor is dark with or without a stored choice. A stored `umbra.theme` value pins the
 * mode instead; running this in `<head>` means no light flash precedes hydration.
 */
const THEME_SCRIPT = `(function(){try{var theme=window.localStorage.getItem("umbra.theme");if(theme==="light"||theme==="dark"){document.documentElement.dataset.theme=theme;}}catch(error){}})();`;

export function ThemeScript() {
  return <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />;
}
