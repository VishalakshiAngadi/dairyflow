/* ============================================
   DairyFlow Main JavaScript
   ============================================ */

document.addEventListener('DOMContentLoaded', function() {

    // ---- Sidebar Toggle (Mobile) ----
    const hamburger = document.querySelector('.hamburger');
    const sidebar = document.querySelector('.sidebar');
    const overlay = document.querySelector('.sidebar-overlay');

    if (hamburger) {
        hamburger.addEventListener('click', () => {
            sidebar.classList.toggle('open');
            if (overlay) overlay.classList.toggle('show');
        });
    }

    if (overlay) {
        overlay.addEventListener('click', () => {
            sidebar.classList.remove('open');
            overlay.classList.remove('show');
        });
    }

    // ---- Alert Auto-dismiss ----
    document.querySelectorAll('.alert').forEach(alert => {
        // Auto-dismiss after 6 seconds
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(() => alert.remove(), 300);
        }, 6000);
    });

    document.querySelectorAll('.alert-close').forEach(btn => {
        btn.addEventListener('click', () => {
            const alert = btn.closest('.alert');
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 300);
        });
    });

    // ---- Notification Dropdown ----
    const notifBtn = document.querySelector('.notification-btn');
    const notifDropdown = document.querySelector('.notification-dropdown');

    if (notifBtn && notifDropdown) {
        notifBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            notifDropdown.classList.toggle('show');
        });

        document.addEventListener('click', () => {
            notifDropdown.classList.remove('show');
        });

        notifDropdown.addEventListener('click', (e) => {
            e.stopPropagation();
        });
    }

    // ---- CSRF Token for AJAX ----
    window.getCSRFToken = function() {
        const meta = document.querySelector('meta[name="csrf-token"]');
        return meta ? meta.getAttribute('content') : '';
    };

    // ---- Indian Number Formatting ----
    window.formatIndianNumber = function(num) {
        if (num === null || num === undefined) return '0';
        num = parseFloat(num);
        if (isNaN(num)) return '0';

        const isNegative = num < 0;
        num = Math.abs(num);

        const parts = num.toFixed(2).split('.');
        let intPart = parts[0];
        const decPart = parts[1];

        // Indian grouping: last 3, then groups of 2
        if (intPart.length > 3) {
            const last3 = intPart.slice(-3);
            const remaining = intPart.slice(0, -3);
            const groups = [];
            for (let i = remaining.length; i > 0; i -= 2) {
                groups.unshift(remaining.slice(Math.max(0, i - 2), i));
            }
            intPart = groups.join(',') + ',' + last3;
        }

        return (isNegative ? '-' : '') + '₹' + intPart + '.' + decPart;
    };

    // Format all elements with data-rupee attribute
    document.querySelectorAll('[data-rupee]').forEach(el => {
        const val = parseFloat(el.getAttribute('data-rupee'));
        el.textContent = formatIndianNumber(val);
    });

    // ---- Date Formatting (DD-MM-YYYY) ----
    window.formatDateIndian = function(dateStr) {
        if (!dateStr) return '';
        const d = new Date(dateStr);
        if (isNaN(d)) return dateStr;
        const dd = String(d.getDate()).padStart(2, '0');
        const mm = String(d.getMonth() + 1).padStart(2, '0');
        const yyyy = d.getFullYear();
        return `${dd}-${mm}-${yyyy}`;
    };

    // ---- Confirm Delete ----
    document.querySelectorAll('[data-confirm]').forEach(el => {
        el.addEventListener('click', (e) => {
            const msg = el.getAttribute('data-confirm') || 'Are you sure?';
            if (!confirm(msg)) {
                e.preventDefault();
            }
        });
    });

    // ---- Print ----
    window.printPage = function() {
        window.print();
    };
});
