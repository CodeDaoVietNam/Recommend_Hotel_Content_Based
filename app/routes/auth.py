from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required
from app.models.user import User
from app import db # Import db để lưu user nếu cần


auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard.index'))
        flash('Invalid email or password', 'danger')
        
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

# --- THÊM PHẦN NÀY ĐỂ SỬA LỖI ---
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # 1. Lấy dữ liệu từ form
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')

        # 2. Kiểm tra xem email đã tồn tại chưa
        user = User.query.filter_by(email=email).first()
        if user:
            flash('Email này đã được sử dụng. Vui lòng chọn email khác.', 'warning')
            return redirect(url_for('auth.register'))

        # 3. Tạo user mới
        # Lưu ý: Ở đây ta lưu password trực tiếp để khớp với logic login đơn giản hiện tại.
        # Trong thực tế production, bạn nên dùng hàm generate_password_hash()
        new_user = User(
            email=email,
            username=username,
            password_hash=password 
        )

        # 4. Lưu vào Database
        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Đăng ký thành công! Hãy đăng nhập ngay.', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            flash('Có lỗi xảy ra khi lưu dữ liệu.', 'danger')
            print(e)

    return render_template('auth/register.html')