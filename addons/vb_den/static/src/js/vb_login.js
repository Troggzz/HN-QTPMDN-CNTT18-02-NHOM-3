document.addEventListener('DOMContentLoaded', () => {
  const pull = document.querySelector('.vb-lamp-pull');
  if (!pull) return;
  setTimeout(() => document.body.classList.add('vb-lamp-on'), 450);
  pull.addEventListener('click', () => document.body.classList.toggle('vb-lamp-on'));
});
