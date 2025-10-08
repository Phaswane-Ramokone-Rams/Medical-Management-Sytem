from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, TextAreaField, DateField, TimeField, DecimalField, BooleanField
from wtforms.validators import DataRequired, Length
from datetime import datetime, date
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY','devkey')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///rm_practiceos.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(40), nullable=False)

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(120), nullable=False)
    last_name = db.Column(db.String(120), nullable=False)
    id_number = db.Column(db.String(40))
    phone = db.Column(db.String(40))
    email = db.Column(db.String(120))
    consent = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.Time, nullable=False)
    doctor = db.Column(db.String(120), nullable=False)
    notes = db.Column(db.String(400))
    status = db.Column(db.String(20), default='booked')
    patient = db.relationship('Patient', backref='appointments')

class Invoice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    date = db.Column(db.Date, default=date.today, nullable=False)
    icd10 = db.Column(db.String(40))
    description = db.Column(db.String(400))
    amount = db.Column(db.Numeric(10,2), default=0)
    paid = db.Column(db.Numeric(10,2), default=0)
    patient = db.relationship('Patient', backref='invoices')

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoice.id'), nullable=False)
    date = db.Column(db.Date, default=date.today, nullable=False)
    method = db.Column(db.String(40))
    amount = db.Column(db.Numeric(10,2), nullable=False)
    invoice = db.relationship('Invoice', backref='payments')

class Lead(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(60))
    message = db.Column(db.String(1000))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])

class PatientForm(FlaskForm):
    first_name = StringField('First name', validators=[DataRequired(), Length(max=120)])
    last_name = StringField('Last name', validators=[DataRequired(), Length(max=120)])
    id_number = StringField('ID number', validators=[Length(max=40)])
    phone = StringField('Phone', validators=[Length(max=40)])
    email = StringField('Email', validators=[Length(max=120)])
    consent = BooleanField('POPIA consent obtained')

class AppointmentForm(FlaskForm):
    patient_id = SelectField('Patient', coerce=int, validators=[DataRequired()])
    date = DateField('Date', validators=[DataRequired()])
    time = TimeField('Time', validators=[DataRequired()])
    doctor = StringField('Doctor', validators=[DataRequired(), Length(max=120)])
    notes = TextAreaField('Notes', validators=[Length(max=400)])

class InvoiceForm(FlaskForm):
    patient_id = SelectField('Patient', coerce=int, validators=[DataRequired()])
    date = DateField('Date', validators=[DataRequired()])
    icd10 = StringField('ICD-10 (free text)')
    description = TextAreaField('Description')
    amount = DecimalField('Amount', places=2, rounding=None, validators=[DataRequired()])

class PaymentForm(FlaskForm):
    invoice_id = SelectField('Invoice', coerce=int, validators=[DataRequired()])
    date = DateField('Date', validators=[DataRequired()])
    method = SelectField('Method', choices=[('cash','Cash'),('card','Card'),('eft','EFT'),('medical_aid','Medical Aid')])
    amount = DecimalField('Amount', places=2, validators=[DataRequired()])

def current_user():
    if 'user_id' in session:
        return User.query.get(session['user_id'])
    return None

@app.context_processor
def inject_now():
    return dict(now=datetime.utcnow(), user=current_user())

@app.route('/home')
def public_home():
    return render_template('home.html')

@app.route('/practice-types')
def public_practice_types():
    types = [
        ("General Practitioners","Fast triage templates, repeat scripts, vitals tracking, recalls."),
        ("Specialists","Procedure-based billing, theatre lists, pre-auth notes, outcomes tracking."),
        ("Dental Health","Tooth-surface charting, treatment plans/estimates, lab work tracking."),
        ("Allied Health","Session packs, authorisation numbers, progress notes, reports."),
        ("Group Practices","Shared resources, rosters, central billing, branch-level reporting."),
        ("Labs & Radiology","Referrals intake, results attachments, modality/room scheduling."),
        ("Hospitals & Day Clinics","Ward/bed boards, theatre lists, consumables capture."),
        ("Medical Bureaux","High-volume e-claims, remittances, exception queues, client portals."),
    ]
    return render_template('practice_types.html', types=types)

