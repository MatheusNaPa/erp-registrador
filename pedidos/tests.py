from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from . import workflow
from .models import Cargo, ItemPedido, Pedido, Perfil, StatusPedido

User = get_user_model()


def criar_usuario(username, cargo):
    usuario = User.objects.create_user(username=username, password="demo12345")
    Perfil.objects.create(usuario=usuario, cargo=cargo)
    return usuario


class FluxoPedidoTests(TestCase):
    def setUp(self):
        self.vendedor = criar_usuario("vend", Cargo.VENDEDOR)
        self.separador = criar_usuario("sep", Cargo.SEPARADOR)
        self.conferente = criar_usuario("conf", Cargo.CONFERENTE)
        self.gestor = criar_usuario("gest", Cargo.GESTOR)
        self.pedido = Pedido.objects.create(
            codigo="PED-1", cliente="Cliente Fictício", vendedor=self.vendedor,
            status=StatusPedido.EM_CONFERENCIA,
        )
        self.item = ItemPedido.objects.create(
            pedido=self.pedido, produto="Produto Exemplo",
            quantidade_pedida=2, quantidade_separada=1, conferido=False,
        )

    def test_nao_libera_faturamento_sem_convergencia(self):
        ok, _ = workflow.avancar(self.pedido, self.conferente)
        self.assertFalse(ok)
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.status, StatusPedido.EM_CONFERENCIA)

    def test_libera_faturamento_com_convergencia(self):
        self.item.quantidade_separada = 2
        self.item.conferido = True
        self.item.save()
        ok, _ = workflow.avancar(self.pedido, self.conferente)
        self.assertTrue(ok)
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.status, StatusPedido.LIBERADO_FATURAMENTO)

    def test_vendedor_so_ve_proprios_pedidos(self):
        outro = criar_usuario("vend2", Cargo.VENDEDOR)
        Pedido.objects.create(codigo="PED-2", cliente="Outro", vendedor=outro)
        self.client.force_login(self.vendedor)
        resposta = self.client.get(reverse("lista_pedidos"))
        self.assertContains(resposta, "PED-1")
        self.assertNotContains(resposta, "PED-2")

    def test_painel_gestor_restrito(self):
        self.client.force_login(self.vendedor)
        resposta = self.client.get(reverse("painel_gestor"))
        self.assertEqual(resposta.status_code, 302)
        self.client.force_login(self.gestor)
        resposta = self.client.get(reverse("painel_gestor"))
        self.assertEqual(resposta.status_code, 200)

    def test_seed_demo(self):
        from django.core.management import call_command

        call_command("seed_demo")
        self.assertTrue(Pedido.objects.filter(codigo="PED-1001").exists())
        self.assertTrue(User.objects.filter(username="gestor").exists())
