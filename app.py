from flask import Flask, render_template, request, redirect, url_for, flash
from database import db
from models import Cliente, Quadra, Agendamento, Fatura, NotaCredito
from datetime import datetime, date, timedelta
from sqlalchemy import func
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from utils.pdf import gerar_nota_credito
from models import Produto, Fornecedor
from models import Produto
from models import Produto
from database import db
from models import Fornecedor
from database import db
from models import Produto, Fornecedor, NotaFiscal, ItemNotaFiscal
from flask import Flask, render_template, request, redirect, url_for, flash
from database import db

# IMPORTA OS MODELS 🔥
from models import (
    Cliente,
    Quadra,
    Agendamento,
    Fatura,
    Produto,
    Fornecedor,
    NotaFiscal,
    ItemNotaFiscal,
    Comanda,
    ItemComanda
)

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///quadras.db'
app.config['SECRET_KEY'] = '123'

# inicializa o banco
db.init_app(app)

# cria as tabelas
with app.app_context():
    db.create_all()

# ======================
# DASHBOARD
# ======================
from datetime import date, timedelta
from sqlalchemy import func

@app.route('/')
def dashboard():
    hoje = date.today()

    # ======================
    # CONTADORES
    # ======================
    total_clientes = Cliente.query.count()
    total_quadras = Quadra.query.count()
    total_agendamentos = Agendamento.query.count()

    # ======================
    # AGENDAMENTOS DE HOJE
    # ======================
    agendamentos_hoje = Agendamento.query.filter(
        Agendamento.data == hoje
    ).order_by(Agendamento.hora).all()

    # ======================
    # PRÓXIMO AGENDAMENTO
    # ======================
    proximo = Agendamento.query.filter(
        Agendamento.data >= hoje
    ).order_by(
        Agendamento.data,
        Agendamento.hora
    ).first()

    # ======================
    # FATURAMENTO DE HOJE
    # ======================
    faturamento_hoje = db.session.query(
        func.sum(Fatura.valor)
    ).filter(
        Fatura.data == hoje,
        Fatura.status == 'pago'
    ).scalar() or 0

    # ======================
    # FATURAMENTO DO MÊS
    # ======================
    inicio_mes = hoje.replace(day=1)

    faturamento_mes = db.session.query(
        func.sum(Fatura.valor)
    ).filter(
        Fatura.data >= inicio_mes,
        Fatura.status == 'pago'
    ).scalar() or 0

    # ======================
    # GRÁFICO ÚLTIMOS 7 DIAS
    # ======================
    dias = []
    valores = []

    for i in range(6, -1, -1):
        dia = hoje - timedelta(days=i)

        total_dia = db.session.query(
            func.sum(Fatura.valor)
        ).filter(
            Fatura.data == dia,
            Fatura.status == 'pago'
        ).scalar() or 0

        dias.append(dia.strftime('%d/%m'))
        valores.append(total_dia)

    return render_template(
        'dashboard.html',
        clientes=total_clientes,
        quadras=total_quadras,
        agendamentos=total_agendamentos,
        agendamentos_hoje=agendamentos_hoje,
        proximo=proximo,
        faturamento_hoje=faturamento_hoje,
        faturamento_mes=faturamento_mes,
        dias=dias,
        valores=valores
    )

# ======================
# CLIENTES
# ======================
from datetime import date
from sqlalchemy import func

from flask import request, render_template, redirect, url_for, flash
from datetime import date
from sqlalchemy import func

