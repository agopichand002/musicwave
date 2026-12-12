from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
@main_bp.route('/index.html')
def index():
    return render_template('index.html')


@main_bp.route('/login')
@main_bp.route('/login.html')
def login_page():
    return render_template('login.html')


@main_bp.route('/signup')
@main_bp.route('/signup.html')
def signup_page():
    return render_template('signup.html')


@main_bp.route('/profile')
@main_bp.route('/profile.html')
def profile_page():
    return render_template('profile.html')


@main_bp.route('/admin')
@main_bp.route('/admin.html')
@login_required
def admin_page():
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    return render_template('admin.html')
