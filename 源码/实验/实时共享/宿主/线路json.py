'所有者 HTTP 和中继读取共用的 JSON 正文，以及不带填充的 base64url 别名'
from __future__ import annotations
lazy from ....宿主.web服务器 import 桥接响应
lazy from ....基础设施.通用工具 import 紧凑json编码 as 编码json
lazy from ....基础设施.通用工具 import 字节转base64url,base64url转字节
__all__=['线路json工具']


class 线路json工具:
    '所有者线路上的 JSON 回答、对象判定与 base64url'
    @staticmethod
    def 构造json响应(正文:object,状态:int)->object:
        '用所有者路由的内容类型回答一帧 JSON'
        return 桥接响应(编码json(正文).encode('utf-8'),状态,{'content-type':'application/json; charset=utf-8'})

    @staticmethod
    def 是记录(候选:object)->bool:
        '普通对象。数组不是'
        return isinstance(候选,dict)

    @staticmethod
    def 读json正文(请求:object)->object:
        '读 JSON 正文。没有或坏了就没有值'
        try:
            return 请求.json()
        except Exception:
            return None

    @staticmethod
    def 编码base64网址(数据:bytes)->str:
        '字节转base64url的别名'
        return 字节转base64url(数据)

    @staticmethod
    def 解码base64网址(文本:str)->bytes:
        'base64url转字节的别名'
        return base64url转字节(文本)