# =====================================================
# LISTAR + CRIAR + EDITAR CLIENTES
# =====================================================
@app.route('/clientes', methods=['GET', 'POST'])
def clientes():

    # ======================
    # CRIAR OU EDITAR
    # ======================
    if request.method == 'POST':

        cliente_id = request.form.get('cliente_id')

        if cliente_id:
            # 🔄 EDITAR CLIENTE EXISTENTE
            cliente = Cliente.query.get_or_404(cliente_id)
        else:
            # ➕ CADASTRAR CLIENTE NOVO
            cliente = Cliente()

        cliente.nome = request.form['nome']
        cliente.telefone = request.form['telefone']
        cliente.observacoes = request.form.get('obs')

        # 🔒 BLOQUEIO
        cliente.bloqueado = bool(int(request.form.get('bloqueado', 0)))

        # 🔥 CRÉDITO
        cliente.credito_ativo = bool(int(request.form.get('credito_ativo', 0)))
        cliente.limite_credito = float(request.form.get('limite_credito') or 0)
        cliente.dia_pagamento = int(request.form.get('dia_pagamento') or 0)

        db.session.add(cliente)
        db.session.commit()

        flash('Cliente salvo com sucesso ✅')
        return redirect(url_for('clientes'))

    # ======================
    # LISTAGEM
    # ======================
    hoje = date.today()
    clientes_db = Cliente.query.all()
    dados = []

    for c in clientes_db:

        total_jogos = Agendamento.query.filter_by(
            cliente_id=c.id
        ).count()

        total_gasto = db.session.query(
            func.sum(Fatura.valor)
        ).join(Agendamento).filter(
            Agendamento.cliente_id == c.id
        ).scalar() or 0

        ultimo = Agendamento.query.filter_by(
            cliente_id=c.id
        ).order_by(
            Agendamento.data.desc(),
            Agendamento.hora.desc()
        ).first()

        status = 'inativo'
        if ultimo:
            dias = (hoje - ultimo.data).days
            if dias <= 7:
                status = 'ativo'
            elif dias <= 30:
                status = 'ocasional'

        dados.append({
            'cliente': c,
            'total_jogos': total_jogos,
            'total_gasto': total_gasto,
            'ultimo': ultimo,
            'status': status
        })

    return render_template(
        'clientes.html',
        dados=dados,
        total_clientes=len(clientes_db)
    )


# =====================================================
# BUSCAR CLIENTE (USADO NO BOTÃO ✏️ EDITAR)
# =====================================================
@app.route('/clientes/<int:id>', methods=['GET'])
def get_cliente(id):
    c = Cliente.query.get_or_404(id)

    return {
        'id': c.id,
        'nome': c.nome,
        'telefone': c.telefone,
        'obs': c.observacoes,
        'bloqueado': c.bloqueado,
        'credito_ativo': c.credito_ativo,
        'limite_credito': c.limite_credito,
        'dia_pagamento': c.dia_pagamento
    }

# ======================
# QUADRAS
# ======================
@app.route('/quadras', methods=['GET', 'POST'])
def quadras():
    if request.method == 'POST':
        quadra = Quadra(
            nome=request.form['nome'],
            tipo=request.form['tipo'],
            valor_hora=float(request.form['valor']),
            status='ativa'
        )
        db.session.add(quadra)
        db.session.commit()
        return redirect(url_for('quadras'))

    quadras_lista = Quadra.query.all()
    dados = []

    for q in quadras_lista:
        total_usos = Agendamento.query.filter_by(quadra_id=q.id).count()
        faturamento = db.session.query(
            func.sum(Fatura.valor)
        ).join(Agendamento).filter(
            Agendamento.quadra_id == q.id
        ).scalar() or 0

        dados.append({
            'quadra': q,
            'usos': total_usos,
            'faturamento': faturamento
        })

    return render_template('quadras.html', dados=dados)

@app.route('/quadras/status/<int:id>')
def status_quadra(id):
    quadra = Quadra.query.get_or_404(id)
    quadra.status = 'inativa' if quadra.status == 'ativa' else 'ativa'
    db.session.commit()
    return redirect(url_for('quadras'))

# ======================
# AGENDAR
# ======================
from datetime import date, datetime
from flask import request, redirect, url_for, render_template, flash

