/* ArtHub Marketplace — Main JavaScript */

document.addEventListener('DOMContentLoaded', function () {

    // ── Auto-dismiss flash alerts after 4s ──────────────────────────────────
    setTimeout(function () {
        document.querySelectorAll('#flash-container .alert').forEach(function (el) {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(el);
            bsAlert.close();
        });
    }, 4000);

    // ── Confirm dialogs for delete buttons ──────────────────────────────────
    document.querySelectorAll('[data-confirm]').forEach(function (btn) {
        btn.addEventListener('click', function (e) {
            if (!confirm(this.dataset.confirm)) {
                e.preventDefault();
            }
        });
    });

    // ── Cart quantity: auto-submit on change ────────────────────────────────
    document.querySelectorAll('input[name="quantity"]').forEach(function (input) {
        input.addEventListener('change', function () {
            const val = parseInt(this.value, 10);
            if (isNaN(val) || val < 1) {
                this.value = 1;
            }
            this.closest('form').submit();
        });
    });

    // ── Animate product cards on scroll (Intersection Observer) ─────────────
    if ('IntersectionObserver' in window) {
        const cards = document.querySelectorAll('.product-card');
        const observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.1 });

        cards.forEach(function (card) {
            card.style.opacity = '0';
            card.style.transform = 'translateY(20px)';
            card.style.transition = 'opacity .4s ease, transform .4s ease';
            observer.observe(card);
        });
    }

    // ── Price formatting in inputs ──────────────────────────────────────────
    const priceInputs = document.querySelectorAll('input[name="price"]');
    priceInputs.forEach(function (input) {
        input.addEventListener('blur', function () {
            const val = parseFloat(this.value);
            if (!isNaN(val) && val < 0) {
                this.value = '';
                showToast('Цена должна быть больше 0', 'warning');
            }
        });
    });

    // ── Toast notification helper ───────────────────────────────────────────
    window.showToast = function (message, type) {
        type = type || 'info';
        const container = document.getElementById('flash-container');
        if (!container) return;

        const iconMap = {
            success: 'bi-check-circle-fill',
            danger:  'bi-exclamation-triangle-fill',
            warning: 'bi-exclamation-circle-fill',
            info:    'bi-info-circle-fill',
        };

        const alertEl = document.createElement('div');
        alertEl.className = 'alert alert-' + type + ' alert-dismissible fade show shadow-sm';
        alertEl.role = 'alert';
        alertEl.innerHTML =
            '<i class="bi ' + (iconMap[type] || iconMap.info) + ' me-2"></i>' +
            message +
            '<button type="button" class="btn-close" data-bs-dismiss="alert"></button>';
        container.appendChild(alertEl);

        setTimeout(function () {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
            bsAlert.close();
        }, 3500);
    };

    // ── Highlight active nav link ───────────────────────────────────────────
    const currentPath = window.location.pathname;
    document.querySelectorAll('.navbar-nav .nav-link').forEach(function (link) {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });

    // ── Back-to-top button (auto-injects) ───────────────────────────────────
    const topBtn = document.createElement('button');
    topBtn.id = 'backToTop';
    topBtn.className = 'btn btn-primary rounded-circle shadow';
    topBtn.style.cssText = 'position:fixed;bottom:30px;right:30px;width:46px;height:46px;display:none;z-index:999;padding:0;align-items:center;justify-content:center;';
    topBtn.innerHTML = '<i class="bi bi-arrow-up-short fs-5"></i>';
    topBtn.title = 'Наверх';
    topBtn.addEventListener('click', function () {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });
    document.body.appendChild(topBtn);

    window.addEventListener('scroll', function () {
        topBtn.style.display = window.scrollY > 400 ? 'flex' : 'none';
    });

});
