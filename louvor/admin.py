from django.contrib import admin

from .models import Escala


@admin.register(Escala)
class EscalaAdmin(admin.ModelAdmin):
    list_display = ("data", "nomes", "obs")
    date_hierarchy = "data"