@app.route('/agendar', methods=['GET', 'POST'])
def agendar():
    if request.method == 'POST':

        # ======================
        # DADOS DO FORMULÁRIO
        # ======================
        cliente_id = int(request.form['cliente'])
        quadra_id = int(request.form['quadra'])
        hora = request.form['hora']

        data_convertida = datetime.strptime(
            request.form['data'], '%Y-%m-%d'
        ).date()

        # ======================
        # BUSCA CLIENTE E QUADRA
        # ======================
        cliente = Cliente.query.get_or_404(cliente_id)
        quadra = Quadra.query.get_or_404(quadra_id)

        # ======================
        # VALIDAÇÕES
        # ======================

        # cliente bloqueado
        if cliente.bloqueado:
            flash('Cliente bloqueado. Não pode agendar.', 'danger')
            return redirect(url_for('agendar'))

        # conflito de horário
        conflito = Agendamento.query.filter_by(
            quadra_id=quadra_id,
            data=data_convertida,
            hora=hora
        ).first()

        if conflito:
            flash('Horário já ocupado.', 'warning')
            return redirect(url_for('agendar'))

        valor = quadra.valor_hora

        # ======================
        # CRIA AGENDAMENTO (SEM PAGAMENTO)
        # ======================
        agendamento = Agendamento(
            cliente_id=cliente.id,
            quadra_id=quadra.id,
            data=data_convertida,
            hora=hora,
            valor=valor,
            status='pendente'  # <<< IMPORTANTE
        )

        db.session.add(agendamento)
        db.session.commit()

        flash('Agendamento realizado com sucesso ✅ (Pagamento pendente)', 'success')
        return redirect(url_for('agenda'))

    # ======================
    # GET
    # ======================
    return render_template(
        'agendar.html',
        clientes=Cliente.query.filter_by(bloqueado=False).all(),
        quadras=Quadra.query.filter_by(status='ativa').all()
    )

# ======================
# AGENDA
# ======================
from sqlalchemy import func

@app.route('/agenda')
def agenda():
    hoje = date.today()

    lista = Agendamento.query.order_by(
        Agendamento.data.asc(),
        Agendamento.hora.asc()
    ).all()

    total_jogos = Agendamento.query.filter_by(data=hoje).count()

    faturamento_dia = db.session.query(
        func.sum(Fatura.valor)
    ).filter(
        Fatura.data == hoje,
        Fatura.status == 'pago'
    ).scalar() or 0

    credito_dia = db.session.query(
        func.sum(Fatura.valor)
    ).filter(
        Fatura.data == hoje,
        Fatura.forma_pagamento == 'credito'
    ).scalar() or 0

    # 🔥 ESSA LINHA FAZ O BOTÃO 📄 APARECER
    notas = NotaCredito.query.all()

    return render_template(
        'agenda.html',
        lista=lista,
        hoje=hoje,
        total_jogos=total_jogos,
        faturamento_dia=faturamento_dia,
        credito_dia=credito_dia,
        clientes=Cliente.query.all(),
        quadras=Quadra.query.all(),
        notas=notas   # <<< ESSENCIAL
    )

from flask import send_file

@app.route('/nota/download/<int:agendamento_id>')
def baixar_nota_credito(agendamento_id):

    nota = NotaCredito.query.filter_by(
        agendamento_id=agendamento_id
    ).first_or_404()

    # envia o arquivo forçando download
    return send_file(
        nota.arquivo_pdf,
        as_attachment=True
    )

@app.route('/nota/<int:agendamento_id>')
def ver_nota_credito(agendamento_id):

    nota = NotaCredito.query.filter_by(
        agendamento_id=agendamento_id
    ).first_or_404()

    return redirect('/' + nota.arquivo_pdf)

from datetime import date, datetime
from flask import request, redirect, url_for, flash

from utils.pdf import gerar_nota_credito   # <<< IMPORTANTE
# certifique-se de ter o model NotaCredito importado
# from models import NotaCredito


