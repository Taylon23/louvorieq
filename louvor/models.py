from django.db import models

# ---------------------------------------------------------------------------
# ESCALA PADRÃO
# Chave = dia da semana do Python (0=segunda ... 2=quarta, 4=sexta, 6=domingo).
# Lista = 1ª, 2ª, 3ª, 4ª e 5ª ocorrência daquele dia dentro do mês.
# Cada item = (lista de nomes, observação). Lista vazia = "a definir".
# Para mudar o padrão, edite aqui.
# ---------------------------------------------------------------------------
PADRAO = {
    2: [  # quarta-feira
        (["Flávio"], ""),
        (["Pastora Jeane"], ""),
        (["Flávio"], ""),
        (["Dan"], ""),
        ([], ""),
    ],
    4: [  # sexta-feira
        (["Pastora Jeane"], ""),
        (["Flávio"], ""),
        (["Pastora Jeane"], ""),
        (["Dan", "Flávio"], ""),
        ([], ""),
    ],
    6: [  # domingo
        (["Flávio"], ""),
        (["Pastora Jeane"], ""),
        (["Dan"], ""),
        (["Pastora Jeane", "Flávio"], "revezamento"),
        ([], ""),
    ],
}


class Escala(models.Model):
    """Alteração manual de um dia. Se não existir registro, vale o PADRAO."""

    data = models.DateField(unique=True)
    nomes = models.CharField(
        max_length=300, blank=True, help_text="Separe os nomes por vírgula"
    )
    obs = models.CharField("observação", max_length=200, blank=True)

    class Meta:
        ordering = ["data"]
        verbose_name = "escala do dia"
        verbose_name_plural = "escalas dos dias"

    def __str__(self):
        return f"{self.data:%d/%m/%Y}: {self.nomes or 'a definir'}"

    def lista_nomes(self):
        return [n.strip() for n in self.nomes.split(",") if n.strip()]


def padrao_do_dia(d):
    """Devolve (nomes, obs) do padrão para a data, ou None se não é dia de culto."""
    ocorrencias = PADRAO.get(d.weekday())
    if ocorrencias is None:
        return None
    nomes, obs = ocorrencias[(d.day - 1) // 7]
    return list(nomes), obs


def escala_do_dia(d, override=None):
    """Combina padrão + alteração manual (override) de um dia."""
    if override is not None:
        return {
            "culto": True,
            "nomes": override.lista_nomes(),
            "obs": override.obs,
            "editado": True,
        }
    base = padrao_do_dia(d)
    if base is None:
        return {"culto": False, "nomes": [], "obs": "", "editado": False}
    return {"culto": True, "nomes": base[0], "obs": base[1], "editado": False}