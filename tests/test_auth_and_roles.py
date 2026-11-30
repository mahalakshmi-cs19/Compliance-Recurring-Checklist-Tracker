from flask import url_for

def test_unauthenticated_redirect(client):
    res = client.get('/dashboard')
    assert res.status_code == 302
    assert '/login' in res.location

def test_login_success_and_logout(client, test_users, auth_client):
    # Success
    res = auth_client('operator_test', 'pass123')
    assert res.status_code == 200
    assert b'Compliance Tasks Worklist' in res.data or b'Safety & Compliance Dashboard' in res.data

    # Logout
    logout_res = client.get('/logout', follow_redirects=True)
    assert logout_res.status_code == 200
    assert b'Sign In' in logout_res.data

def test_operator_cannot_access_admin_user_management(client, test_users, auth_client):
    auth_client('operator_test', 'pass123')
    res = client.get('/users', follow_redirects=True)
    # Should be blocked and redirected to dashboard with flash warning
    assert b'Administrator privileges required' in res.data

def test_admin_can_access_user_management(client, test_users, auth_client):
    auth_client('admin_test', 'pass123')
    res = client.get('/users')
    assert res.status_code == 200
    assert b'Team & User Management' in res.data

def test_auditor_access(client, test_users, auth_client):
    auth_client('auditor_test', 'pass123')
    
    # Auditor can view reports and audit logs
    audit_res = client.get('/audit')
    assert audit_res.status_code == 200
    assert b'Compliance Audit Trail' in audit_res.data

    reports_res = client.get('/reports')
    assert reports_res.status_code == 200
    assert b'Compliance & Audit Reports' in reports_res.data or b'Compliance &amp; Audit Reports' in reports_res.data

def test_forgot_password_invalid_user(client, test_users):
    res = client.post('/forgot-password', data={'identity': 'nonexistent_user'}, follow_redirects=True)
    assert res.status_code == 200
    assert b'No account found with that username or email address' in res.data

def test_forgot_password_and_otp_flow_success(client, app, test_users):
    from models.user import User

    # 1. Request OTP
    req_res = client.post('/forgot-password', data={'identity': 'operator_test'}, follow_redirects=True)
    assert req_res.status_code == 200
    assert b'Verify OTP' in req_res.data

    with app.app_context():
        user = User.query.get(test_users['operator_id'])
        assert user.reset_otp is not None
        otp_code = user.reset_otp

    # 2. Submit wrong OTP
    wrong_res = client.post('/verify-otp', data={
        'otp': '000000',
        'new_password': 'brandnewpassword123',
        'confirm_password': 'brandnewpassword123'
    }, follow_redirects=True)
    assert b'Invalid OTP code' in wrong_res.data

    # 3. Submit mismatched passwords
    mismatch_res = client.post('/verify-otp', data={
        'otp': otp_code,
        'new_password': 'brandnewpassword123',
        'confirm_password': 'differentpassword123'
    }, follow_redirects=True)
    assert b'Passwords do not match' in mismatch_res.data

    # 4. Submit correct OTP and matching passwords
    success_res = client.post('/verify-otp', data={
        'otp': otp_code,
        'new_password': 'brandnewpassword123',
        'confirm_password': 'brandnewpassword123'
    }, follow_redirects=True)
    assert success_res.status_code == 200
    assert b'Password changed successfully' in success_res.data

    # 5. Verify user can now log in with the new password
    login_res = client.post('/login', data={
        'username': 'operator_test',
        'password': 'brandnewpassword123'
    }, follow_redirects=True)
    assert login_res.status_code == 200
    assert b'Compliance Tasks Worklist' in login_res.data or b'Safety & Compliance Dashboard' in login_res.data