@app.route('/pagar/<int:agendamento_id>', methods=['POST'])
def pagar_agendamento(agendamento_id):

    # ======================
    # BUSCA AGENDAMENTO E CLIENTE
    # ======================
    agendamento = Agendamento.query.get_or_404(agendamento_id)
    cliente = Cliente.query.get_or_404(agendamento.cliente_id)

    forma_pagamento = request.form['forma_pagamento']
    valor = agendamento.valor

    # ======================
    # VALIDAÇÃO DE CRÉDITO
    # ======================
    if forma_pagamento == 'credito':

        if not cliente.credito_ativo:
            flash('Cliente não possui crédito ativo.', 'danger')
            return redirect(url_for('agenda'))

        if cliente.limite_credito < valor:
            flash('Crédito insuficiente.', 'danger')
            return redirect(url_for('agenda'))

        # DESCONTA CRÉDITO
        cliente.limite_credito -= valor

    # ======================
    # ATUALIZA AGENDAMENTO
    # ======================
    agendamento.status = 'confirmado'

    # ======================
    # CRIA FATURA
    # ======================
    fatura = Fatura(
        cliente_id=cliente.id,
        agendamento_id=agendamento.id,
        valor=valor,
        forma_pagamento=forma_pagamento,
        status='pago',
        data=date.today(),
        hora=datetime.now().time()
    )

    db.session.add(fatura)
    db.session.commit()  # <<< precisa salvar a fatura antes do PDF

    # ======================
    # GERA NOTA DE CRÉDITO (PDF)
    # ======================
    if forma_pagamento == 'credito':

        caminho_pdf = gerar_nota_credito(cliente, agendamento, fatura)

        nota = NotaCredito(
            cliente_id=cliente.id,
            agendamento_id=agendamento.id,
            fatura_id=fatura.id,
            arquivo_pdf=caminho_pdf,
            data=date.today(),
            hora=datetime.now().time()
        )

        db.session.add(nota)

    # ======================
    # COMMIT FINAL
    # ======================
    db.session.commit()

    flash('Pagamento confirmado com sucesso 💰', 'success')
    return redirect(url_for('agenda'))

# =====================================================
# CONFIRMAR PAGAMENTO
# (DINHEIRO / PIX / CARTÃO / CRÉDITO)
# =====================================================
@app.route('/agendamento/confirmar/<int:id>', methods=['GET'])
def confirmar_pagamento(id):
    ag = Agendamento.query.get_or_404(id)

    # se já estiver confirmado ou cancelado, não faz nada
    if ag.status in ['confirmado', 'cancelado']:
        return redirect(url_for('agenda'))

    forma = request.args.get('forma')

    if not forma:
        flash('Forma de pagamento não informada')
        return redirect(url_for('agenda'))

    cliente = ag.cliente

    # ======================
    # CRÉDITO
    # ======================
    if forma == 'credito':

        if not cliente.credito_ativo:
            flash('Cliente não possui crédito liberado')
            return redirect(url_for('agenda'))

        if cliente.limite_credito < ag.valor:
            flash('Crédito insuficiente')
            return redirect(url_for('agenda'))

        # DESCONTA CRÉDITO
        cliente.limite_credito -= ag.valor

        # FATURA DE CRÉDITO (PENDENTE)
        fatura = Fatura(
            cliente_id=cliente.id,
            agendamento_id=ag.id,
            valor=ag.valor,
            forma_pagamento='credito',
            status='pendente',
            data=date.today(),
            hora=datetime.now().time()
        )

        db.session.add(fatura)
        ag.status = 'confirmado'

    # ======================
    # PAGAMENTO IMEDIATO
    # ======================
    else:
        fatura = Fatura(
            cliente_id=cliente.id,
            agendamento_id=ag.id,
            valor=ag.valor,
            forma_pagamento=forma,  # pix | dinheiro | cartao
            status='pago',
            data=date.today(),
            hora=datetime.now().time()
        )

        db.session.add(fatura)
        ag.status = 'confirmado'

    db.session.commit()
    flash('Pagamento confirmado com sucesso ✅')
    return redirect(url_for('agenda'))


