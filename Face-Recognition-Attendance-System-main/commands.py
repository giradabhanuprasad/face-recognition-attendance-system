import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash  # Added for password hashing
from extensions import db
from models.user import User  # Assuming this is your Employee model
from models.attendance import Attendance  # Added explicit import
from flask_migrate import Migrate, upgrade
from datetime import datetime, timedelta

def init_app(app):
    """Register CLI commands with the Flask application."""
    app.cli.add_command(init_db_command)
    app.cli.add_command(create_admin_command)
    app.cli.add_command(reset_db_command)
    app.cli.add_command(create_test_data_command)

@click.command('init-db')
@with_appcontext
def init_db_command():
    """Initialize the database by creating all tables."""
    try:
        click.echo('Initializing database...')
        db.create_all()
        click.echo('Database initialized successfully.')
    except Exception as e:
        click.echo(f'Error initializing database: {str(e)}')
        raise

@click.command('create-admin')
@click.option('--name', envvar='ADMIN_NAME', help='Admin full name')
@click.option('--email', envvar='ADMIN_EMAIL', help='Admin email address')
@click.option('--password', envvar='ADMIN_PASSWORD', help='Admin password')
@click.option('--update-if-exists', is_flag=True, default=False, help='If user exists, update password and name')
@with_appcontext
def create_admin_command(name: str | None, email: str | None, password: str | None, update_if_exists: bool):
    """Create an admin user. Supports non-interactive flags or env vars.

    Flags or env vars: ADMIN_NAME, ADMIN_EMAIL, ADMIN_PASSWORD
    """
    try:
        # Fallback to interactive prompts only for missing fields
        if not name:
            name = click.prompt('Enter admin name')
        if not email:
            email = click.prompt('Enter admin email')
        if not password:
            password = click.prompt('Enter admin password', hide_input=True, confirmation_prompt=True)

        existing = User.query.filter_by(email=email).first()
        if existing:
            if not update_if_exists:
                click.echo('User with this email already exists. Use --update-if-exists to update.')
                return
            existing.name = name or existing.name
            existing.is_admin = True
            existing.role = 'admin'
            existing.set_password(password)
            db.session.commit()
            click.echo('Existing admin user updated successfully.')
            return

        user = User(
            name=name,
            email=email,
            is_admin=True,
            role='admin'
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo('Admin user created successfully.')
    except Exception as e:
        db.session.rollback()
        click.echo(f'Error creating admin user: {str(e)}')

@click.command('reset-db')
@with_appcontext
def reset_db_command():
    """Reset the database by dropping all tables and recreating them."""
    if click.confirm('This will delete all data. Are you sure?'):
        try:
            click.echo('Dropping all tables...')
            db.drop_all()
            click.echo('Creating tables...')
            db.create_all()
            click.echo('Database reset successfully.')
        except Exception as e:
            click.echo(f'Error resetting database: {str(e)}')
            raise

