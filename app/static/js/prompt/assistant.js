document.addEventListener('DOMContentLoaded', function() {
    const promptModal = new bootstrap.Modal(document.getElementById('promptModal'));
    const promptInput = document.getElementById('promptInput');
    const submitPromptBtn = document.getElementById('submitPromptBtn');

    submitPromptBtn.addEventListener('click', async () => {
        const text = promptInput.value.trim();
        if (!text) return;

        // Show loading state
        submitPromptBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Analyzing...';
        
        try {
            const response = await fetch('/api/v1/prompt/process', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    // 'X-CSRFToken': csrf_token // Nếu dùng Flask-WTF
                },
                body: JSON.stringify({ prompt: text })
            });

            const data = await response.json();

            if (data.success) {
                // Redirect user to search page with parsed filters
                const params = new URLSearchParams(data.interpreted_filters);
                window.location.href = `/search?${params.toString()}`;
            } else {
                alert("Xin lỗi, tôi chưa hiểu ý định của bạn.");
            }
        } catch (error) {
            console.error('Error:', error);
            alert("Có lỗi xảy ra khi xử lý prompt.");
        } finally {
            submitPromptBtn.textContent = 'Tìm kiếm ngay';
            promptModal.hide();
        }
    });
});