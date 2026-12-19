const menu = document.querySelector('#menu');
const navigation = document.querySelector('#navigation');
function toggle(open) {
  navigation.classList.toggle('open', open);
  menu.setAttribute('aria-expanded', String(open));
}
menu?.addEventListener('click', () => toggle(!navigation.classList.contains('open')));
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && navigation?.classList.contains('open')) {
    toggle(false);
    menu.focus();
  }
});
document.addEventListener('click', e => {
  if (!e.target.closest('#navigation, #menu') && navigation?.classList.contains('open')) toggle(false);
  e.target.closest('[data-dismiss]')?.parentElement.remove();
});
const modal = document.querySelector('#confirm');
document.querySelectorAll('[data-confirm]').forEach(form => {
  form.addEventListener('submit', e => {
    if (form.dataset.accepted) return;
    e.preventDefault();
    modal.querySelector('p').textContent = form.dataset.confirm;
    modal.returnValue = '';
    modal.addEventListener('close', () => {
      if (modal.returnValue === 'yes') {
        form.dataset.accepted = 'yes';
        form.requestSubmit(e.submitter || undefined);
        delete form.dataset.accepted;
      }
    }, {once:true});
    modal.showModal();
  });
});
document.querySelectorAll('[data-reveal]').forEach(button => {
  button.addEventListener('click', () => {
    const input = document.getElementById(button.dataset.reveal);
    input.type = input.type === 'password' ? 'text' : 'password';
    button.textContent = input.type === 'text' ? 'Hide' : 'Show';
  });
});
