from django.contrib import admin

from .models import ErroProcesso, ItemPedido, Pedido, Perfil


class ItemInline(admin.TabularInline):
    model = ItemPedido
    extra = 0


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "cliente", "vendedor", "status", "metodo_envio")
    list_filter = ("status", "metodo_envio")
    inlines = [ItemInline]


admin.site.register(Perfil)
admin.site.register(ErroProcesso)
