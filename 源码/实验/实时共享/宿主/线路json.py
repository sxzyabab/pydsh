'所有者 HTTP 和中继读取共用的 JSON 正文，以及不带填充的 base64url 别名'
from __future__ import annotations
from ....宿主.web服务器 import 桥接响应
from ....基础设施.通用工具 import 紧凑json编码 as 编码json
from ....基础设施.通用工具 import 字节转base64url,base64url转字节
__all__=['构造json响应','是记录','读json正文','编码base64网址','解码base64网址']

def 构造json响应(正文:object,状态:int)->object:
    '用所有者路由的内容类型回答一帧 JSON'
    return 桥接响应(编码json(正文).encode('utf-8'),状态,{'content-type':'application/json; charset=utf-8'})

def 是记录(候选:object)->bool:
    '普通对象。数组不是'
    return isinstance(候选,dict)

def 读json正文(请求:object)->object:
    '读 JSON 正文。没有或坏了就没有值'
    try:
        return 请求.json()
    except Exception:
        return None

def 编码base64网址(数据:bytes)->str:
    '字节转base64url的别名'
    return 字节转base64url(数据)

def 解码base64网址(文本:str)->bytes:
    'base64url转字节的别名'
    return base64url转字节(文本)
