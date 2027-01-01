from django.http import JsonResponse

from ..services import tasks
from ..services.problem import Problem
from .http import api, no_content


@api("GET", "POST")
def collection(request):
    """GET every task. POST creates one."""
    if request.method == "POST":
        return JsonResponse(tasks.create(request.user, request.json), status=201)
    return JsonResponse({"tasks": [tasks.task_json(task) for task in tasks.all_tasks(request.user)]})


@api("PUT", "DELETE")
def task(request, task_id):
    if request.method == "DELETE":
        tasks.remove(request.user, task_id)
        return no_content()
    return JsonResponse(tasks.change(request.user, task_id, request.json))


@api("PUT")
def done(request, task_id):
    """Mark a task as done or not done."""
    if not isinstance(request.json.get("done"), bool):
        raise Problem("`done` must be true or false.")
    return JsonResponse(tasks.set_done(request.user, task_id, request.json["done"]))
