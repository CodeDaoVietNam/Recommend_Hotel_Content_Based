document.addEventListener('DOMContentLoaded', function() {
    
    // 1. Toggle Password Visibility
    const togglePassword = document.getElementById('togglePassword');
    const passwordInput = document.getElementById('password');
    const toggleIcon = document.getElementById('toggleIcon');

    // if (togglePassword && passwordInput) {
    //     togglePassword.addEventListener('click', function() {
    //         // Toggle the type attribute
    //         const type = passwordInput.getAttribute('type') === 'password' ? 'text' : 'password';
    //         passwordInput.setAttribute('type', type);
            
    //         // Toggle the eye icon
    //         if (type === 'text') {
    //             toggleIcon.classList.remove('bi-eye-slash');
    //             toggleIcon.classList.add('bi-eye');
    //         } else {
    //             toggleIcon.classList.remove('bi-eye');
    //             toggleIcon.classList.add('bi-eye-slash');
    //         }
    //     });
    // }

    // 2. Form Validation & Loading State
    const loginForm = document.getElementById('loginForm');
    const submitBtn = document.getElementById('submitBtn');
    const btnText = document.getElementById('btnText');
    const loadingSpinner = document.getElementById('loadingSpinner');

    if (loginForm) {
        loginForm.addEventListener('submit', function(event) {
            
            // Bootstrap validation check
            if (!loginForm.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            } else {
                // If valid, show loading state
                // Note: We don't preventDefault here so the form actually submits to Flask
                
                // Disable button to prevent double submit
                submitBtn.disabled = true;
                
                // Show spinner, hide text
                loadingSpinner.classList.remove('d-none');
                btnText.textContent = 'Signing In...';
            }

            // Add Bootstrap validation class to show UI feedback
            loginForm.classList.add('was-validated');
        });
    }

    // 3. Auto-remove flash messages after 5 seconds (Optional)
    const alerts = document.querySelectorAll('.alert');
    
    // Nếu có thông báo thì mới hẹn giờ
    if (alerts.length > 0) {
        setTimeout(() => {
            alerts.forEach(alert => {
                // Gọi Bootstrap để đóng bảng thông báo
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            });
        }, 5000); // 5000ms = 5 giây
    }
});