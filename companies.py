import os
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app,
    session,
)
from werkzeug.utils import secure_filename
from models import (
    login_required,
    get_companies,
    add_company,
    get_company_by_id,
    update_company,
    get_invoices,
)

companies_bp = Blueprint('companies_bp', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@companies_bp.route('/dashboard')
@login_required
def dashboard():
    tab = request.args.get('tab', 'companies')
    companies = get_companies()
    invoices = get_invoices() if tab == 'invoice' else []
    return render_template('dashboard.html', tab=tab, companies=companies, invoices=invoices)


@companies_bp.route('/add_company', methods=['POST'])
@login_required
def add_company_route():
    name = request.form.get('company_name', '').strip()
    address = request.form.get('address', '').strip()
    trn = request.form.get('trn', '').strip()
    vat_tax = request.form.get('vat_tax', '').strip()
    image_file = request.files.get('image')

    if not name or not address or not trn or not vat_tax or not image_file or image_file.filename == '':
        flash('All fields are required, including logo image.', 'danger')
        return redirect(url_for('companies_bp.dashboard', tab='companies'))

    if not allowed_file(image_file.filename):
        flash('Logo must be a JPEG or PNG image.', 'danger')
        return redirect(url_for('companies_bp.dashboard', tab='companies'))

    try:
        vat_value = float(vat_tax)
    except ValueError:
        flash('VAT Tax must be a valid number.', 'danger')
        return redirect(url_for('companies_bp.dashboard', tab='companies'))

    filename = secure_filename(image_file.filename)
    upload_folder = current_app.config.get('UPLOAD_FOLDER')
    os.makedirs(upload_folder, exist_ok=True)
    save_path = os.path.join(upload_folder, filename)
    image_file.save(save_path)

    add_company(name=name, address=address, trn=trn, vat_tax=vat_value, image_filename=filename)

    flash('Company added successfully', 'success')
    return redirect(url_for('companies_bp.dashboard', tab='companies'))


@companies_bp.route('/edit_company/<int:company_id>', methods=['POST'])
@login_required
def edit_company_route(company_id):
    company = get_company_by_id(company_id)
    if not company:
        flash('Company not found.', 'danger')
        return redirect(url_for('companies_bp.dashboard', tab='companies'))

    name = request.form.get('company_name', '').strip()
    address = request.form.get('address', '').strip()
    trn = request.form.get('trn', '').strip()
    vat_tax = request.form.get('vat_tax', '').strip()
    image_file = request.files.get('image')

    if not name or not address or not trn or not vat_tax:
        flash('All fields are required.', 'danger')
        return redirect(url_for('companies_bp.dashboard', tab='companies'))

    try:
        vat_value = float(vat_tax)
    except ValueError:
        flash('VAT Tax must be a valid number.', 'danger')
        return redirect(url_for('companies_bp.dashboard', tab='companies'))

    new_image_filename = None

    if image_file and image_file.filename != '':
        if not allowed_file(image_file.filename):
            flash('Logo must be a JPEG or PNG image.', 'danger')
            return redirect(url_for('companies_bp.dashboard', tab='companies'))

        filename = secure_filename(image_file.filename)
        upload_folder = current_app.config.get('UPLOAD_FOLDER')
        os.makedirs(upload_folder, exist_ok=True)
        save_path = os.path.join(upload_folder, filename)
        image_file.save(save_path)
        new_image_filename = filename

    update_company(
        company_id=company_id,
        name=name,
        address=address,
        trn=trn,
        vat_tax=vat_value,
        image_filename=new_image_filename,
    )

    flash('Company updated successfully', 'success')
    return redirect(url_for('companies_bp.dashboard', tab='companies'))
