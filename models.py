import os
import sqlite3
from functools import wraps
from flask import session, redirect, url_for

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, 'ns_transport.db')


def init_db():
    """Create tables if they do not exist."""
    upload_folder = os.path.join(BASE_DIR, 'static', 'uploads')
    os.makedirs(upload_folder, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Users
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
        """
    )

    # Companies
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            address TEXT,
            trn TEXT,
            vat_tax REAL,
            image_filename TEXT
        )
        """
    )

    # Invoices (header)
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            invoice_number TEXT NOT NULL,
            invoice_date TEXT NOT NULL,
            to_location TEXT NOT NULL,
            subtotal REAL NOT NULL,
            vat_percent REAL,
            vat_amount REAL,
            grand_total REAL NOT NULL,
            show_bank_details INTEGER DEFAULT 0,
            bank_name TEXT,
            bank_account_number TEXT,
            account_title TEXT,
            swift_code TEXT,
            created_at TEXT,
            FOREIGN KEY (company_id) REFERENCES companies (id)
        )
        """
    )

    # Invoice items (lines)
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS invoice_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            item_date TEXT NOT NULL,
            truck_no TEXT NOT NULL,
            description TEXT NOT NULL,
            line_invoice_number TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY (invoice_id) REFERENCES invoices (id) ON DELETE CASCADE
        )
        """
    )

    conn.commit()
    conn.close()


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def login_required(view):
    """Require user to be logged in."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_bp.login'))
        return view(*args, **kwargs)

    return wrapped_view


# ---------- User helpers ----------

def get_user_by_username(username: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_hash FROM users WHERE username = ?", (username,))
    user = cur.fetchone()
    conn.close()
    return user


# ---------- Company helpers ----------

def get_companies():
    conn = get_db_connection()
    companies = conn.execute("SELECT * FROM companies ORDER BY id DESC").fetchall()
    conn.close()
    return companies


def add_company(name, address, trn, vat_tax, image_filename):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO companies (name, address, trn, vat_tax, image_filename)
        VALUES (?, ?, ?, ?, ?)
        """,
        (name, address, trn, vat_tax, image_filename),
    )
    conn.commit()
    conn.close()


def get_company_by_id(company_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM companies WHERE id = ?", (company_id,))
    company = cur.fetchone()
    conn.close()
    return company


def update_company(company_id: int, name, address, trn, vat_tax, image_filename=None):
    conn = get_db_connection()
    cur = conn.cursor()

    if image_filename is not None:
        cur.execute(
            """
            UPDATE companies
            SET name = ?, address = ?, trn = ?, vat_tax = ?, image_filename = ?
            WHERE id = ?
            """,
            (name, address, trn, vat_tax, image_filename, company_id),
        )
    else:
        cur.execute(
            """
            UPDATE companies
            SET name = ?, address = ?, trn = ?, vat_tax = ?
            WHERE id = ?
            """,
            (name, address, trn, vat_tax, company_id),
        )

    conn.commit()
    conn.close()


# ---------- Invoice helpers ----------
# ---------- Invoice helpers ----------

def get_invoices():
    """Return list of invoices with joined company name."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT i.id,
               i.invoice_number,
               i.invoice_date,
               i.grand_total,
               c.name AS company_name
        FROM invoices i
        JOIN companies c ON i.company_id = c.id
        ORDER BY i.id DESC
        """
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_invoice_with_items(invoice_id: int):
    """Return invoice header + items."""
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT i.*, c.name AS company_name, c.address AS company_address,
               c.trn AS company_trn
        FROM invoices i
        JOIN companies c ON i.company_id = c.id
        WHERE i.id = ?
        """,
        (invoice_id,),
    )
    invoice = cur.fetchone()

    if not invoice:
        conn.close()
        return None, []

    cur.execute(
        """
        SELECT * FROM invoice_items
        WHERE invoice_id = ?
        ORDER BY id ASC
        """,
        (invoice_id,),
    )
    items = cur.fetchall()
    conn.close()
    return invoice, items


def add_invoice(
    company_id,
    invoice_number,
    invoice_date,
    to_location,
    subtotal,
    vat_percent,
    vat_amount,
    grand_total,
    show_bank_details,
    bank_name,
    bank_account_number,
    account_title,
    swift_code,
    items,
):
    """Create invoice and its line items.

    items = list of dicts:
        {item_date, truck_no, description, line_invoice_number, amount}
    """
    import datetime

    created_at = datetime.datetime.utcnow().isoformat()

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO invoices (
            company_id, invoice_number, invoice_date, to_location,
            subtotal, vat_percent, vat_amount, grand_total,
            show_bank_details, bank_name, bank_account_number,
            account_title, swift_code, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            company_id,
            invoice_number,
            invoice_date,
            to_location,
            subtotal,
            vat_percent,
            vat_amount,
            grand_total,
            1 if show_bank_details else 0,
            bank_name,
            bank_account_number,
            account_title,
            swift_code,
            created_at,
        ),
    )
    invoice_id = cur.lastrowid

    for item in items:
        cur.execute(
            """
            INSERT INTO invoice_items (
                invoice_id, item_date, truck_no, description,
                line_invoice_number, amount
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                invoice_id,
                item['item_date'],
                item['truck_no'],
                item['description'],
                item['line_invoice_number'],
                item['amount'],
            ),
        )

    conn.commit()
    conn.close()
    return invoice_id


def delete_invoice(invoice_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM invoice_items WHERE invoice_id = ?", (invoice_id,))
    cur.execute("DELETE FROM invoices WHERE id = ?", (invoice_id,))
    conn.commit()
    conn.close()
