import argparse
import logging
import os
import pymysql
from uuid import uuid4
from dotenv import load_dotenv
from agent.llm import Model
from agent.session import Store
from agent.runtime import run_turn


def chat(user, session, model, store):
    store.ensure(user, session)
    while True:
        try:
            text = input(f"[{session}] > ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if text == "/exit":
            return
        if text == "/sessions":
            print(*store.sessions(user))
        elif text == "/new":
            session = uuid4().hex[:12]
            store.ensure(user, session)
        elif text.startswith("/switch "):
            target = text.split(maxsplit=1)[1]
            if target in store.sessions(user):
                session = target
            else:
                print("会话不存在")
        elif text == "/history":
            for message in store.history(user, session):
                print(message["role"], message.get("tool_calls") or message["content"])
        elif text:
            print(run_turn(user, session, text, model, store))


def identity(value):
    if not 1 <= len(value) <= 64 or value.strip() != value:
        raise argparse.ArgumentTypeError("标识长度须为 1–64 个字符，首尾不能含空白")
    return value


def main():
    load_dotenv(".env")
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    parser = argparse.ArgumentParser()
    parser.add_argument("--user", type=identity, default="demo")
    parser.add_argument("--session", type=identity, default="default")
    args = parser.parse_args()
    if not os.getenv("OPENAI_API_KEY") or not os.getenv("OPENAI_MODEL"):
        raise SystemExit("请在 .env 填写 OPENAI_API_KEY 和 OPENAI_MODEL")
    try:
        store = Store()
        try:
            chat(args.user, args.session, Model(), store)
        finally:
            store.conn.close()
    except (pymysql.MySQLError, KeyError, ValueError):
        raise SystemExit("请检查 MySQL 服务、数据库名称及 .env 配置。") from None


if __name__ == "__main__":
    main()
