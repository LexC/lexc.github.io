"""Flask application for Alex Carvalho's single-page professional portfolio."""

from hashlib import sha256
import mimetypes
from os import fsencode
from pathlib import Path

from flask import Flask, make_response, render_template, send_from_directory
from jinja2 import StrictUndefined
from .content import (
    CONTACT, EXPERIENCE, EXPERTISE, EXPERTISE_CATEGORIES, NAVIGATION,
    GOTO_DETAILS, PROFILE, PROJECTS, PUBLICATIONS, RESEARCH, validate_content,
)

ROOT = Path(__file__).resolve().parents[2]
PREVIEW_ID = sha256(fsencode(ROOT)).hexdigest()


def create_app(testing: bool = False) -> Flask:
    """Create a local-development app that can also be frozen to static HTML."""
    validate_content()
    # Windows may register WebP as application/octet-stream.
    mimetypes.add_type("image/webp", ".webp")
    app = Flask(__name__)
    app.jinja_env.undefined = StrictUndefined
    app.config.update(TESTING=testing)
    app.config["SITE_URL"] = "https://lexc.github.io/"

    @app.get("/favicon.ico")
    def favicon():
        return app.send_static_file("favicon.ico")

    @app.get("/assets/<path:filename>")
    def assets(filename):
        """Serve the shared project images in development and static exports."""
        return send_from_directory(ROOT / "assets", filename)

    @app.get("/")
    def home():
        html = render_template(
            "index.html",
            profile=PROFILE,
            research=RESEARCH,
            navigation=NAVIGATION,
            expertise=EXPERTISE,
            experience=EXPERIENCE,
            projects=PROJECTS,
            goto_details=GOTO_DETAILS,
            publications=PUBLICATIONS,
            contact=CONTACT,
            expertise_categories=EXPERTISE_CATEGORIES,
        )
        response = make_response(html)
        response.headers["X-Portfolio-Preview"] = PREVIEW_ID
        return response

    return app

