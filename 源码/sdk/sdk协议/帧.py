'换行分隔的 NDJSON 帧。SDK 与 ACP 按同一规则切行'
from __future__ import annotations
lazy from json import dumps as 编码
lazy from ...基础设施.通用工具 import 重载运算符

__all__=['ndjson帧工具','换行帧解码器']

class ndjson帧工具:
    '把一条消息收成 NDJSON 行'

    @staticmethod
    def 编码ndjson行(消息:object)->str:
        '一条紧凑 JSON 加换行。非 ASCII 原样保留；NaN 与无穷直接报错，与仓库紧凑 JSON 一致'
        return 编码(消息,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n'


class 换行帧解码器:
    '按换行切分。空行丢掉，没见到换行的尾部留在缓冲里'
    def __init__(自身):
        '缓冲从空开始'
        自身._缓冲=b''#尚未成行的字节

    @重载运算符('<<')
    def 推入(自身,数据块:object)->list:
        '喂入文本或字节，返回这一轮已经完整、去掉空白后非空的行'
        if isinstance(数据块,str):
            追加=数据块.encode('utf-8')
        else:#memoryview 等先收成字节，再与文本块同一套切分
            追加=bytes(数据块)
        自身._缓冲+=追加
        行列表=[]
        while True:#一块里可能有多行；上游 drainLines 只认换行符
            换行位置=自身._缓冲.find(b'\n')
            if 换行位置<0:
                break
            原始=自身._缓冲[:换行位置]
            自身._缓冲=自身._缓冲[换行位置+1:]
            文本=原始.decode('utf-8').strip()#strip 同时去掉行尾回车
            if 文本=='':
                continue
            行列表.append(文本)
        return 行列表

    def 结束(自身)->list:
        'ACP 在 readline 循环结束后调用，把没有换行的最后一行交出去'
        if len(自身._缓冲)==0:
            return []
        文本=自身._缓冲.decode('utf-8').strip()
        自身._缓冲=b''#清空后避免再交一次
        if 文本=='':
            return []
        return [文本]
