from __future__ import annotations
lazy import threading
lazy from threading import Thread as 线程
lazy from ..配置 import 表格上限
lazy from ..异常 import (
    表格过大,
    表格超时,
    表格打不开,
    表格预览错误,
)
lazy from .工作者 import 工作者入口
lazy from .模型 import 不支持特性表
__all__=['解析excel']

def 解析excel(字节:bytes,格式:str,上限:表格上限,信号:object)->dict:
    '在一次性线程里解析，拷贝保留的预览缓冲'
    if len(字节)>上限.最大字节:
        raise 表格过大()
    盒={'ok':None}
    完成=threading.Event()
    def 跑():
        '在线程里解析，完成后放开等待'
        盒.update(工作者入口(bytes(字节),格式,上限))
        完成.set()
    线=线程(target=跑,daemon=True)
    线.start()
    秒=上限.超时毫秒/1000
    if not 完成.wait(秒):
        raise 表格超时()
    if 盒.get('ok') and 有效预览(盒.get('value')):
        return 盒['value']
    错误=盒.get('错误')
    if isinstance(错误,表格预览错误):
        raise 错误
    raise 表格打不开()

def 有效预览(值:object)->bool:
    '有工作表、非负缺结果，且特性都在已知表里'
    if not isinstance(值,dict) or 'sheets' not in 值 or 'missingResults' not in 值:
        return False
    缺=值['missingResults']
    if type(缺) is bool or type(缺) is not int or 缺<0:
        return False
    特性=值.get('unsupportedFeatures')
    if not isinstance(特性,list):
        return False
    for 项 in 特性:
        if 项 not in 不支持特性表:
            return False
    表=值['sheets']
    if not isinstance(表,list) or len(表)==0:
        return False
    for 页 in 表:
        if not isinstance(页,dict) or not isinstance(页.get('name'),str):
            return False
        if not isinstance(页.get('celldata'),list):
            return False
    return True
