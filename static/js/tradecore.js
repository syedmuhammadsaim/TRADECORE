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

    // Seamless In-App Navigation (Zero-Blink Content Loader)
    const topLoader = document.getElementById('tcTopLoader');

    function startLoader() {
      if (topLoader) {
        topLoader.style.opacity = '1';
        topLoader.style.width = '35%';
        setTimeout(() => { if (topLoader && topLoader.style.width === '35%') topLoader.style.width = '75%'; }, 80);
      }
    }

    function finishLoader() {
      if (topLoader) {
        topLoader.style.width = '100%';
        setTimeout(() => {
          topLoader.style.opacity = '0';
          setTimeout(() => { if (topLoader) topLoader.style.width = '0%'; }, 250);
        }, 100);
      }
    }

    function executeDynamicScripts(container) {
      const scripts = container.querySelectorAll('script');
      scripts.forEach(oldScript => {
        const newScript = document.createElement('script');
        Array.from(oldScript.attributes).forEach(attr => newScript.setAttribute(attr.name, attr.value));
        newScript.textContent = oldScript.textContent;
        oldScript.parentNode.replaceChild(newScript, oldScript);
      });
    }

    function updateSidebarActive(currentUrl) {
      try {
        const path = new URL(currentUrl, window.location.origin).pathname;
        document.querySelectorAll('.tc-sidebar-link').forEach(link => {
          const href = link.getAttribute('href');
          if (!href) return;
          const linkPath = new URL(href, window.location.origin).pathname;
          if (linkPath === path || (linkPath !== '/app/' && path.startsWith(linkPath))) {
            link.classList.add('active');
          } else {
            link.classList.remove('active');
          }
        });
      } catch (e) {}
    }

    function navigateToPage(url, pushState = true) {
      const mainContent = document.getElementById('tcAppContent');
      if (!mainContent) {
        window.location.href = url;
        return;
      }

      startLoader();
      mainContent.style.transition = 'opacity 0.12s ease';
      mainContent.style.opacity = '0.4';

      fetch(url, {
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
      })
      .then(res => {
        if (!res.ok) throw new Error('Fetch failed');
        return res.text();
      })
      .then(html => {
        const parser = new DOMParser();
        const doc = parser.parseFromString(html, 'text/html');
        const newContent = doc.getElementById('tcAppContent');

        if (!newContent) {
          window.location.href = url;
          return;
        }

        if (doc.title) {
          document.title = doc.title;
        }

        mainContent.innerHTML = newContent.innerHTML;
        mainContent.style.opacity = '1';

        if (pushState) {
          window.history.pushState({ spaUrl: url }, doc.title || '', url);
        }

        updateSidebarActive(url);
        executeDynamicScripts(mainContent);
        window.scrollTo({ top: 0, behavior: 'instant' });

        // Close mobile drawer if opened
        if (appSidebar && appSidebar.classList.contains('show')) {
          appSidebar.classList.remove('show');
          if (sidebarBackdrop) sidebarBackdrop.classList.remove('show');
        }

        finishLoader();
      })
      .catch(err => {
        window.location.href = url;
      });
    }

    // Intercept clicks on sidebar & header SPA links
    document.addEventListener('click', function (e) {
      const link = e.target.closest('.tc-sidebar-link, .tc-spa-link');
      if (!link) return;

      const href = link.getAttribute('href');
      if (!href || href.startsWith('#') || href.startsWith('javascript:') || link.target === '_blank' || href.includes('logout') || href.includes('/admin/')) {
        return;
      }

      if (href.startsWith('/app/') || href.startsWith('/accounts/')) {
        e.preventDefault();
        // Close open dropdown if clicked from top header dropdown
        const openDropdown = link.closest('.dropdown-menu');
        if (openDropdown && openDropdown.previousElementSibling) {
          const dd = bootstrap.Dropdown.getInstance(openDropdown.previousElementSibling);
          if (dd) dd.hide();
        }
        navigateToPage(href, true);
      }
    });

    // Handle browser Back / Forward history
    window.addEventListener('popstate', function (e) {
      if (e.state && e.state.spaUrl) {
        navigateToPage(e.state.spaUrl, false);
      } else {
        navigateToPage(window.location.href, false);
      }
    });
  });
})();
