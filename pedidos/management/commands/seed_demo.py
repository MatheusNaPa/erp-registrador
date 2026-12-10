"""Cria dados fictícios de demonstração (idempotente)."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from pedidos.models import (
    Cargo,
    ComprovantePagamento,
    ErroProcesso,
    ItemPedido,
    MetodoEnvio,
    Notificacao,
    Pedido,
    Perfil,
    StatusPagamento,
    StatusPedido,
    TipoErro,
)

User = get_user_model()
SENHA_DEMO = "demo12345"  # apenas demonstração local, dados fictícios


class Command(BaseCommand):
    help = "Cria usuários e pedidos fictícios de demonstração."

    def handle(self, *args, **options):
        usuarios = {}
        for username, cargo in [
            ("gestor", Cargo.GESTOR),
            ("vendedor", Cargo.VENDEDOR),
            ("separador", Cargo.SEPARADOR),
            ("conferente", Cargo.CONFERENTE),
        ]:
            usuario, criado = User.objects.get_or_create(username=username)
            if criado:
                usuario.set_password(SENHA_DEMO)
                usuario.save()
            Perfil.objects.update_or_create(usuario=usuario, defaults={"cargo": cargo})
            usuarios[cargo] = usuario

        pedidos_demo = [
            ("PED-1001", "Cliente Fictício Alfa", StatusPedido.APROVADO, MetodoEnvio.CORREIOS,
             [("Produto Exemplo A", "SKU-001", 2, 0, False), ("Produto Exemplo B", "SKU-002", 1, 0, False)]),
            ("PED-1002", "Cliente Fictício Beta", StatusPedido.EM_SEPARACAO, MetodoEnvio.TRANSPORTADORA,
             [("Produto Exemplo C", "SKU-003", 3, 2, False)]),
            ("PED-1003", "Cliente Fictício Gama", StatusPedido.EM_CONFERENCIA, MetodoEnvio.MOTOBOY,
             [("Produto Exemplo A", "SKU-001", 1, 1, True), ("Produto Exemplo D", "SKU-004", 2, 2, False)]),
            ("PED-1004", "Cliente Fictício Delta", StatusPedido.LIBERADO_FATURAMENTO, MetodoEnvio.CORREIOS,
             [("Produto Exemplo B", "SKU-002", 4, 4, True)]),
            ("PED-1005", "Cliente Fictício Épsilon", StatusPedido.ENVIADO, MetodoEnvio.TRANSPORTADORA,
             [("Produto Exemplo C", "SKU-003", 1, 1, True)]),
        ]
        for codigo, cliente, status, envio, itens in pedidos_demo:
            pedido, _ = Pedido.objects.update_or_create(
                codigo=codigo,
                defaults={
                    "cliente": cliente,
                    "vendedor": usuarios[Cargo.VENDEDOR],
                    "status": status,
                    "metodo_envio": envio,
                    "volumes": 1 if status == StatusPedido.ENVIADO else 0,
                    "peso_kg": "1.250" if status == StatusPedido.ENVIADO else None,
                },
            )
            pedido.itens.all().delete()
            for produto, sku, pedida, separada, conferido in itens:
                ItemPedido.objects.create(
                    pedido=pedido, produto=produto, sku=sku,
                    quantidade_pedida=pedida, quantidade_separada=separada,
                    conferido=conferido,
                )
            ComprovantePagamento.objects.update_or_create(
                pedido=pedido,
                defaults={"status": StatusPagamento.CONFIRMADO, "arquivo_nome": "comprovante-demo.pdf"},
            )

        pedido_erro = Pedido.objects.get(codigo="PED-1002")
        ErroProcesso.objects.get_or_create(
            pedido=pedido_erro, tipo=TipoErro.FALTA_PECA,
            defaults={"descricao": "Falta 1 unidade na prateleira (exemplo fictício).",
                      "registrado_por": usuarios[Cargo.SEPARADOR]},
        )
        Notificacao.objects.get_or_create(
            usuario=usuarios[Cargo.GESTOR], titulo="Erro de processo aberto",
            defaults={"mensagem": "PED-1002 registrou falta de peça (demonstração)."},
        )
        self.stdout.write(self.style.SUCCESS(
            "Dados fictícios criados. Usuários demo: gestor, vendedor, separador, "
            f"conferente — senha: {SENHA_DEMO}"
        ))
