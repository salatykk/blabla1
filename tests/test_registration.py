import pytest
import sqlite3
import os
from unittest.mock import patch, MagicMock
from registration.registration import create_db, add_user, authenticate_user, display_users, user_choice, main, DB_NAME


@pytest.fixture
def setup_database(tmp_path, monkeypatch):
    db_path = str(tmp_path / 'test_users.db')
    monkeypatch.setattr('registration.registration.DB_NAME', db_path)
    create_db()
    yield db_path


@pytest.fixture
def connection(setup_database):
    conn = sqlite3.connect(setup_database)
    yield conn
    conn.close()


def test_create_db(setup_database, connection):
    cursor = connection.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users';")
    table_exists = cursor.fetchone()
    assert table_exists, "Таблица 'users' должна существовать в базе данных."


def test_add_new_user(setup_database):
    result = add_user('testuser', 'testuser@example.com', 'password123')
    assert result is True, "Функция add_user должна возвращать True при успешном добавлении."


def test_add_duplicate_user(setup_database):
    add_user('testuser', 'testuser@example.com', 'password123')
    result = add_user('testuser', 'another@example.com', 'pass456')
    assert result is False, "Функция add_user должна возвращать False при добавлении дубликата."


def test_add_user_stored_correctly(setup_database, connection):
    add_user('alice', 'alice@example.com', 'secret')
    cursor = connection.cursor()
    cursor.execute("SELECT username, email, password FROM users WHERE username='alice';")
    user = cursor.fetchone()
    assert user is not None
    assert user[0] == 'alice'
    assert user[1] == 'alice@example.com'
    assert user[2] == 'secret'


def test_add_multiple_users(setup_database):
    assert add_user('user1', 'u1@example.com', 'pass1') is True
    assert add_user('user2', 'u2@example.com', 'pass2') is True
    assert add_user('user3', 'u3@example.com', 'pass3') is True


def test_authenticate_success(setup_database):
    add_user('authuser', 'auth@example.com', 'mypassword')
    result = authenticate_user('authuser', 'mypassword')
    assert result is True, "Аутентификация должна проходить для корректных данных."


def test_authenticate_wrong_password(setup_database):
    add_user('authuser', 'auth@example.com', 'mypassword')
    result = authenticate_user('authuser', 'wrongpassword')
    assert result is False, "Аутентификация должна не проходить при неверном пароле."


def test_authenticate_nonexistent_user(setup_database):
    result = authenticate_user('nobody', 'nopassword')
    assert result is False, "Аутентификация должна не проходить для несуществующего пользователя."


def test_authenticate_empty_credentials(setup_database):
    add_user('', '', '')
    result = authenticate_user('', '')
    assert result is True


def test_authenticate_username_only(setup_database):
    add_user('bob', 'bob@example.com', 'bobpass')
    result = authenticate_user('bob', 'wrong')
    assert result is False


def test_display_users(setup_database, capsys):
    add_user('charlie', 'charlie@example.com', 'charliepass')
    add_user('dave', 'dave@example.com', 'davepass')
    display_users()
    captured = capsys.readouterr()
    assert 'charlie' in captured.out
    assert 'charlie@example.com' in captured.out
    assert 'dave' in captured.out
    assert 'dave@example.com' in captured.out


def test_display_users_empty_database(setup_database, capsys):
    display_users()
    captured = capsys.readouterr()
    assert captured.out == ''


def test_display_users_does_not_show_password(setup_database, capsys):
    add_user('eve', 'eve@example.com', 'secretpassword')
    display_users()
    captured = capsys.readouterr()
    assert 'secretpassword' not in captured.out


@patch('builtins.input', return_value='1')
def test_user_choice_auth(mock_input):
    result = user_choice()
    assert result == '1'


@patch('builtins.input', return_value='2')
def test_user_choice_register(mock_input):
    result = user_choice()
    assert result == '2'


@patch('builtins.input', side_effect=['2', 'newuser', 'new@example.com', 'newpass'])
@patch('builtins.print')
def test_main_register(mock_print, mock_input, setup_database):
    main()
    assert authenticate_user('newuser', 'newpass') is True


@patch('builtins.input', side_effect=['1', 'existinguser', 'existingpass'])
@patch('builtins.print')
def test_main_authenticate_success(mock_print, mock_input, setup_database):
    add_user('existinguser', 'existing@example.com', 'existingpass')
    main()
    mock_print.assert_any_call("Авторизация успешна.")


@patch('builtins.input', side_effect=['1', 'existinguser', 'wrongpass'])
@patch('builtins.print')
def test_main_authenticate_fail(mock_print, mock_input, setup_database):
    add_user('existinguser', 'existing@example.com', 'existingpass')
    main()
    mock_print.assert_any_call("Неверный логин или пароль.")


@patch('builtins.input', side_effect=['3'])
@patch('builtins.print')
def test_main_invalid_choice(mock_print, mock_input, setup_database):
    main()
    mock_print.assert_any_call("Неверный ввод. Пожалуйста, введите 1 для авторизации или 2 для регистрации.")


def test_add_user_special_characters(setup_database):
    result = add_user('user!@#$', 'user@test.com', 'p@$$w0rd!')
    assert result is True


def test_add_user_long_values(setup_database):
    long_str = 'a' * 500
    result = add_user(long_str, f'{long_str}@test.com', long_str)
    assert result is True


def test_authenticate_after_multiple_registrations(setup_database):
    add_user('u1', 'u1@test.com', 'pass1')
    add_user('u2', 'u2@test.com', 'pass2')
    add_user('u3', 'u3@test.com', 'pass3')
    assert authenticate_user('u1', 'pass1') is True
    assert authenticate_user('u2', 'pass2') is True
    assert authenticate_user('u3', 'pass3') is True
    assert authenticate_user('u1', 'pass2') is False


def test_db_table_schema(setup_database, connection):
    cursor = connection.cursor()
    cursor.execute("PRAGMA table_info(users);")
    columns = {row[1] for row in cursor.fetchall()}
    assert 'username' in columns
    assert 'email' in columns
    assert 'password' in columns
