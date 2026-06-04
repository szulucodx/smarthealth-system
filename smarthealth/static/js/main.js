document.addEventListener('click', (event) => {
  const target = event.target.closest('.js-confirm');
  if (!target) {
    return;
  }

  const message = target.getAttribute('data-confirm') || 'Are you sure?';
  if (!window.confirm(message)) {
    event.preventDefault();
  }
});


// Toggle password visibility for buttons with class .js-toggle-password
document.addEventListener('click', (event) => {
  const btn = event.target.closest('.js-toggle-password');
  if (!btn) return;
  // find the input in the same .form-group or the previous input sibling
  const container = btn.closest('.form-group') || btn.parentElement;
  let input = null;
  if (container) {
    input = container.querySelector('input[type="password"], input[type="text"]');
  }
  // fallback: previousElementSibling if layout used inline wrapper
  if (!input && btn.previousElementSibling && btn.previousElementSibling.tagName === 'INPUT') {
    input = btn.previousElementSibling;
  }
  if (!input) return;

  if (input.type === 'password') {
    input.type = 'text';
    btn.textContent = 'Hide';
  } else {
    input.type = 'password';
    btn.textContent = 'Show';
  }
});
