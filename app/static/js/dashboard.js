/* ============================================
   DairyFlow Dashboard Charts (Chart.js)
   ============================================ */

document.addEventListener('DOMContentLoaded', function() {
    const chartsUrl = document.getElementById('charts-data-url');
    if (!chartsUrl) return;

    fetch(chartsUrl.value)
        .then(r => r.json())
        .then(data => {
            initMonthlySalesChart(data.monthly);
            initMonthlyProfitChart(data.monthly);
            initProductSalesChart(data.product_sales);
            initExpenseChart(data.expense_breakdown);
            initInventoryStatusChart(data.inventory_status);
        })
        .catch(err => console.error('Chart data error:', err));

    function initMonthlySalesChart(data) {
        const ctx = document.getElementById('monthlySalesChart');
        if (!ctx) return;
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Sales (₹)',
                    data: data.sales,
                    backgroundColor: 'rgba(59, 130, 246, 0.7)',
                    borderColor: 'rgba(59, 130, 246, 1)',
                    borderWidth: 1,
                    borderRadius: 6,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: ctx => '₹' + ctx.raw.toLocaleString('en-IN', {minimumFractionDigits: 2})
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: v => '₹' + (v >= 1000 ? (v/1000).toFixed(0) + 'K' : v)
                        }
                    }
                }
            }
        });
    }

    function initMonthlyProfitChart(data) {
        const ctx = document.getElementById('monthlyProfitChart');
        if (!ctx) return;
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Net Profit (₹)',
                    data: data.profits,
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    fill: true,
                    tension: 0.4,
                    pointBackgroundColor: '#10b981',
                    pointRadius: 4,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: ctx => '₹' + ctx.raw.toLocaleString('en-IN', {minimumFractionDigits: 2})
                        }
                    }
                },
                scales: {
                    y: {
                        ticks: {
                            callback: v => '₹' + (v >= 1000 ? (v/1000).toFixed(0) + 'K' : v)
                        }
                    }
                }
            }
        });
    }

    function initProductSalesChart(data) {
        const ctx = document.getElementById('productSalesChart');
        if (!ctx) return;

        const colors = [
            '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
            '#ec4899', '#06b6d4', '#f97316', '#14b8a6', '#6366f1'
        ];

        new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.labels,
                datasets: [{
                    data: data.data,
                    backgroundColor: colors.slice(0, data.labels.length),
                    borderWidth: 2,
                    borderColor: '#fff',
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: { padding: 12, font: { size: 11 } }
                    },
                    tooltip: {
                        callbacks: {
                            label: ctx => ctx.label + ': ₹' + ctx.raw.toLocaleString('en-IN', {minimumFractionDigits: 2})
                        }
                    }
                }
            }
        });
    }

    function initExpenseChart(data) {
        const ctx = document.getElementById('expenseChart');
        if (!ctx) return;

        const colors = [
            '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4',
            '#f97316', '#14b8a6', '#6366f1', '#10b981', '#3b82f6'
        ];

        new Chart(ctx, {
            type: 'pie',
            data: {
                labels: data.labels,
                datasets: [{
                    data: data.data,
                    backgroundColor: colors.slice(0, data.labels.length),
                    borderWidth: 2,
                    borderColor: '#fff',
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: { padding: 12, font: { size: 11 } }
                    },
                    tooltip: {
                        callbacks: {
                            label: ctx => ctx.label + ': ₹' + ctx.raw.toLocaleString('en-IN', {minimumFractionDigits: 2})
                        }
                    }
                }
            }
        });
    }

    function initInventoryStatusChart(data) {
        const ctx = document.getElementById('inventoryStatusChart');
        if (!ctx) return;
        new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.labels,
                datasets: [{
                    data: data.data,
                    backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
                    borderWidth: 2,
                    borderColor: '#fff',
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { padding: 16, font: { size: 12 } }
                    }
                }
            }
        });
    }
});
