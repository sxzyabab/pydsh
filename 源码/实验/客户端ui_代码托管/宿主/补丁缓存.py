'变更请求补丁的内存缓存。同一 head 与目标分支不再向托管平台读取'
from __future__ import annotations
__all__=['补丁缓存']


class 补丁缓存:
    '每个变更请求留一份补丁。总量超过上限时丢掉最久没读的'
    def __init__(自身,最大字节:int):
        '记下字节上限。更大的单份补丁不保留'
        自身.最大字节=最大字节
        自身.条目={}
        自身.顺序=[]
        自身.字节=0

    def 获取(自身,缓存键:str,版本:str)->str|None:
        '读出这份版本并把它标成最近读过。没有则 None'
        条目=自身.条目.get(缓存键)
        if 条目 is None or 条目['version']!=版本:
            return None
        自身.顺序.remove(缓存键)
        自身.顺序.append(缓存键)
        return 条目['patch']

    def 放入(自身,缓存键:str,版本:str,补丁:str):
        '用这份补丁换掉同一变更请求的旧补丁，再按上限丢掉最久没读的'
        自身._去掉(缓存键)
        字节数=len(补丁.encode('utf-8'))
        if 字节数>自身.最大字节:
            return
        自身.条目[缓存键]={'version':版本,'patch':补丁,'bytes':字节数}
        自身.顺序.append(缓存键)
        自身.字节=自身.字节+字节数
        while 自身.字节>自身.最大字节 and len(自身.顺序)>0:
            自身._去掉(自身.顺序[0])

    def _去掉(自身,缓存键:str):
        '从缓存拿掉一份'
        条目=自身.条目.pop(缓存键,None)
        if 条目 is None:
            return
        if 缓存键 in 自身.顺序:
            自身.顺序.remove(缓存键)
        自身.字节=自身.字节-条目['bytes']
