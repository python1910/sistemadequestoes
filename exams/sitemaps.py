from django.contrib.sitemaps import Sitemap
from .models import Questao


class QuestaoSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Questao.objects.filter(revisada=True)

    def lastmod(self, obj):
        return obj.data_atualizacao

    def location(self, obj):
        return obj.get_absolute_url()
