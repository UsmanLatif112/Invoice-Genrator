# invoice.py
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
)
from models import (
    login_required,
    get_company_by_id,
    add_invoice,
    get_invoice_with_items,
    delete_invoice,
    get_companies,
)

invoice_bp = Blueprint('invoice_bp', __name__)


@invoice_bp.route('/invoice/new', methods=['GET'])
@login_required
def new_invoice():
    """Show the invoice generation form on its own page."""
    companies = get_companies()
    return render_template('invoice_form.html', companies=companies)


@invoice_bp.route('/invoice/create', methods=['POST'])
@login_required
def create_invoice():
    import datetime

    company_id = request.form.get('company_id')
    to_company_name = request.form.get('to_company_name', '').strip()
    to_address = request.form.get('to_address', '').strip()
    to_phone = request.form.get('to_phone', '').strip()
    invoice_date = request.form.get('invoice_date', '').strip()

    # Updated required fields: company + all 3 "to" fields + date
    if not company_id or not to_company_name or not to_address or not to_phone or not invoice_date:
        flash('Company, To Company Name, To Address, To Phone and Invoice Date are required.', 'danger')
        return redirect(url_for('invoice_bp.new_invoice'))

    company = get_company_by_id(int(company_id))
    if not company:
        flash('Selected company not found.', 'danger')
        return redirect(url_for('invoice_bp.new_invoice'))

    # Dynamic line items
    item_dates = request.form.getlist('item_date[]')
    truck_nos = request.form.getlist('truck_no[]')
    descriptions = request.form.getlist('description[]')
    line_invoice_numbers = request.form.getlist('line_invoice_number[]')
    amounts = request.form.getlist('amount[]')

    items = []
    subtotal = 0.0

    for i in range(len(item_dates)):
        d = item_dates[i].strip()
        t = truck_nos[i].strip()
        desc = descriptions[i].strip()
        inv_no_line = line_invoice_numbers[i].strip()
        amt_str = amounts[i].strip()

        # Skip completely empty rows
        if not (d or t or desc or inv_no_line or amt_str):
            continue

        if not (d and t and desc and inv_no_line and amt_str):
            flash('All invoice line fields are required.', 'danger')
            return redirect(url_for('invoice_bp.new_invoice'))

        try:
            amt = float(amt_str)
        except ValueError:
            flash('Amount must be a valid number.', 'danger')
            return redirect(url_for('invoice_bp.new_invoice'))

        items.append(
            {
                'item_date': d,
                'truck_no': t,
                'description': desc,
                'line_invoice_number': inv_no_line,
                'amount': amt,
            }
        )
        subtotal += amt

    if not items:
        flash('Please add at least one invoice line.', 'danger')
        return redirect(url_for('invoice_bp.new_invoice'))

    vat_percent = company['vat_tax'] if company['vat_tax'] is not None else 0.0
    vat_amount = subtotal * (vat_percent / 100.0)
    grand_total = subtotal + vat_amount

    # Bank detail checkbox
    show_bank_details = request.form.get('show_bank_details') == 'on'
    bank_name = request.form.get('bank_name', '').strip() if show_bank_details else None
    bank_account_number = (
        request.form.get('bank_account_number', '').strip() if show_bank_details else None
    )
    account_title = request.form.get('account_title', '').strip() if show_bank_details else None
    swift_code = request.form.get('swift_code', '').strip() if show_bank_details else None

    # Auto-generate invoice number (e.g. INV-20260314-153045)
    now = datetime.datetime.utcnow()
    invoice_number = now.strftime("INV-%Y%m%d-%H%M%S")

    # For now we'll store the "to" info in to_location as a combined string
    to_location = f"{to_company_name} | {to_address} | {to_phone}"

    invoice_id = add_invoice(
        company_id=int(company_id),
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        to_location=to_location,
        subtotal=subtotal,
        vat_percent=vat_percent,
        vat_amount=vat_amount,
        grand_total=grand_total,
        show_bank_details=show_bank_details,
        bank_name=bank_name,
        bank_account_number=bank_account_number,
        account_title=account_title,
        swift_code=swift_code,
        items=items,
    )

    flash('Invoice created successfully.', 'success')
    return redirect(url_for('companies_bp.dashboard', tab='invoice'))


@invoice_bp.route('/invoice/<int:invoice_id>')
@login_required
def view_invoice(invoice_id):
    invoice, items = get_invoice_with_items(invoice_id)
    if not invoice:
        flash('Invoice not found.', 'danger')
        return redirect(url_for('companies_bp.dashboard', tab='invoice'))
    return render_template('invoice.html', invoice=invoice, items=items)


@invoice_bp.route('/invoice/<int:invoice_id>/delete', methods=['POST'])
@login_required
def delete_invoice_view(invoice_id):
    delete_invoice(invoice_id)
    flash('Invoice deleted successfully.', 'success')
    return redirect(url_for('companies_bp.dashboard', tab='invoice'))
