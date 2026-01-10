/* ============================================================
   FILE: app/static/js/search/filters.js
============================================================ */

// --- CURRENCY UTILS ---
// Only format when the user finishes typing (Blur) to avoid jumping cursors
window.formatOnBlur = function (input) {
    let value = input.value.replace(/\D/g, '');
    if (value) {
        input.value = new Intl.NumberFormat('en-US').format(value);
    } else {
        input.value = '';
    }
};

// Remove commas when the user wants to edit (Focus)
window.unformatOnFocus = function (input) {
    input.value = input.value.replace(/,/g, '');
};

document.addEventListener('DOMContentLoaded', function () {

    const filterForm = document.getElementById('filterForm');
    const sortSelect = document.getElementById('sortSelect');
    const hiddenSortInput = document.getElementById('hiddenSortInput');

    // 1. XỬ LÝ SUBMIT FORM BỘ LỌC
    if (filterForm) {
        filterForm.addEventListener('submit', function (e) {
            // Xử lý tiền tệ (giữ nguyên logic cũ)
            const minInput = document.getElementById('min_price');
            const maxInput = document.getElementById('max_price');

            if (minInput && maxInput) {
                let minVal = parseInt(minInput.value.replace(/,/g, '')) || 0;
                let maxVal = parseInt(maxInput.value.replace(/,/g, '')) || 0;
                if (maxVal > 0 && maxVal < 80000) maxVal = 80000;
                if (maxVal > 0 && minVal > maxVal) {
                    let temp = minVal; minVal = maxVal; maxVal = temp;
                }
                minInput.value = minVal;
                maxInput.value = maxVal === 0 ? "" : maxVal;
            }
        });
    }

    // 2. [QUAN TRỌNG] XỬ LÝ DROPDOWN SẮP XẾP MỚI
    // Thay vì reload URL, ta cập nhật input ẩn và Submit Form
    if (sortSelect && filterForm && hiddenSortInput) {
        sortSelect.addEventListener('change', function () {
            // Gán giá trị sort vừa chọn vào thẻ input ẩn trong form
            hiddenSortInput.value = this.value;

            // Tự động bấm nút "Áp dụng bộ lọc"
            filterForm.submit();
        });
    }
});