# =====================================================
# CANCELAR AGENDAMENTO
# =====================================================
@app.route('/agenda/cancelar/<int:id>')
def cancelar_agendamento(id):
    ag = Agendamento.query.get_or_404(id)

    if ag.status == 'cancelado':
        return redirect(url_for('agenda'))

    # SE TIVER FATURA DE CRÉDITO, DEVOLVE O SALDO
    fatura = Fatura.query.filter_by(
        agendamento_id=ag.id,
        forma_pagamento='credito'
    ).first()

    if fatura:
        cliente = ag.cliente
        cliente.limite_credito += fatura.valor
        db.session.delete(fatura)

    ag.status = 'cancelado'
    db.session.commit()

    flash('Agendamento cancelado')
    return redirect(url_for('agenda'))

# ======================
# HORÁRIOS OCUPADOS (AJAX)
# ======================
from flask import jsonify

@app.route('/horarios_ocupados/<int:quadra_id>/<data>')
def horarios_ocupados(quadra_id, data):
    try:
        data_convertida = datetime.strptime(data, '%Y-%m-%d').date()

        ocupados = Agendamento.query.filter(
            Agendamento.quadra_id == quadra_id,
            Agendamento.data == data_convertida,
            Agendamento.status != 'cancelado'   # 🔥 AQUI ESTÁ A CHAVE
        ).all()

        return jsonify({
            'ocupados': [a.hora for a in ocupados]
        })

    except Exception as e:
        print('ERRO HORARIOS_OCUPADOS:', e)
        return jsonify({'ocupados': []}), 500

# ======================
# FATURAS
# ======================
from datetime import date, datetime
from flask import request, render_template
from sqlalchemy import func

@app.route('/faturas')
def faturas():

    # ======================
    # FILTROS
    # ======================
    inicio = request.args.get('inicio')   # yyyy-mm-dd
    fim = request.args.get('fim')         # yyyy-mm-dd
    forma = request.args.get('forma')     # credito | pix | dinheiro | cartao

    query = Fatura.query

    # ======================
    # FILTRO POR DATA
    # ======================
    if inicio:
        data_inicio = datetime.strptime(inicio, '%Y-%m-%d').date()
        query = query.filter(Fatura.data >= data_inicio)

    if fim:
        data_fim = datetime.strptime(fim, '%Y-%m-%d').date()
        query = query.filter(Fatura.data <= data_fim)

    # ======================
    # FILTRO POR FORMA
    # ======================
    if forma:
        query = query.filter(Fatura.forma_pagamento == forma)

    # ======================
    # LISTAGEM
    # ======================
    lista = query.order_by(
        Fatura.data.desc(),
        Fatura.hora.desc()
    ).all()

    # ======================
    # RECEITA DO MÊS (SOMENTE PAGO)
    # ======================
    hoje = date.today()
    inicio_mes = hoje.replace(day=1)

    receita_mes = db.session.query(
        func.sum(Fatura.valor)
    ).filter(
        Fatura.data >= inicio_mes,
        Fatura.status == 'pago'
    ).scalar() or 0

    return render_template(
        'faturas.html',
        lista=lista,
        receita_mes=receita_mes
    )

# =========================
# PRODUTOS
# =========================

