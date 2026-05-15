from flask import Blueprint, render_template
from ..models.ontology import OBJECT_TYPES, LINK_TYPES
from ..models.repository import count_objects, count_links

views_bp = Blueprint("views", __name__)


@views_bp.route("/")
def index():
    obj_stats = {t: count_objects(t) for t in OBJECT_TYPES}
    link_stats = {t: count_links(t) for t in LINK_TYPES}
    return render_template("index.html",
                           obj_stats=obj_stats, link_stats=link_stats,
                           object_types=list(OBJECT_TYPES.keys()),
                           link_types=list(LINK_TYPES.keys()))


@views_bp.route("/graph")
def graph():
    return render_template("graph.html")


@views_bp.route("/objects/<obj_type>")
def objects_list(obj_type):
    return render_template("objects/list.html", obj_type=obj_type)


@views_bp.route("/objects/<obj_type>/<obj_id>")
def object_detail(obj_type, obj_id):
    return render_template("objects/detail.html",
                           obj_type=obj_type, obj_id=obj_id)


@views_bp.route("/objects/<obj_type>/new", methods=["GET"])
def object_new(obj_type):
    return render_template("objects/form.html",
                           obj_type=obj_type, obj=None)


@views_bp.route("/analytics")
def analytics():
    return render_template("analytics.html")


@views_bp.route("/simulation")
def simulation():
    return render_template("simulation.html")


@views_bp.route("/ai")
def ai():
    return render_template("ai.html")
