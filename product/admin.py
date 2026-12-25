from django.contrib import admin
from .models import Category, Product, Review

class ReviewInline(admin.TabularInline):
    model = Review
    extra = 1

class ProductAdmin(admin.ModelAdmin):
    inlines = [ReviewInline]
    search_fields = ['title']
    list_filter = ['price', 'category']
    list_display = ['title', 'price', 'category', "created_at"]
    list_editable = ['price']
    readonly_fields = ["created_at"]

admin.site.register(Category)
admin.site.register(Product, ProductAdmin)
