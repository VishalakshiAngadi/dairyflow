/* ============================================
   DairyFlow Sales Form JS
   ============================================ */

document.addEventListener('DOMContentLoaded', function() {
    const itemsContainer = document.getElementById('sale-items');
    const addItemBtn = document.getElementById('add-item-btn');

    if (!itemsContainer || !addItemBtn) return;

    let itemIndex = 0;

    addItemBtn.addEventListener('click', () => addItemRow());

    // Add first row
    addItemRow();

    function addItemRow() {
        const row = document.createElement('div');
        row.className = 'item-row';
        row.innerHTML = `
            <div class="form-group">
                <label class="form-label">Product</label>
                <select name="product_id[]" class="form-control product-select" required>
                    <option value="">Select product</option>
                    ${getProductOptions()}
                </select>
            </div>
            <div class="form-group">
                <label class="form-label">Qty</label>
                <input type="number" name="quantity[]" class="form-control item-qty" step="0.001" min="0.001" required>
            </div>
            <div class="form-group">
                <label class="form-label">Price (₹)</label>
                <input type="number" name="unit_price[]" class="form-control item-price" step="0.01" min="0" required>
            </div>
            <div class="form-group">
                <label class="form-label">Tax %</label>
                <input type="number" name="tax_rate[]" class="form-control item-tax" step="0.01" min="0" value="0">
            </div>
            <div class="form-group">
                <label class="form-label">Discount (₹)</label>
                <input type="number" name="item_discount[]" class="form-control item-discount" step="0.01" min="0" value="0">
            </div>
            <button type="button" class="remove-item" title="Remove">×</button>
        `;
        itemsContainer.appendChild(row);

        // Product select change handler
        const select = row.querySelector('.product-select');
        select.addEventListener('change', function() {
            if (this.value) {
                fetch(`/sales/api/product/${this.value}`)
                    .then(r => r.json())
                    .then(product => {
                        row.querySelector('.item-price').value = product.selling_price;
                        row.querySelector('.item-tax').value = product.tax_rate;
                    });
            }
        });

        // Remove button
        row.querySelector('.remove-item').addEventListener('click', () => {
            if (itemsContainer.children.length > 1) {
                row.remove();
                updateTotals();
            }
        });

        // Auto-calculate on input change
        row.querySelectorAll('input').forEach(input => {
            input.addEventListener('input', updateTotals);
        });

        itemIndex++;
    }

    function getProductOptions() {
        const productData = document.getElementById('product-data');
        if (!productData) return '';
        try {
            const products = JSON.parse(productData.value);
            return products.map(p =>
                `<option value="${p.id}">${p.name} (Stock: ${p.stock} ${p.unit})</option>`
            ).join('');
        } catch(e) {
            return '';
        }
    }

    function updateTotals() {
        let subtotal = 0;
        let totalTax = 0;

        itemsContainer.querySelectorAll('.item-row').forEach(row => {
            const qty = parseFloat(row.querySelector('.item-qty')?.value || 0);
            const price = parseFloat(row.querySelector('.item-price')?.value || 0);
            const taxRate = parseFloat(row.querySelector('.item-tax')?.value || 0);
            const discount = parseFloat(row.querySelector('.item-discount')?.value || 0);

            const lineSubtotal = qty * price;
            const lineTax = (lineSubtotal - discount) * (taxRate / 100);

            subtotal += lineSubtotal;
            totalTax += lineTax;
        });

        const discountEl = document.getElementById('discount-amount');
        const globalDiscount = parseFloat(discountEl?.value || 0);
        const total = subtotal + totalTax - globalDiscount;

        const subtotalEl = document.getElementById('display-subtotal');
        const taxEl = document.getElementById('display-tax');
        const totalEl = document.getElementById('display-total');

        if (subtotalEl) subtotalEl.textContent = '₹' + subtotal.toFixed(2);
        if (taxEl) taxEl.textContent = '₹' + totalTax.toFixed(2);
        if (totalEl) totalEl.textContent = '₹' + total.toFixed(2);
    }

    // Listen for global discount changes
    const discountInput = document.getElementById('discount-amount');
    if (discountInput) {
        discountInput.addEventListener('input', updateTotals);
    }

    // Make updateTotals available globally
    window.updateSaleTotals = updateTotals;
});
