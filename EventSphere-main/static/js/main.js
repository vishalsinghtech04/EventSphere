// EventSphere Main JavaScript Module

document.addEventListener('DOMContentLoaded', () => {
  // Mobile sidebar toggle
  const mobileToggle = document.getElementById('mobileMenuToggle');
  const sidebar = document.getElementById('sidebar');

  if (mobileToggle && sidebar) {
    mobileToggle.addEventListener('click', () => {
      sidebar.classList.toggle('open');
    });
  }

  // Toast close handler
  const toastCloses = document.querySelectorAll('.toast-close');
  toastCloses.forEach(btn => {
    btn.addEventListener('click', () => {
      const toast = btn.closest('.flash-toast');
      if (toast) {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100%)';
        setTimeout(() => toast.remove(), 250);
      }
    });
  });

  // Auto-hide toast notifications after 5 seconds
  setTimeout(() => {
    document.querySelectorAll('.flash-toast').forEach(toast => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100%)';
      setTimeout(() => toast.remove(), 250);
    });
  }, 5000);
});

// Modal helpers
function openModal(modalId) {
  const backdrop = document.getElementById(modalId);
  if (backdrop) {
    backdrop.classList.add('show');
  }
}

function closeModal(modalId) {
  const backdrop = document.getElementById(modalId);
  if (backdrop) {
    backdrop.classList.remove('show');
  }
}
