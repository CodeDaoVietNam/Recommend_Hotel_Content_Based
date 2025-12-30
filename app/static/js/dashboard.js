document.addEventListener("DOMContentLoaded", function() {
    const promptBtn = document.getElementById('promptBtn');
    const searchInput = document.getElementById('searchInput');
    const searchForm = searchInput.closest('form'); // Tìm cái form bao bọc bên ngoài

    if (promptBtn && searchInput) {
        
        // 1. Xử lý logic khi bấm nút ĐÈN (Giữ nguyên logic cũ)
        promptBtn.addEventListener('click', function() {
            searchInput.classList.toggle('search-expanded');

            if (promptBtn.classList.contains('btn-outline-warning')) {
                // BẬT
                promptBtn.classList.remove('btn-outline-warning');
                promptBtn.classList.add('btn-warning');
                searchInput.focus();
                searchInput.placeholder = "Describe your dream hotel (e.g., I want a cheap hotel in Hanoi near the lake...)";
            } else {
                // TẮT
                promptBtn.classList.remove('btn-warning');
                promptBtn.classList.add('btn-outline-warning');
                searchInput.placeholder = "Where do you want to go? (e.g., Hanoi, Pool...)";
                // Reset lại chiều cao nếu đang dở dang
                searchInput.value = searchInput.value.replace(/(\r\n|\n|\r)/gm, " "); // Xóa xuống dòng khi tắt
            }
        });

        // 2. Xử lý phím ENTER (MỚI THÊM VÀO)
        searchInput.addEventListener('keydown', function(event) {
            // Kiểm tra xem nút Enter có được bấm không
            if (event.key === 'Enter') {
                
                // Kiểm tra xem đang ở chế độ nào (dựa vào class search-expanded)
                const isExpanded = searchInput.classList.contains('search-expanded');

                if (!isExpanded) {
                    // TH1: Chế độ thường -> Bấm Enter là SEARCH
                    event.preventDefault(); // Chặn việc xuống dòng
                    searchForm.submit();    // Gửi form đi ngay lập tức
                } else {
                    // TH2: Chế độ Prompt -> Bấm Enter là XUỐNG DÒNG
                    // Không cần làm gì cả, đây là tính năng mặc định của Textarea
                    
                    // (Tùy chọn) Nếu muốn bấm Ctrl + Enter để Search thì thêm đoạn này:
                    if (event.ctrlKey) {
                         searchForm.submit();
                    }
                }
            }
        });
    }
});