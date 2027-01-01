function batDen() {
    const pull = document.querySelector('.vb-lamp-pull');
    if (!pull) return;
    pull.setAttribute('aria-label', 'Bật/tắt đèn');
    setTimeout(() => document.body.classList.add('vb-lamp-on'), 450);
    pull.addEventListener('click', () => document.body.classList.toggle('vb-lamp-on'));
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', batDen);
} else {
    batDen();
}
