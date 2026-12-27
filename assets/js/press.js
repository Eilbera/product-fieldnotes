'use strict';
const byId = id => document.getElementById(id);
byId('theme').onclick = () => document.documentElement.toggleAttribute('data-dark');
const slider = byId('heavy');
if (slider) {
  const update = () => {
    const n = Number(slider.value);
    const total = 30 * n + 10 * (10 - n);
    byId('count').textContent = n;
    byId('total').textContent = '$' + total;
    byId('shared').textContent = '$' + Math.max(0, total - 190);
    byId('solo').textContent = '$' + n * (30 - 19);
  };
  slider.addEventListener('input', update);
  update();
}