@app.route('/features')
def public_features():
    features = {
        "Billing & Revenue":[
            "Optimised Billing (fee schedules, templates)",
            "E-Claims (switch-ready) & status tracking",
            "Electronic Remittance Advice (ERA) import",
            "Cashier & Payment Links (EFT/Card)",
            "Credit Control (aging, reminders)",
        ],
        "Scheduling & Operations":[
            "Diary (provider/room/day/week/month)",
            "Theatre Lists & block bookings",
            "Task Management & reminders",
            "Bed/Ward Management",
        ],
        "Patient Experience":[
            "Online Bookings, confirmations & waitlists",
            "Patient Portal (statements, payments, results)",
            "Recalls & Campaigns",
            "Smart Stickers (alerts/balances/docs due)",
        ],
        "Clinical & Documents":[
            "EMR & Paperless Notes (templates, attachments)",
            "Treatment Planning & Estimates",
            "Clinical Forms & e-Consent",
            "Document Manager (tags & retention)",
        ],
        "Reporting & Insights":[
            "Dashboard (revenue, claims, diaries)",
            "Automated Reports (email)",
            "Debtors Analytics & payer performance",
        ],
        "Security & Compliance":[
            "POPIA-aligned RBAC & audit trails",
            "MFA/SSO, encryption, backups & DR (SA regions)",
        ],
    }
    return render_template('features_public.html', features=features)

@app.route('/news')
def public_news():
    posts = [
        {"title":"Launching RM PracticeOS: Built for SA Practices","date":"2025-10-01","excerpt":"A fast, secure, POPIA-aligned platform that cuts admin and improves cash flow."},
        {"title":"From Paper to Portal: 5 Steps to Go Paperless in 30 Days","date":"2025-09-20","excerpt":"Simple changes to intake, e-consent, and statements that make a real difference."},
        {"title":"Understanding ERAs: Faster Allocation, Fewer Write-Offs","date":"2025-08-28","excerpt":"What ERAs are and how to automate them for better cash flow."},
    ]
    return render_template('news.html', posts=posts)

@app.route('/company')
def public_company():
    return render_template('company.html')

@app.route('/contact')
def public_contact():
    return render_template('contact.html')

@app.route('/demo', methods=['GET','POST'])
def demo_request():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        message = request.form.get('message')
        if name and email:
            lead = Lead(name=name, email=email, phone=phone, message=message)
            db.session.add(lead)
            db.session.commit()
            return render_template('demo_thanks.html', name=name, email=email)
        flash('Please provide your name and email.','warning')
        return redirect(url_for('public_contact'))
    return render_template('contact.html')

@app.route('/initdb')
def initdb():
    db.drop_all()
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        db.session.add_all([
            User(username='admin', password='admin123', role='admin'),
            User(username='doc1', password='doctor123', role='doctor'),
            User(username='recep', password='recep123', role='receptionist'),
            User(username='bill', password='bill123', role='billing'),
        ])
        db.session.commit()
    flash('Database initialized. Default users created.','success')
    return redirect(url_for('login'))

@app.route('/')
def root():
    return redirect(url_for('public_home'))

