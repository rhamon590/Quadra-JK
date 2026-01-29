from database import db
from datetime import datetime, date

# =====================================================
# CLIENTE
# =====================================================
class Cliente(db.Model):
    __tablename__ = 'clientes'

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    telefone = db.Column(db.String(30), nullable=False)
    observacoes = db.Column(db.Text)

    bloqueado = db.Column(db.Boolean, default=False)
    credito_ativo = db.Column(db.Boolean, default=False)
    limite_credito = db.Column(db.Float, default=0)
    dia_pagamento = db.Column(db.Integer)

    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    agendamentos = db.relationship('Agendamento', backref='cliente', lazy=True)
    faturas = db.relationship('Fatura', backref='cliente', lazy=True)


# =====================================================
# QUADRA
# =====================================================
class Quadra(db.Model):
    __tablename__ = 'quadras'

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(50), nullable=False)
    tipo = db.Column(db.String(30), nullable=False)
    valor_hora = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(10), default='ativa')

    agendamentos = db.relationship('Agendamento', backref='quadra', lazy=True)


# =====================================================
# AGENDAMENTO
# =====================================================
class Agendamento(db.Model):
    __tablename__ = 'agendamentos'

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey('clientes.id'), nullable=False)
    quadra_id = db.Column(db.Integer, db.ForeignKey('quadras.id'), nullable=False)

    data = db.Column(db.Date, nullable=False)
    hora = db.Column(db.String(5), nullable=False)
    valor = db.Column(db.Float, nullable=False)

    status = db.Column(db.String(15), default='confirmado')
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    fatura = db.relationship('Fatura', backref='agendamento', uselist=False)


# =====================================================
# FATURA
# =====================================================
class Fatura(db.Model):
    __tablename__ = 'faturas'

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey('clientes.id'), nullable=False)
    agendamento_id = db.Column(db.Integer, db.ForeignKey('agendamentos.id'), nullable=False)

    valor = db.Column(db.Float, nullable=False)
    forma_pagamento = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(20), default='pago')

    data = db.Column(db.Date, default=date.today)
    hora = db.Column(db.Time, default=lambda: datetime.now().time())
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)


# =====================================================
# NOTA DE CRÉDITO
# =====================================================
class NotaCredito(db.Model):
    __tablename__ = 'notas_credito'

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey('clientes.id'))
    agendamento_id = db.Column(db.Integer, db.ForeignKey('agendamentos.id'))
    fatura_id = db.Column(db.Integer, db.ForeignKey('faturas.id'))

    arquivo_pdf = db.Column(db.String(255))
    data = db.Column(db.Date)
    hora = db.Column(db.Time)


# =====================================================
# PRODUTO
# =====================================================
class Produto(db.Model):
    __tablename__ = 'produtos'

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.String(255))

    valor_compra = db.Column(db.Float, nullable=False)
    valor_venda = db.Column(db.Float, nullable=False)

    estoque = db.Column(db.Integer, default=0)
    ativo = db.Column(db.Boolean, default=True)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)


# =====================================================
# FORNECEDOR  ✅ CORRIGIDO
# =====================================================
class Fornecedor(db.Model):
    __tablename__ = 'fornecedores'

    id = db.Column(db.Integer, primary_key=True)
    razao_social = db.Column(db.String(120))
    nome_fantasia = db.Column(db.String(120))
    cnpj = db.Column(db.String(20))
    ie = db.Column(db.String(50))
    telefone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    endereco = db.Column(db.String(200))
    cidade = db.Column(db.String(100))
    estado = db.Column(db.String(2))
    cep = db.Column(db.String(20))


# =====================================================
# NOTA FISCAL  ✅ FK CORRETA
# =====================================================
class NotaFiscal(db.Model):
    __tablename__ = 'notas_fiscais'

    id = db.Column(db.Integer, primary_key=True)
    numero_nf = db.Column(db.String(50), nullable=False)

    fornecedor_id = db.Column(
        db.Integer,
        db.ForeignKey('fornecedores.id'),
        nullable=False
    )

    data = db.Column(db.Date, default=date.today)
    total = db.Column(db.Float, default=0)

    fornecedor = db.relationship(
        'Fornecedor',
        backref='notas_fiscais'
    )


# =====================================================
# ITENS DA NOTA FISCAL
# =====================================================
class ItemNotaFiscal(db.Model):
    __tablename__ = 'itens_nota_fiscal'

    id = db.Column(db.Integer, primary_key=True)

    nota_fiscal_id = db.Column(
        db.Integer,
        db.ForeignKey('notas_fiscais.id'),
        nullable=False
    )

    produto_id = db.Column(
        db.Integer,
        db.ForeignKey('produtos.id'),
        nullable=False
    )

    quantidade = db.Column(db.Integer, nullable=False)
    valor_compra = db.Column(db.Float, nullable=False)
    valor_venda = db.Column(db.Float, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)

    produto = db.relationship('Produto')
    nota_fiscal = db.relationship('NotaFiscal', backref='itens')

class Comanda(db.Model):
    __tablename__ = "comandas"

    id = db.Column(db.Integer, primary_key=True)
    nome_cliente = db.Column(db.String(100), nullable=False)
    mesa = db.Column(db.String(10), nullable=False)

    status = db.Column(db.String(20), default="aberta")  # aberta | fechada
    total = db.Column(db.Float, default=0)

    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    itens = db.relationship("ItemComanda", backref="comanda", lazy=True)

class ItemComanda(db.Model):
    __tablename__ = "itens_comanda"

    id = db.Column(db.Integer, primary_key=True)

    comanda_id = db.Column(
        db.Integer,
        db.ForeignKey("comandas.id"),
        nullable=False
    )

    produto_id = db.Column(
        db.Integer,
        db.ForeignKey("produtos.id"),
        nullable=False
    )

    quantidade = db.Column(db.Integer, nullable=False)
    valor_unitario = db.Column(db.Float, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)

    produto = db.relationship("Produto")
