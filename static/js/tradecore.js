/**
 * TRADECORE Client Runtime
 * Theme switcher, UI interactivity, and form helpers
 */

(function () {
  'use strict';

  // Theme Management
  const getStoredTheme = () => localStorage.getItem('tc-theme');
  const setStoredTheme = theme => {
    localStorage.setItem('tc-theme', theme);
    document.cookie = `tc_theme=${theme};path=/;max-age=31536000;SameSite=Lax`;
  };

  const getPreferredTheme = () => {
    const storedTheme = getStoredTheme();
    if (storedTheme) {
      return storedTheme;
    }
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  };

  const setTheme = theme => {
    document.documentElement.setAttribute('data-bs-theme', theme);
    const themeIcon = document.getElementById('theme-icon');
    if (themeIcon) {
      if (theme === 'dark') {
        themeIcon.className = 'bi bi-sun-fill';
      } else {
        themeIcon.className = 'bi bi-moon-stars-fill';
      }
    }
  };

  setTheme(getPreferredTheme());

  window.addEventListener('DOMContentLoaded', () => {
    const themeToggleBtn = document.getElementById('theme-toggle');
    if (themeToggleBtn) {
      themeToggleBtn.addEventListener('click', () => {
        const currentTheme = document.documentElement.getAttribute('data-bs-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        setStoredTheme(newTheme);
        setTheme(newTheme);
      });
    }

    // Mobile Sidebar Toggle
    const sidebarToggleBtn = document.getElementById('tcSidebarToggle');
    const appSidebar = document.getElementById('tcAppSidebar');
    const sidebarBackdrop = document.getElementById('tcSidebarBackdrop');

    const toggleSidebar = () => {
      if (appSidebar) appSidebar.classList.toggle('show');
      if (sidebarBackdrop) sidebarBackdrop.classList.toggle('show');
    };

    if (sidebarToggleBtn) {
      sidebarToggleBtn.addEventListener('click', toggleSidebar);
    }
    if (sidebarBackdrop) {
      sidebarBackdrop.addEventListener('click', toggleSidebar);
    }

    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
      setTimeout(() => {
        const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
        if (bsAlert) {
          bsAlert.close();
        }
      }, 5000);
    });
  });
})();