@app.route('/login', methods=['GET','POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.password == form.password.data:
            session['user_id'] = user.id
            flash('Welcome, {}!'.format(user.username),'success')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials','danger')
    return render_template('login.html', form=form)

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out','info')
    return redirect(url_for('login'))

def require_auth():
    if not current_user():
        return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if not current_user():
        return redirect(url_for('login'))
    today = date.today()
    appts_today = Appointment.query.filter_by(date=today).count()
    outstanding = db.session.query(db.func.sum(Invoice.amount - Invoice.paid)).scalar() or 0
    return render_template('dashboard.html', appts_today=appts_today, outstanding=outstanding)

@app.route('/patients')
def patients_list():
    if not current_user():
        return redirect(url_for('login'))
    q = request.args.get('q','')
    patients = Patient.query
    if q:
        like = f"%{q}%"
        patients = patients.filter(db.or_(Patient.first_name.ilike(like),
                                          Patient.last_name.ilike(like),
                                          Patient.phone.ilike(like)))
    patients = patients.order_by(Patient.created_at.desc()).all()
    return render_template('patients_list.html', patients=patients, q=q)

@app.route('/patients/new', methods=['GET','POST'])
def patient_new():
    if not current_user():
        return redirect(url_for('login'))
    user = current_user()
    if user.role not in ('admin','receptionist'):
        flash('Access denied for your role','danger')
        return redirect(url_for('dashboard'))
    form = PatientForm()
    if form.validate_on_submit():
        p = Patient(first_name=form.first_name.data, last_name=form.last_name.data,
                    id_number=form.id_number.data, phone=form.phone.data,
                    email=form.email.data, consent=form.consent.data)
        db.session.add(p)
        db.session.commit()
        flash('Patient created','success')
        return redirect(url_for('patients_list'))
    return render_template('patient_form.html', form=form)

@app.route('/appointments')
def appointments_list():
    if not current_user():
        return redirect(url_for('login'))
    day = request.args.get('day')
    doctor = request.args.get('doctor')
    appts = Appointment.query
    if day:
        appts = appts.filter_by(date=datetime.strptime(day,'%Y-%m-%d').date())
    if doctor:
        appts = appts.filter_by(doctor=doctor)
    appts = appts.order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    return render_template('appointments_list.html', appts=appts, day=day, doctor=doctor)

@app.route('/appointments/new', methods=['GET','POST'])
def appointment_new():
    if not current_user():
        return redirect(url_for('login'))
    user = current_user()
    if user.role not in ('admin','receptionist','doctor'):
        flash('Access denied for your role','danger')
        return redirect(url_for('dashboard'))
    form = AppointmentForm()
    form.patient_id.choices = [(p.id, f"{p.first_name} {p.last_name}") for p in Patient.query.order_by(Patient.first_name).all()]
    if form.validate_on_submit():
        a = Appointment(patient_id=form.patient_id.data, date=form.date.data, time=form.time.data,
                        doctor=form.doctor.data, notes=form.notes.data)
        db.session.add(a)
        db.session.commit()
        flash('Appointment booked','success')
        return redirect(url_for('appointments_list'))
    return render_template('appointment_form.html', form=form)

@app.route('/invoices')
def invoices_list():
    if not current_user():
        return redirect(url_for('login'))
    invs = Invoice.query.order_by(Invoice.date.desc()).all()
    return render_template('invoices_list.html', invs=invs)

@app.route('/invoices/new', methods=['GET','POST'])
def invoice_new():
    if not current_user():
        return redirect(url_for('login'))
    user = current_user()
    if user.role not in ('admin','billing'):
        flash('Access denied for your role','danger')
        return redirect(url_for('dashboard'))
    form = InvoiceForm()
    form.patient_id.choices = [(p.id, f"{p.first_name} {p.last_name}") for p in Patient.query.order_by(Patient.first_name).all()]
    if form.validate_on_submit():
        inv = Invoice(patient_id=form.patient_id.data, date=form.date.data,
                      icd10=form.icd10.data, description=form.description.data,
                      amount=form.amount.data, paid=0)
        db.session.add(inv)
        db.session.commit()
        flash('Invoice created','success')
        return redirect(url_for('invoices_list'))
    return render_template('invoice_form.html', form=form)

@app.route('/payments')
def payments_list():
    if not current_user():
        return redirect(url_for('login'))
    pays = Payment.query.order_by(Payment.date.desc()).all()
    return render_template('payments_list.html', pays=pays)

@app.route('/payments/new', methods=['GET','POST'])
def payment_new():
    if not current_user():
        return redirect(url_for('login'))
    user = current_user()
    if user.role not in ('admin','billing'):
        flash('Access denied for your role','danger')
        return redirect(url_for('dashboard'))
    form = PaymentForm()
    form.invoice_id.choices = [(i.id, f"Invoice #{i.id} - {i.patient.first_name} {i.patient.last_name}") for i in Invoice.query.order_by(Invoice.id.desc()).all()]
    if form.validate_on_submit():
        pay = Payment(invoice_id=form.invoice_id.data, date=form.date.data,
                      method=form.method.data, amount=form.amount.data)
        inv = Invoice.query.get(form.invoice_id.data)
        inv.paid = (inv.paid or 0) + form.amount.data
        db.session.add(pay)
        db.session.commit()
        flash('Payment recorded','success')
        return redirect(url_for('payments_list'))
    return render_template('payment_form.html', form=form)

@app.route('/reports')
def reports():
    if not current_user():
        return redirect(url_for('login'))
    today = date.today()
    appts_today = Appointment.query.filter_by(date=today).count()
    outstanding = db.session.query(db.func.sum(Invoice.amount - Invoice.paid)).scalar() or 0
    return render_template('reports.html', appts_today=appts_today, outstanding=outstanding)

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
