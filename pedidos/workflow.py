"""Fluxo de status do pedido, extensível.

Para adicionar uma etapa nova no futuro, basta incluir a transição em
TRANSICOES (e o status em models.StatusPedido), sem mexer nas views.
"""
from .models import Cargo, HistoricoStatus, StatusPedido

# status atual -> (próximo status, cargos que podem avançar, rótulo do botão)
TRANSICOES = {
    StatusPedido.APROVADO: (
        StatusPedido.EM_SEPARACAO,
        {Cargo.SEPARADOR, Cargo.GESTOR},
        "Iniciar separação",
    ),
    StatusPedido.EM_SEPARACAO: (
        StatusPedido.EM_CONFERENCIA,
        {Cargo.SEPARADOR, Cargo.GESTOR},
        "Enviar para conferência",
    ),
    StatusPedido.EM_CONFERENCIA: (
        StatusPedido.LIBERADO_FATURAMENTO,
        {Cargo.CONFERENTE, Cargo.GESTOR},
        "Liberar para faturamento",
    ),
    StatusPedido.LIBERADO_FATURAMENTO: (
        StatusPedido.FATURADO,
        {Cargo.GESTOR},
        "Faturar",
    ),
    StatusPedido.FATURADO: (
        StatusPedido.ENVIADO,
        {Cargo.GESTOR, Cargo.SEPARADOR},
        "Marcar como enviado",
    ),
}


def proxima_acao(pedido, cargo):
    transicao = TRANSICOES.get(pedido.status)
    if not transicao:
        return None
    proximo, cargos, rotulo = transicao
    if cargo not in cargos:
        return None
    return {"proximo": proximo, "rotulo": rotulo}


def avancar(pedido, usuario):
    """Avança o pedido uma etapa. Retorna (ok, mensagem)."""
    from .models import cargo_de

    transicao = TRANSICOES.get(pedido.status)
    if not transicao:
        return False, "Este pedido já está na etapa final."
    proximo, cargos, _ = transicao
    if cargo_de(usuario) not in cargos:
        return False, "Seu cargo não pode avançar esta etapa."
    if proximo == StatusPedido.LIBERADO_FATURAMENTO and not pedido.itens_convergentes:
        return False, (
            "Não é possível liberar: o que foi separado ainda não converge "
            "com o pedido (quantidades e conferência)."
        )
    anterior = pedido.status
    pedido.status = proximo
    pedido.save(update_fields=["status", "atualizado_em"])
    HistoricoStatus.objects.create(
        pedido=pedido, status_anterior=anterior, status_novo=proximo, alterado_por=usuario
    )
    return True, f"Pedido {pedido.codigo} agora está em: {pedido.get_status_display()}."
