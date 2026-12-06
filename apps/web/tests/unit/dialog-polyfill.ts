/**
 * jsdom does not implement the native dialog methods the shared `Dialog` primitive calls. The
 * polyfill only mirrors the `open` attribute, which is all the component reads back.
 */
export function stubDialogs(): void {
  if (typeof HTMLDialogElement === "undefined") return;
  HTMLDialogElement.prototype.showModal = function showModal(this: HTMLDialogElement) {
    this.setAttribute("open", "");
  };
  HTMLDialogElement.prototype.close = function close(this: HTMLDialogElement) {
    this.removeAttribute("open");
  };
}
