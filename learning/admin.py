from django.contrib import admin
from .models import Strand, Section, Question

# Register your models so they appear in the /admin/ panel
admin.site.register(Strand)
admin.site.register(Section)
admin.site.register(Question)
# Register your models here.
