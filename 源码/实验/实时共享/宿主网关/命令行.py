'进程入口。宿主用标准输入交命令，工人用标准输出交事件'
from __future__ import annotations
lazy import json
lazy import sys
lazy import threading
lazy from .工人 import 跑网关工人
__all__=['要求工人通道']

def 要求工人通道(有通道:bool):
    '没有通道就不能当工人跑。有通道时按一行一个 JSON 交谈'
    if not 有通道:
        raise RuntimeError('Liveshare 网关需要所有者工人的进程间通道')
    队列=__import__('queue').Queue()
    def 读取标准输入():
        for 输入行 in sys.stdin:
            文本=输入行.strip()
            if 文本=='':
                continue
            队列.put(json.loads(文本))
        队列.put(None)
    threading.Thread(target=读取标准输入,daemon=True).start()
    def 发送(事件:dict):
        sys.stdout.write(json.dumps(事件,ensure_ascii=False)+'\n')
        sys.stdout.flush()
    跑网关工人(发送,队列.get)
