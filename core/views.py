from django.shortcuts import render
from django.views.decorators.cache import never_cache

@never_cache
def service_worker(request):
    return render(request, "pwa/sw.js", content_type="application/javascript")


def manifest(request):
    return render(
        request, "pwa/manifest.webmanifest", content_type="application/manifest+json"
    )


def offline(request):
    return render(request, "core/offline.html")