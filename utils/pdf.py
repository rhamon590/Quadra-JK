def gerar_nota_credito(cliente, agendamento, fatura):
    pasta = f'static/notas_credito/cliente_{cliente.id}'
    os.makedirs(pasta, exist_ok=True)

    nome_arquivo = f'nota_{agendamento.data}_{agendamento.hora}.pdf'

    # CAMINHO REAL PARA SALVAR (Windows)
    caminho_fisico = os.path.join(pasta, nome_arquivo)

    # CAMINHO WEB (SEMPRE COM /)
    caminho_web = f'{pasta}/{nome_arquivo}'

    c = canvas.Canvas(caminho_fisico, pagesize=A4)
    largura, altura = A4

    y = altura - 50
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "NOTA DE USO DE CRÉDITO MENSAL")

    c.setFont("Helvetica", 11)
    y -= 40
    c.drawString(50, y, f"Cliente: {cliente.nome}")
    y -= 20
    c.drawString(50, y, f"Data: {agendamento.data.strftime('%d/%m/%Y')}")
    y -= 20
    c.drawString(50, y, f"Hora: {agendamento.hora}")
    y -= 20
    c.drawString(50, y, f"Quadra: {agendamento.quadra.nome}")
    y -= 20
    c.drawString(50, y, f"Valor: R$ {agendamento.valor:.2f}")
    y -= 20
    c.drawString(50, y, "Forma de pagamento: CRÉDITO MENSAL")

    y -= 50
    c.drawString(50, y, "Assinatura do cliente:")
    c.line(50, y - 10, 300, y - 10)

    y -= 50
    c.drawString(50, y, "Assinatura do responsável:")
    c.line(50, y - 10, 300, y - 10)

    c.showPage()
    c.save()

    # 🔥 RETORNA O CAMINHO WEB (COM /)
    return caminho_web
