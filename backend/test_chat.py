import json
import urllib.request


def ask(msg):
    data = json.dumps({"message": msg}).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/chat",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    resp = urllib.request.urlopen(req, timeout=120)
    return json.loads(resp.read().decode("utf-8"))


print("=== 资料内问题 ===")
r1 = ask("快速排序的时间复杂度是多少？")
print("need_retrieval:", r1["need_retrieval"], "| is_generic:", r1["is_generic"])
print("answer:", r1["answer"][:300])
print("sources:", len(r1["sources"]))

print()
print("=== 无关问题 ===")
r2 = ask("今天天气怎么样？")
print("need_retrieval:", r2["need_retrieval"], "| is_generic:", r2["is_generic"])
print("answer:", r2["answer"][:200])
