// The menu button is the only script. Without it, the navigation is simply always visible.
const button = document.querySelector(".menu");
const nav = document.querySelector(".site-header nav");
function setOpen(open) {
  nav.classList.toggle("open", open);
  button.setAttribute("aria-expanded", String(open));
}
button.addEventListener("click", () => setOpen(!nav.classList.contains("open")));
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && nav.classList.contains("open")) {
    setOpen(false);
    button.focus();
  }
});
