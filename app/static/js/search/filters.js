// Function to fetch hotels based on active filters
async function fetchFilteredHotels() {
    const priceMax = document.getElementById('priceRange').value;
    const pool = document.getElementById('checkPool').checked;
    
    const params = new URLSearchParams({
        price_max: priceMax,
        facility_pool: pool
    });

    const response = await fetch(`/api/v1/hotels?${params.toString()}`);
    const html = await response.text(); // Giả sử API trả về HTML fragment hoặc JSON để render
    
    // Nếu trả về JSON, ta dùng JS để build DOM. 
    // Nếu dùng Jinja, ta có thể trả về partial template html.
    document.getElementById('hotelListContainer').innerHTML = html;
}

// Attach event listeners (Debounce should be used here)
document.getElementById('applyFiltersBtn').addEventListener('click', fetchFilteredHotels);

// 1. Hàm định dạng số tiền (thêm dấu phẩy khi gõ)
function formatCurrency(input) {
    // Xóa hết ký tự không phải số
    let value = input.value.replace(/\D/g, '');
    
    // Nếu có giá trị thì format kiểu Mỹ (dấu phẩy ngăn cách ngàn)
    if (value) {
        input.value = new Intl.NumberFormat('en-US').format(value);
    } else {
        input.value = '';
    }
}

// Chờ cho DOM tải xong mới gán sự kiện
document.addEventListener('DOMContentLoaded', function() {
    const filterForm = document.getElementById('filterForm');
    
    if (filterForm) {
        filterForm.addEventListener('submit', function(e) {
            const minInput = document.getElementById('min_price');
            const maxInput = document.getElementById('max_price');
            
            // Lấy giá trị số (xóa dấu phẩy đi để so sánh)
            let minVal = parseInt(minInput.value.replace(/,/g, '')) || 0;
            let maxVal = parseInt(maxInput.value.replace(/,/g, '')) || 0;

            // Yêu cầu: Max phải >= 80,000 VND
            if (maxVal < 80000 && maxVal !== 0) {
                maxVal = 80000;
                maxInput.value = "80,000"; 
            }

            // Logic phụ: Nếu Min > Max thì đổi chỗ (tránh lỗi)
            if (minVal > maxVal && maxVal !== 0) {
                let temp = minVal;
                minVal = maxVal;
                maxVal = temp;
                
                // Cập nhật lại giao diện đã đổi
                minInput.value = new Intl.NumberFormat('en-US').format(minVal);
                maxInput.value = new Intl.NumberFormat('en-US').format(maxVal);
            }
        });
    }
}); 