@app.route('/produtos', methods=['GET', 'POST'])
def produtos():
    if request.method == 'POST':

        valor_compra = request.form.get('preco_custo', '0').replace(',', '.')
        valor_venda = request.form.get('preco_venda', '0').replace(',', '.')
        estoque = request.form.get('estoque', '0')

        produto = Produto(
            nome=request.form.get('nome'),
            descricao=request.form.get('descricao'),
            valor_compra=float(valor_compra),
            valor_venda=float(valor_venda),
            estoque=int(estoque)
        )

        db.session.add(produto)
        db.session.commit()

        flash('Produto cadastrado com sucesso!', 'success')
        return redirect(url_for('produtos'))

    lista = Produto.query.order_by(Produto.nome).all()
    return render_template('produtos.html', lista=lista)

@app.route('/produtos/editar/<int:id>', methods=['GET', 'POST'])
def editar_produto(id):
    produto = Produto.query.get_or_404(id)

    if request.method == 'POST':

        produto.nome = request.form.get('nome')
        produto.descricao = request.form.get('descricao')

        produto.valor_compra = float(
            request.form.get('preco_custo', '0').replace(',', '.')
        )

        produto.valor_venda = float(
            request.form.get('preco_venda', '0').replace(',', '.')
        )

        produto.estoque = int(
            request.form.get('estoque', '0')
        )

        db.session.commit()

        flash('Produto atualizado com sucesso!', 'success')
        return redirect(url_for('produtos'))

    return render_template('editar_produto.html', produto=produto)

@app.route('/produtos/excluir/<int:id>', methods=['POST'])
def excluir_produto(id):
    produto = Produto.query.get_or_404(id)

    db.session.delete(produto)
    db.session.commit()

    flash('Produto excluído com sucesso!', 'success')
    return redirect(url_for('produtos'))


# =========================
# FORNECEDORES
# =========================

@app.route('/fornecedores', methods=['GET', 'POST'])
def fornecedores():
    if request.method == 'POST':
        fornecedor = Fornecedor(
            razao_social=request.form.get('razao_social'),
            nome_fantasia=request.form.get('nome_fantasia'),
            cnpj=request.form.get('cnpj'),
            ie=request.form.get('ie'),
            telefone=request.form.get('telefone'),
            email=request.form.get('email'),
            endereco=request.form.get('endereco'),
            cidade=request.form.get('cidade'),
            estado=request.form.get('estado'),
            cep=request.form.get('cep')
        )

        db.session.add(fornecedor)
        db.session.commit()

        flash('Fornecedor cadastrado!', 'success')
        return redirect(url_for('fornecedores'))

    lista = Fornecedor.query.order_by(Fornecedor.razao_social).all()
    return render_template('fornecedores.html', lista=lista)


@app.route('/fornecedores/editar/<int:id>', methods=['GET', 'POST'])
def editar_fornecedor(id):
    fornecedor = Fornecedor.query.get_or_404(id)

    if request.method == 'POST':
        fornecedor.razao_social = request.form.get('razao_social')
        fornecedor.nome_fantasia = request.form.get('nome_fantasia')
        fornecedor.cnpj = request.form.get('cnpj')
        fornecedor.ie = request.form.get('ie')
        fornecedor.telefone = request.form.get('telefone')
        fornecedor.email = request.form.get('email')
        fornecedor.endereco = request.form.get('endereco')
        fornecedor.cidade = request.form.get('cidade')
        fornecedor.estado = request.form.get('estado')
        fornecedor.cep = request.form.get('cep')

        db.session.commit()
        flash('Fornecedor atualizado!', 'success')
        return redirect(url_for('fornecedores'))

    return render_template('editar_fornecedor.html', fornecedor=fornecedor)


@app.route('/fornecedores/excluir/<int:id>', methods=['POST'])
def excluir_fornecedor(id):
    fornecedor = Fornecedor.query.get_or_404(id)

    db.session.delete(fornecedor)
    db.session.commit()

    flash('Fornecedor excluído!', 'success')
    return redirect(url_for('fornecedores'))

@app.route('/estoque')
def estoque():
    produtos = Produto.query.order_by(Produto.nome).all()
    return render_template('estoque.html', produtos=produtos)

