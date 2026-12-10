from django.urls import path

from . import views

urlpatterns = [
    path("", views.lista_pedidos, name="lista_pedidos"),
    path("pedidos/<int:pk>/", views.detalhe_pedido, name="detalhe_pedido"),
    path("gestor/", views.painel_gestor, name="painel_gestor"),
    path("relatorios/", views.relatorios, name="relatorios"),
    path("notificacoes/", views.notificacoes, name="notificacoes"),
]
