import time

t = time.time()
from app.llm import get_embed_model

model = get_embed_model()
vec = model.encode(["测试文本"])
print("维度:", len(vec[0]), "加载+编码耗时:", round(time.time() - t, 1), "秒")
