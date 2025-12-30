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