from app.rag import search
from app.chat_service import answer

print("=== search 直接检索 ===")
chunks = search("快速排序的时间复杂度")
print("命中", len(chunks), "个 chunk")
for c in chunks[:2]:
    print("-", c["text"][:80])

print()
print("=== 明确指向资料的问题 ===")
r = answer("我上传的资料里，快速排序是谁提出的？")
print("need_retrieval:", r["need_retrieval"], "| is_generic:", r["is_generic"])
print("sources:", len(r["sources"]))
print("answer:", r["answer"][:400])
