"""Render the public Django pages for Netlify's static hosting."""

import os
from pathlib import Path, PurePosixPath
from shutil import copy2, copytree

import django
from django.conf import settings
from django.test import RequestFactory
from django.urls import resolve, reverse


ROOT = Path(__file__).resolve().parent.parent
PUBLIC_PAGES = (
    "home", "home2", "about", "news", "contact", "shop", "page404", "cart",
    "checkout", "singlenews", "singleproduct",
)


def setup_django():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "frutika.settings")
    # Only the catalog is read. The SQLite file itself stays outside dist.
    settings.DATABASES["default"]["NAME"] = (ROOT / "db.sqlite3").as_uri() + "?mode=ro"
    django.setup()


def render_page(name):
    url = reverse(name)
    view = resolve(url)
    request = RequestFactory().get(url)
    request.netlify_export = True
    response = view.func(request, *view.args, **view.kwargs)
    if response.status_code != 200:
        raise RuntimeError(f"Could not render {url}: HTTP {response.status_code}")
    return response.content


def copy_storefront_assets(publish_dir):
    from index.models import logo, monthlydeal, product

    copytree(ROOT / "static", publish_dir / "static", dirs_exist_ok=True)

    media_root = ROOT / "media"
    for items in (product.objects.all(), monthlydeal.objects.order_by("pk")[:1], logo.objects.all()):
        for image_name in items.values_list("image", flat=True):
            image = PurePosixPath(image_name)
            if not image_name or image.is_absolute() or ".." in image.parts:
                raise ValueError(f"Invalid catalog image path: {image_name!r}")
            source = (media_root / image).resolve()
            if not source.is_relative_to(media_root):
                raise ValueError(f"Catalog image is outside the media directory: {image_name!r}")
            destination = publish_dir / "media" / image
            destination.parent.mkdir(parents=True, exist_ok=True)
            copy2(source, destination)


def main():
    setup_django()
    publish_dir = ROOT / "dist"
    for name in PUBLIC_PAGES:
        destination = publish_dir / reverse(name).strip("/") / "index.html"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(render_page(name))

    (publish_dir / "404.html").write_bytes(render_page("page404"))
    copy_storefront_assets(publish_dir)


if __name__ == "__main__":
    main()
