from .registry import Registry, register
from . import calculator, search
from .todo import Todo, todo

register("todo", "管理本会话待办，add 指定 content，list 查询，complete/delete 指定 id", Todo)(todo)
