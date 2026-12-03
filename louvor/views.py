import calendar
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import PADRAO, Escala, escala_do_dia, padrao_do_dia

DIAS_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]


def _mes_da_requisicao(request, hoje):
    """Lê ?mes=AAAA-MM; se vier inválido, usa o mês atual."""
    try:
        ano, mes = request.GET.get("mes", "").split("-")
        return date(int(ano), int(mes), 1)
    except (ValueError, TypeError):
        return hoje.replace(day=1)


def _nomes_conhecidos():
    nomes = {n for lista in PADRAO.values() for ns, _ in lista for n in ns}
    for txt in Escala.objects.values_list("nomes", flat=True):
        nomes.update(n.strip() for n in txt.split(",") if n.strip())
    return sorted(nomes)


def _texto_whatsapp(ref, overrides):
    ultimo = calendar.monthrange(ref.year, ref.month)[1]
    linhas = [f"*Escala do louvor — {MESES[ref.month - 1]} de {ref.year}*"]
    for dia in range(1, ultimo + 1):
        d = date(ref.year, ref.month, dia)
        e = escala_do_dia(d, overrides.get(d))
        if not e["culto"]:
            continue
        nomes = " / ".join(e["nomes"]) or "a definir"
        obs = f" — {e['obs']}" if e["obs"] else ""
        linhas.append(f"\n{d:%d/%m} ({DIAS_SEMANA[d.weekday()]}): {nomes}{obs}")
    return "\n".join(linhas)


def escala(request):
    """Página principal: calendário do mês + próximos cultos (todos podem ver)."""
    hoje = timezone.localdate()
    ref = _mes_da_requisicao(request, hoje)

    datas = list(calendar.Calendar(firstweekday=6).itermonthdates(ref.year, ref.month))
    overrides = {
        e.data: e for e in Escala.objects.filter(data__range=(datas[0], datas[-1]))
    }
    dias = []
    for d in datas:
        info = escala_do_dia(d, overrides.get(d))
        info.update(data=d, no_mes=(d.month == ref.month), hoje=(d == hoje))
        dias.append(info)

    # Próximos 6 cultos a partir de hoje
    limite = hoje + timedelta(days=120)
    fut = {e.data: e for e in Escala.objects.filter(data__range=(hoje, limite))}
    proximos = []
    for i in range(121):
        d = hoje + timedelta(days=i)
        info = escala_do_dia(d, fut.get(d))
        if info["culto"]:
            info.update(data=d, hoje=(d == hoje))
            proximos.append(info)
            if len(proximos) == 6:
                break

    contexto = {
        "ref": ref,
        "mes_anterior": (ref - timedelta(days=1)).replace(day=1),
        "mes_seguinte": (ref + timedelta(days=32)).replace(day=1),
        "dias": dias,
        "proximos": proximos,
        "conhecidos": _nomes_conhecidos(),
        "texto_whatsapp": _texto_whatsapp(ref, overrides),
    }
    return render(request, "louvor/escala.html", contexto)


def _voltar(d):
    return redirect(f"{reverse('louvor:escala')}?mes={d:%Y-%m}")


@login_required
@require_POST
def salvar_dia(request):
    """Salva quem canta em um dia (só o editor logado)."""
    try:
        d = date.fromisoformat(request.POST.get("data", ""))
    except ValueError:
        return HttpResponseBadRequest("Data inválida")

    nomes = [n.strip() for n in request.POST.get("nomes", "").split(",") if n.strip()]
    obs = request.POST.get("obs", "").strip()[:200]

    base = padrao_do_dia(d)
    igual_ao_padrao = (base is not None and nomes == base[0] and obs == base[1]) or (
        base is None and not nomes and not obs
    )
    if igual_ao_padrao:
        Escala.objects.filter(data=d).delete()
    else:
        Escala.objects.update_or_create(
            data=d, defaults={"nomes": ", ".join(nomes)[:300], "obs": obs}
        )
    messages.success(request, "Salvo ✔")
    return _voltar(d)


@login_required
@require_POST
def restaurar_padrao(request):
    """Apaga a alteração manual do dia e volta à escala padrão."""
    try:
        d = date.fromisoformat(request.POST.get("data", ""))
    except ValueError:
        return HttpResponseBadRequest("Data inválida")
    Escala.objects.filter(data=d).delete()
    messages.success(request, "Voltou ao padrão")
    return _voltar(d)