from flask import render_template, request, redirect, url_for, flash
from datetime import datetime
from database import db
from models import Fornecedor, Produto, NotaFiscal, ItemNotaFiscal


# =====================================================
# NOVA NOTA FISCAL (TELA)
# =====================================================
@app.route("/notas-fiscais")
def nova_nota_fiscal():

    fornecedores = Fornecedor.query.order_by(Fornecedor.razao_social).all()

    # 🔥 CONVERTE PRODUTOS PARA JSON (SEM ERRO)
    produtos = [
        {
            "id": p.id,
            "nome": p.nome,
            "valor_compra": p.valor_compra,
            "valor_venda": p.valor_venda,
            "estoque": p.estoque
        }
        for p in Produto.query.order_by(Produto.nome).all()
    ]

    return render_template(
        "notas_fiscais.html",
        fornecedores=fornecedores,
        produtos=produtos
    )


# =====================================================
# SALVAR NOTA FISCAL
# =====================================================
@app.route("/notas-fiscais/salvar", methods=["POST"])
def salvar_nf():

    produto_ids = request.form.getlist("produto_id[]")
    quantidades = request.form.getlist("quantidade[]")
    compras = request.form.getlist("valor_compra[]")
    vendas = request.form.getlist("valor_venda[]")

    if not produto_ids:
        flash("A nota fiscal precisa ter pelo menos um produto.", "danger")
        return redirect(url_for("nova_nota_fiscal"))

    # CRIA NF
    nf = NotaFiscal(
        fornecedor_id=request.form["fornecedor_id"],
        numero_nf=request.form["numero_nf"],
        data=datetime.strptime(request.form["data"], "%Y-%m-%d").date(),
        total=0
    )

    db.session.add(nf)
    db.session.flush()  # garante nf.id

    total_nf = 0

    for i in range(len(produto_ids)):
        qtd = int(quantidades[i])
        compra = float(compras[i])
        venda = float(vendas[i])

        subtotal = qtd * compra
        total_nf += subtotal

        produto = Produto.query.get(int(produto_ids[i]))

        # ATUALIZA ESTOQUE
        produto.estoque += qtd

        # ATUALIZA PREÇOS (última NF manda)
        produto.valor_compra = compra
        produto.valor_venda = venda

        item = ItemNotaFiscal(
            nota_fiscal_id=nf.id,
            produto_id=produto.id,
            quantidade=qtd,
            valor_compra=compra,
            valor_venda=venda,
            subtotal=subtotal
        )

        db.session.add(item)

    nf.total = total_nf

    db.session.commit()

    flash("Nota fiscal lançada com sucesso!", "success")
    return redirect(url_for("listar_nfs"))


# =====================================================
# LISTAR NOTAS FISCAIS
# =====================================================
@app.route("/notas-fiscais/listar")
def listar_nfs():

    query = NotaFiscal.query

    fornecedor_id = request.args.get("fornecedor")
    data_inicio = request.args.get("data_inicio")
    data_fim = request.args.get("data_fim")

    if fornecedor_id:
        query = query.filter(NotaFiscal.fornecedor_id == fornecedor_id)

    if data_inicio:
        query = query.filter(NotaFiscal.data >= data_inicio)

    if data_fim:
        query = query.filter(NotaFiscal.data <= data_fim)

    notas = query.order_by(NotaFiscal.data.desc()).all()
    fornecedores = Fornecedor.query.order_by(Fornecedor.razao_social).all()

    return render_template(
        "lista_nfs.html",
        notas=notas,
        fornecedores=fornecedores
    )

# ===============================
# LISTAR COMANDAS (MENU)
# ===============================
@app.route("/comandas")
def listar_comandas():
    comandas = Comanda.query.order_by(
        Comanda.status.asc(),
        Comanda.criado_em.desc()
    ).all()

    return render_template(
        "comandas_lista.html",
        comandas=comandas
    )


