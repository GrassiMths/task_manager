from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'sua_chave_secreta_aqui_altere_em_producao'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Modelos
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    tasks_created = db.relationship('Task', foreign_keys='Task.creator_id', backref='creator', lazy=True)
    tasks_assigned = db.relationship('Task', foreign_keys='Task.assigned_to_id', backref='assigned_user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='pendente')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    creator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    assigned_to_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Rotas
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        flash('Credenciais inválidas', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if password != confirm_password:
            flash('As senhas não coincidem', 'danger')
            return redirect(url_for('register'))
        
        if User.query.filter_by(username=username).first():
            flash('Nome de usuário já existe', 'danger')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email já cadastrado', 'danger')
            return redirect(url_for('register'))
        
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('Conta criada com sucesso! Faça login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Tarefas criadas pelo usuário
    created_tasks = Task.query.filter_by(creator_id=current_user.id).order_by(Task.created_at.desc()).all()
    
    # Tarefas atribuídas ao usuário
    assigned_tasks = Task.query.filter_by(assigned_to_id=current_user.id).order_by(Task.created_at.desc()).all()
    
    # Contagem por status
    status_counts = {
        'pendente': Task.query.filter_by(assigned_to_id=current_user.id, status='pendente').count(),
        'em_andamento': Task.query.filter_by(assigned_to_id=current_user.id, status='em_andamento').count(),
        'concluida': Task.query.filter_by(assigned_to_id=current_user.id, status='concluida').count()
    }
    
    return render_template('dashboard.html', 
                          created_tasks=created_tasks, 
                          assigned_tasks=assigned_tasks,
                          status_counts=status_counts)

@app.route('/tasks')
@login_required
def tasks():
    status_filter = request.args.get('status', 'all')
    
    if status_filter == 'all':
        tasks = Task.query.filter(
            (Task.creator_id == current_user.id) | (Task.assigned_to_id == current_user.id)
        ).order_by(Task.created_at.desc()).all()
    else:
        tasks = Task.query.filter(
            ((Task.creator_id == current_user.id) | (Task.assigned_to_id == current_user.id)) & 
            (Task.status == status_filter)
        ).order_by(Task.created_at.desc()).all()
    
    users = User.query.all()
    return render_template('tasks.html', tasks=tasks, users=users, status_filter=status_filter)

@app.route('/task/new', methods=['GET', 'POST'])
@login_required
def new_task():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        status = request.form['status']
        assigned_to_id = request.form.get('assigned_to')
        
        if not title:
            flash('Título é obrigatório', 'danger')
            return redirect(url_for('new_task'))
        
        task = Task(
            title=title, 
            description=description, 
            status=status,
            creator_id=current_user.id,
            assigned_to_id=assigned_to_id if assigned_to_id else None
        )
        
        db.session.add(task)
        db.session.commit()
        
        flash('Tarefa criada com sucesso!', 'success')
        return redirect(url_for('tasks'))
    
    users = User.query.all()
    return render_template('task_form.html', users=users, task=None)

@app.route('/task/<int:task_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_task(task_id):
    task = Task.query.get_or_404(task_id)
    
    # Verificar se o usuário tem permissão para editar
    if task.creator_id != current_user.id and task.assigned_to_id != current_user.id:
        flash('Você não tem permissão para editar esta tarefa', 'danger')
        return redirect(url_for('tasks'))
    
    if request.method == 'POST':
        task.title = request.form['title']
        task.description = request.form['description']
        task.status = request.form['status']
        assigned_to_id = request.form.get('assigned_to')
        task.assigned_to_id = assigned_to_id if assigned_to_id else None
        
        db.session.commit()
        
        flash('Tarefa atualizada com sucesso!', 'success')
        return redirect(url_for('tasks'))
    
    users = User.query.all()
    return render_template('task_form.html', task=task, users=users)

@app.route('/task/<int:task_id>/delete')
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    
    # Apenas o criador pode excluir
    if task.creator_id != current_user.id:
        flash('Você não tem permissão para excluir esta tarefa', 'danger')
        return redirect(url_for('tasks'))
    
    db.session.delete(task)
    db.session.commit()
    
    flash('Tarefa excluída com sucesso!', 'success')
    return redirect(url_for('tasks'))

@app.route('/task/<int:task_id>/update_status/<new_status>')
@login_required
def update_status(task_id, new_status):
    task = Task.query.get_or_404(task_id)
    
    # Verificar se o usuário tem permissão para editar
    if task.creator_id != current_user.id and task.assigned_to_id != current_user.id:
        flash('Você não tem permissão para editar esta tarefa', 'danger')
        return redirect(url_for('tasks'))
    
    if new_status in ['pendente', 'em_andamento', 'concluida']:
        task.status = new_status
        db.session.commit()
        flash('Status da tarefa atualizado com sucesso!', 'success')
    else:
        flash('Status inválido', 'danger')
    
    return redirect(url_for('tasks'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)