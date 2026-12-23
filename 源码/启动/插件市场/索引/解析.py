'把取回的索引正文解码、解析并按格式 1 校验；调用线程等到解析结束'
from __future__ import annotations
import json,threading
from ....工具.插件市场索引 import 索引解析,市场索引错误

__all__=['解析索引正文','在线程解析索引']

class 解析结算:
    '线程里的解析结果或异常'
    def __init__(自身):
        自身.结果=None
        自身.错误=None

def 解析索引正文(正文:bytes,网址:str)->dict:
    '严格 UTF-8 解码后解析 JSON 并校验。失败时 path 为 $ 或违规值的 JSON 路径'
    try:
        文本=正文.decode('utf-8')#非法字节抛 UnicodeDecodeError
    except UnicodeDecodeError:
        return {'ok':False,'path':'$','reason':'must be UTF-8','message':'must be UTF-8'}#比对用原文
    try:
        文档值=json.loads(文本)
    except json.JSONDecodeError as 错误:
        理由='must be JSON: '+错误.msg#诊断原样
        return {'ok':False,'path':'$','reason':理由,'message':理由}
    try:
        return {'ok':True,'index':索引解析.解析市场索引(文档值,网址)}
    except 市场索引错误 as 错误:
        return {'ok':False,'path':错误.path,'reason':错误.reason,'message':错误.message}

def 在线程解析索引(正文:object,网址:object)->dict:
    '在守护线程里解析，调用线程等到解析结束。正文必须是字节，网址必须是字符串'
    if not isinstance(正文,(bytes,bytearray)) or not isinstance(网址,str):#调用约定
        raise RuntimeError('索引解析请求格式错误')
    结算=解析结算()
    完成=threading.Event()

    def 跑():
        '线程体'
        try:
            结算.结果=解析索引正文(bytes(正文),网址)
        except Exception as 错误:
            结算.错误=错误
        finally:
            完成.set()

    threading.Thread(target=跑,daemon=True).start()
    完成.wait()
    if 结算.错误 is not None:
        raise 结算.错误
    return 结算.结果