# ===============================
# NOVA COMANDA (GET + POST)
# ===============================
@app.route("/comandas/nova", methods=["GET", "POST"])
def nova_comanda():

    if request.method == "POST":
        comanda = Comanda(
            nome_cliente=request.form["nome"],
            mesa=request.form["mesa"],
            status="aberta"
        )
        db.session.add(comanda)
        db.session.commit()

        return redirect(url_for("ver_comanda", id=comanda.id))

    return render_template("comandas_nova.html")


# ===============================
# VER COMANDA (CARRINHO)
# ===============================
@app.route("/comandas/<int:id>")
def ver_comanda(id):
    comanda = Comanda.query.get_or_404(id)
    produtos = Produto.query.order_by(Produto.nome).all()

    return render_template(
        "comanda.html",
        comanda=comanda,
        produtos=produtos
    )


# ===============================
# ADICIONAR ITEM NA COMANDA
# ===============================
@app.route("/comandas/<int:id>/adicionar", methods=["POST"])
def adicionar_item_comanda(id):
    comanda = Comanda.query.get_or_404(id)

    produto = Produto.query.get_or_404(request.form["produto_id"])
    qtd = int(request.form["quantidade"])

    item = ItemComanda(
        comanda_id=id,
        produto_id=produto.id,
        quantidade=qtd,
        valor_unitario=produto.valor_venda,
        subtotal=qtd * produto.valor_venda
    )

    db.session.add(item)
    db.session.commit()

    return redirect(url_for("ver_comanda", id=id))


# ===============================
# REMOVER ITEM DA COMANDA
# ===============================
@app.route("/comandas/item/<int:id>/remover", methods=["POST"])
def remover_item_comanda(id):
    item = ItemComanda.query.get_or_404(id)
    comanda_id = item.comanda_id

    db.session.delete(item)
    db.session.commit()

    return redirect(url_for("ver_comanda", id=comanda_id))


# ===============================
# FECHAR COMANDA (BAIXA ESTOQUE + FATURA)
# ===============================
@app.route("/comandas/<int:id>/fechar", methods=["POST"])
def fechar_comanda(id):
    comanda = Comanda.query.get_or_404(id)

    total = 0

    # CALCULA TOTAL E BAIXA ESTOQUE
    for item in comanda.itens:
        produto = item.produto
        produto.estoque -= item.quantidade
        total += item.subtotal

    # 🔐 IDs PADRÃO DO SISTEMA
    CLIENTE_PADRAO_ID = 1        # CONSUMIDOR FINAL
    AGENDAMENTO_PADRAO_ID = 1    # SISTEMA / COMANDA

    # GERA FATURA
    fatura = Fatura(
        cliente_id=CLIENTE_PADRAO_ID,
        agendamento_id=AGENDAMENTO_PADRAO_ID,
        valor=total,
        forma_pagamento=request.form["forma_pagamento"],
        status="pago"
    )

    # FECHA COMANDA
    comanda.total = total
    comanda.status = "fechada"

    db.session.add(fatura)
    db.session.commit()

    return redirect(url_for("listar_comandas"))

# ===============================
# REABRIR COMANDA
# ===============================
@app.route("/comandas/<int:id>/reabrir", methods=["POST"])
def reabrir_comanda(id):
    comanda = Comanda.query.get_or_404(id)

    if comanda.status == "fechada":
        comanda.status = "aberta"
        db.session.commit()

    return redirect(url_for("ver_comanda", id=id))

# ===============================
# RELATÓRIO DE COMANDAS
# ===============================
@app.route("/comandas/relatorio")
def relatorio_comandas():
    comandas = Comanda.query.order_by(
        Comanda.criado_em.desc()
    ).all()

    return render_template(
        "relatorio_comandas.html",
        comandas=comandas
    )

# ======================
# START
# ======================
if __name__ == '__main__':
    app.run(debug=True)
