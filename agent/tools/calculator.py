import ast
import math
import operator

from pydantic import BaseModel, ConfigDict, Field
from .registry import register


class Calculation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expression: str = Field(max_length=128)


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def evaluate(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return (-1 if isinstance(node.op, ast.USub) else 1) * evaluate(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](evaluate(node.left), evaluate(node.right))
    raise ValueError("只支持数字、括号和四则运算")


@register("calculator", "计算四则运算表达式", Calculation)
def calculate(args, *_):
    try:
        result = evaluate(ast.parse(args.expression.strip(), mode="eval").body)
        if not math.isfinite(result):
            raise ValueError("计算结果超出范围")
        return {"result": result}
    except (SyntaxError, ArithmeticError):
        return {"error": "请检查表达式、数值范围和除数"}
