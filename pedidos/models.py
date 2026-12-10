"""Modelos do erp-registrador.

Versão de portfólio recriada do zero, com dados fictícios. A estrutura foi
pensada para crescer: novos módulos/funções podem ser adicionados como novos
apps Django ou novas etapas em ``pedidos.workflow`` sem reescrever o núcleo.
"""
from django.conf import settings
from django.db import models


class Cargo(models.TextChoices):
    VENDEDOR = "vendedor", "Vendedor"
    SEPARADOR = "separador", "Separador"
    CONFERENTE = "conferente", "Conferente"
    GESTOR = "gestor", "Gestor"


class Perfil(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil"
    )
    cargo = models.CharField(max_length=20, choices=Cargo.choices, default=Cargo.VENDEDOR)

    def __str__(self):
        return f"{self.usuario.get_username()} ({self.get_cargo_display()})"


def cargo_de(usuario):
    perfil = getattr(usuario, "perfil", None)
    return perfil.cargo if perfil else Cargo.VENDEDOR


class StatusPedido(models.TextChoices):
    APROVADO = "aprovado", "Aprovado para faturamento"
    EM_SEPARACAO = "em_separacao", "Em separação"
    EM_CONFERENCIA = "em_conferencia", "Em conferência"
    LIBERADO_FATURAMENTO = "liberado_faturamento", "Liberado para faturamento"
    FATURADO = "faturado", "Faturado"
    ENVIADO = "enviado", "Enviado"


class MetodoEnvio(models.TextChoices):
    A_DEFINIR = "a_definir", "A definir"
    CORREIOS = "correios", "Correios"
    TRANSPORTADORA = "transportadora", "Transportadora"
    MOTOBOY = "motoboy", "Motoboy"


class Pedido(models.Model):
    codigo = models.CharField(max_length=20, unique=True)
    cliente = models.CharField(max_length=120, help_text="Nome fictício na demonstração.")
    vendedor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pedidos"
    )
    status = models.CharField(
        max_length=30, choices=StatusPedido.choices, default=StatusPedido.APROVADO
    )
    metodo_envio = models.CharField(
        max_length=20, choices=MetodoEnvio.choices, default=MetodoEnvio.A_DEFINIR
    )
    observacoes = models.TextField(blank=True)
    # Expedição (simplificado na demo): pesagem e volumes.
    peso_kg = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    volumes = models.PositiveIntegerField(default=0)
    responsavel_separacao = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="separacoes",
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.codigo} — {self.cliente}"

    @property
    def itens_convergentes(self):
        """True quando tudo que foi pedido foi separado e conferido."""
        itens = list(self.itens.all())
        return bool(itens) and all(
            item.quantidade_separada == item.quantidade_pedida and item.conferido
            for item in itens
        )


class ItemPedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="itens")
    produto = models.CharField(max_length=120)
    sku = models.CharField(max_length=40, blank=True)
    quantidade_pedida = models.PositiveIntegerField(default=1)
    quantidade_separada = models.PositiveIntegerField(default=0)
    conferido = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.produto} x{self.quantidade_pedida}"

    @property
    def divergente(self):
        return self.quantidade_separada != self.quantidade_pedida


class TipoErro(models.TextChoices):
    FALTA_PECA = "falta_peca", "Falta de peça"
    PRODUTO_QUEBRADO = "produto_quebrado", "Produto quebrado"
    DIVERGENCIA = "divergencia", "Divergência de conferência"
    OUTRO = "outro", "Outro"


class ErroProcesso(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="erros")
    item = models.ForeignKey(
        ItemPedido, on_delete=models.SET_NULL, null=True, blank=True, related_name="erros"
    )
    tipo = models.CharField(max_length=30, choices=TipoErro.choices)
    descricao = models.TextField(blank=True)
    resolvido = models.BooleanField(default=False)
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="erros_registrados"
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["resolvido", "-criado_em"]

    def __str__(self):
        return f"{self.get_tipo_display()} — {self.pedido.codigo}"


class HistoricoStatus(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="historico")
    status_anterior = models.CharField(max_length=30, blank=True)
    status_novo = models.CharField(max_length=30)
    alterado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="alteracoes_status"
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]


class StatusPagamento(models.TextChoices):
    PENDENTE = "pendente", "Aguardando comprovante"
    ENVIADO = "enviado", "Comprovante enviado"
    CONFIRMADO = "confirmado", "Pagamento confirmado"
    RECUSADO = "recusado", "Comprovante recusado"
    AGUARDAR_COBRANCA = "aguardar_cobranca", "Aguardar cobrança"


class ComprovantePagamento(models.Model):
    """Representação simplificada do fluxo de comprovante/cobrança (demo)."""

    pedido = models.OneToOneField(Pedido, on_delete=models.CASCADE, related_name="pagamento")
    status = models.CharField(
        max_length=30, choices=StatusPagamento.choices, default=StatusPagamento.PENDENTE
    )
    arquivo_nome = models.CharField(max_length=120, blank=True, help_text="Nome fictício na demo.")
    atualizado_em = models.DateTimeField(auto_now=True)


class Notificacao(models.Model):
    """Inbox simplificada; no sistema real, notificações em tempo real."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notificacoes"
    )
    titulo = models.CharField(max_length=120)
    mensagem = models.TextField(blank=True)
    lida = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["lida", "-criado_em"]
