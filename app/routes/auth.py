from flask import Blueprint, render_template, redirect, url_for, flash, request,current_app
from itsdangerous import URLSafeTimedSerializer
from flask_login import login_user, logout_user, login_required
from app.models.user import User
from app import db 
from werkzeug.security import generate_password_hash

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        # [MỚI] Lấy giá trị ô checkbox. 
        # Nếu có tích -> trả về True, không tích -> False
        remember = True if request.form.get('remember') else False

        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            # [MỚI] Truyền tham số remember vào hàm login_user
            login_user(user, remember=remember) 
            
            # (Đoạn code xử lý next_page nãy mình gửi bạn chèn vào đây)
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            else:
                return redirect(url_for('dashboard.index'))
                
        flash('Invalid email or password', 'danger')
        
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # 1. Lấy dữ liệu từ form
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password') 

        # kiểm tra mật khẩu đã khớp hay chưa 
        if password != confirm_password:
            flash('Mật khẩu xác nhận không khớp. Vui lòng nhập lại.', 'danger')
            # Quan trọng: Trả lại trang register để họ nhập lại
            return redirect(url_for('auth.register'))
        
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


# --- 1. HÀM QUÊN MẬT KHẨU (Nhập Email) ---
@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        
        if user:
            # A. Tạo Token an toàn
            # Lấy SECRET_KEY từ config để làm chìa khóa mã hóa
            s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
            # Tạo token chứa email của user, có thêm 'salt' để bảo mật
            token = s.dumps(email, salt='email-confirm')

            # B. Tạo đường dẫn Reset (Link này sẽ gửi qua email)
            # _external=True để tạo link đầy đủ (http://localhost:5000/...)
            link = url_for('auth.reset_password', token=token, _external=True)

            # C. Gửi Email (Ở đây mình in ra màn hình đen console để bạn test)
            print('====================================================')
            print(f'LINK RESET PASSWORD CHO {email}: {link}')
            print('====================================================')
            
            # D. Thông báo giả vờ là đã gửi
            flash('Link khôi phục mật khẩu đã được gửi vào email của bạn (Check Terminal đi).', 'info')
            return redirect(url_for('auth.login'))
        else:
            # Để bảo mật, dù email không tồn tại ta cũng báo là đã gửi
            # để hacker không dò được email nào có trong hệ thống
            flash('Link khôi phục mật khẩu đã được gửi vào email của bạn.', 'info')
            return redirect(url_for('auth.login'))

    return render_template('auth/forgot_password.html')


# --- 2. HÀM ĐẶT LẠI MẬT KHẨU (Nhập Password mới) ---
@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    # A. Giải mã Token để lấy lại Email
    try:
        s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
        # Token chỉ sống trong 300 giây (5 phút)
        email = s.loads(token, salt='email-confirm', max_age=300)
    except Exception:
        flash('Link đổi mật khẩu không hợp lệ hoặc đã hết hạn!', 'danger')
        return redirect(url_for('auth.forgot_password'))

    # B. Xử lý form nhập mật khẩu mới
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password:
            flash('Mật khẩu xác nhận không khớp.', 'danger')
            return redirect(url_for('auth.reset_password', token=token))
        
        # C. Tìm user và cập nhật mật khẩu
        user = User.query.filter_by(email=email).first()
        if user:
            # Lưu ý: Nên mã hóa mật khẩu trước khi lưu
            # user.password_hash = generate_password_hash(password) 
            user.password_hash = password # (Dùng tạm cách cũ của bạn)
            
            db.session.commit()
            flash('Mật khẩu của bạn đã được cập nhật!', 'success')
            return redirect(url_for('auth.login'))

    return render_template('auth/reset_password.html', token=token)