/* ============================================
   DairyFlow Purchases Form JS
   ============================================ */

document.addEventListener('DOMContentLoaded', function() {
    const itemsContainer = document.getElementById('purchase-items');
    const addItemBtn = document.getElementById('add-purchase-item-btn');

    if (!itemsContainer || !addItemBtn) return;

    addItemBtn.addEventListener('click', () => addItemRow());
    addItemRow();

    function addItemRow() {
        const row = document.createElement('div');
        row.className = 'item-row';
        row.style.gridTemplateColumns = '2fr 1fr 1fr 1fr 1fr 1fr 1fr auto';
        row.innerHTML = `
            <div class="form-group">
                <label class="form-label">Product</label>
                <select name="product_id[]" class="form-control" required>
                    <option value="">Select product</option>
                    ${getProductOptions()}
                </select>
            </div>
            <div class="form-group">
                <label class="form-label">Qty</label>
                <input type="number" name="quantity[]" class="form-control" step="0.001" min="0.001" required>
            </div>
            <div class="form-group">
                <label class="form-label">Price (₹)</label>
                <input type="number" name="unit_price[]" class="form-control" step="0.01" min="0" required>
            </div>
            <div class="form-group">
                <label class="form-label">Tax %</label>
                <input type="number" name="tax_rate[]" class="form-control" step="0.01" min="0" value="0">
            </div>
            <div class="form-group">
                <label class="form-label">Batch #</label>
                <input type="text" name="batch_number[]" class="form-control" placeholder="e.g., MLK-001">
            </div>
            <div class="form-group">
                <label class="form-label">Mfg Date</label>
                <input type="date" name="manufacturing_date[]" class="form-control">
            </div>
            <div class="form-group">
                <label class="form-label">Expiry</label>
                <input type="date" name="expiry_date[]" class="form-control">
            </div>
            <button type="button" class="remove-item" title="Remove">×</button>
        `;
        itemsContainer.appendChild(row);

        row.querySelector('.remove-item').addEventListener('click', () => {
            if (itemsContainer.children.length > 1) {
                row.remove();
            }
        });
    }

    function getProductOptions() {
        const productData = document.getElementById('product-data');
        if (!productData) return '';
        try {
            const products = JSON.parse(productData.value);
            return products.map(p =>
                `<option value="${p.id}">${p.name} (${p.unit})</option>`
            ).join('');
        } catch(e) {
            return '';
        }
    }
});
