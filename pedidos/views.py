from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from . import workflow
from .forms import AlterarCargoForm, CriarUsuarioForm, ErroProcessoForm
from .models import Cargo, ErroProcesso, Pedido, Perfil, StatusPedido, cargo_de

User = get_user_model()


def pedidos_visiveis(usuario):
    qs = Pedido.objects.select_related("vendedor").prefetch_related("itens", "erros")
    if cargo_de(usuario) == Cargo.VENDEDOR:
        return qs.filter(vendedor=usuario)
    return qs


@login_required
def lista_pedidos(request):
    pedidos = pedidos_visiveis(request.user)
    status = request.GET.get("status")
    if status:
        pedidos = pedidos.filter(status=status)
    return render(
        request,
        "pedidos/lista.html",
        {
            "pedidos": pedidos,
            "status_opcoes": StatusPedido.choices,
            "status_atual": status or "",
            "cargo": cargo_de(request.user),
        },
    )


@login_required
def detalhe_pedido(request, pk):
    pedido = get_object_or_404(pedidos_visiveis(request.user), pk=pk)
    cargo = cargo_de(request.user)

    if request.method == "POST":
        acao = request.POST.get("acao")
        if acao == "avancar":
            ok, msg = workflow.avancar(pedido, request.user)
            (messages.success if ok else messages.error)(request, msg)
        elif acao == "separar" and cargo in (Cargo.SEPARADOR, Cargo.GESTOR):
            for item in pedido.itens.all():
                valor = request.POST.get(f"separada_{item.pk}")
                if valor is not None and valor.isdigit():
                    item.quantidade_separada = int(valor)
                    item.save(update_fields=["quantidade_separada"])
            messages.success(request, "Quantidades separadas atualizadas.")
        elif acao == "conferir" and cargo in (Cargo.CONFERENTE, Cargo.GESTOR):
            for item in pedido.itens.all():
                item.conferido = request.POST.get(f"conferido_{item.pk}") == "on"
                item.save(update_fields=["conferido"])
            messages.success(request, "Conferência atualizada.")
        elif acao == "erro":
            form = ErroProcessoForm(request.POST)
            if form.is_valid():
                erro = form.save(commit=False)
                erro.pedido = pedido
                erro.registrado_por = request.user
                erro.save()
                messages.success(request, "Erro de processo registrado.")
        elif acao == "envio" and cargo == Cargo.GESTOR:
            pedido.metodo_envio = request.POST.get("metodo_envio", pedido.metodo_envio)
            pedido.save(update_fields=["metodo_envio", "atualizado_em"])
            messages.success(request, "Método de envio atualizado.")
        return redirect("detalhe_pedido", pk=pedido.pk)

    return render(
        request,
        "pedidos/detalhe.html",
        {
            "pedido": pedido,
            "cargo": cargo,
            "proxima_acao": workflow.proxima_acao(pedido, cargo),
            "erro_form": ErroProcessoForm(),
        },
    )


@login_required
def painel_gestor(request):
    if cargo_de(request.user) != Cargo.GESTOR:
        messages.error(request, "Apenas o gestor acessa este painel.")
        return redirect("lista_pedidos")

    if request.method == "POST":
        if "criar_usuario" in request.POST:
            form = CriarUsuarioForm(request.POST)
            if form.is_valid():
                usuario = form.save()
                messages.success(request, f"Usuário {usuario.username} criado.")
                return redirect("painel_gestor")
        elif "alterar_cargo" in request.POST:
            usuario = get_object_or_404(User, pk=request.POST.get("usuario_id"))
            form_cargo = AlterarCargoForm(request.POST)
            if form_cargo.is_valid():
                Perfil.objects.update_or_create(
                    usuario=usuario, defaults={"cargo": form_cargo.cleaned_data["cargo"]}
                )
                messages.success(request, f"Cargo de {usuario.username} atualizado.")
                return redirect("painel_gestor")
        elif "resolver_erro" in request.POST:
            erro = get_object_or_404(ErroProcesso, pk=request.POST.get("erro_id"))
            erro.resolvido = True
            erro.save(update_fields=["resolvido"])
            messages.success(request, "Erro marcado como resolvido.")
            return redirect("painel_gestor")
    else:
        form = CriarUsuarioForm()

    return render(
        request,
        "pedidos/gestor.html",
        {
            "form": form,
            "usuarios": User.objects.select_related("perfil").order_by("username"),
            "cargos": Cargo.choices,
            "erros_abertos": ErroProcesso.objects.filter(resolvido=False).select_related(
                "pedido", "registrado_por"
            ),
            "resumo_status": Pedido.objects.values("status").annotate(total=Count("id")),
            "status_labels": dict(StatusPedido.choices),
        },
    )


@login_required
def relatorios(request):
    """Relatórios simplificados + exportação CSV (demo)."""
    import csv

    from django.http import HttpResponse

    pedidos = pedidos_visiveis(request.user)
    if request.GET.get("exportar") == "csv":
        resposta = HttpResponse(content_type="text/csv")
        resposta["Content-Disposition"] = 'attachment; filename="pedidos.csv"'
        writer = csv.writer(resposta)
        writer.writerow(["codigo", "cliente", "vendedor", "status", "envio", "volumes", "peso_kg"])
        for p in pedidos:
            writer.writerow([p.codigo, p.cliente, p.vendedor.username, p.status,
                             p.metodo_envio, p.volumes, p.peso_kg or ""])
        return resposta
    return render(request, "pedidos/relatorios.html", {
        "por_status": Pedido.objects.values("status").annotate(total=Count("id")),
        "status_labels": dict(StatusPedido.choices),
        "erros_por_tipo": ErroProcesso.objects.values("tipo").annotate(total=Count("id")),
        "aguardando_faturar": Pedido.objects.filter(
            status=StatusPedido.LIBERADO_FATURAMENTO).count(),
    })


@login_required
def notificacoes(request):
    from .models import Notificacao

    if request.method == "POST":
        Notificacao.objects.filter(usuario=request.user, lida=False).update(lida=True)
        return redirect("notificacoes")
    return render(request, "pedidos/notificacoes.html", {
        "notificacoes": Notificacao.objects.filter(usuario=request.user),
    })
