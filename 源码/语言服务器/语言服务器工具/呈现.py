'`lsp` 工具的纯格式化与坐标转换'
from __future__ import annotations
lazy from urllib.parse import unquote,urlparse
lazy from ...内核.工具 import 工具参数错误
lazy from dataclasses import dataclass as 数据类
lazy from ..语言服务器 import 语言服务器位置,语言服务器操作

默认最大位置数=100
默认最大结果字符数=16000

__all__=[
    '语言服务器操作列表','默认最大位置数','默认最大结果字符数','工具查询输入',
    '坐标校验工具','结果限制工具','编码分隔工具','文件路径工具','网址工具',
]

语言服务器操作列表=list(语言服务器操作)


@数据类(frozen=True)
class 工具查询输入:
    '工具参数校验后的查询输入。工作区根由执行时补上'
    操作:str
    文件路径:str
    位置:语言服务器位置


class 坐标校验工具:
    '模型一基坐标校验'

    @staticmethod
    def 校验一基坐标(坐标值:object,名称:str)->int:
        '模型坐标从 1 开始。排除布尔'
        if isinstance(坐标值,bool) or isinstance(坐标值,int) is False or 坐标值<1:
            raise 工具参数错误([名称+' 必须是正整数（从 1 起算）'])
        return 坐标值


class 结果限制工具:
    '按字符上限截断工具结果'

    @staticmethod
    def 限制结果(文本:str,最大字符:int,种类:str)->str:
        '完整结果含截断说明本身，按字符计'
        if len(文本)<=最大字符:
            return 文本
        标记='\n… '+种类+' truncated (limit '+str(最大字符)+' characters).'
        if len(标记)>=最大字符:#说明本身就超过上限
            return 标记[:最大字符]
        return 文本[:最大字符-len(标记)]+标记


class 编码分隔工具:
    'file URL 路径里编码后的分隔符'

    @staticmethod
    def 含编码分隔(路径名:str,含反斜杠:bool)->bool:
        '编码后的路径分隔符按文件 URL 规则拒绝'
        小写=路径名.lower()
        位置=0
        while 位置<len(小写):
            位置=小写.find('%',位置)
            if 位置<0 or 位置+2>=len(小写):
                return False
            片段=小写[位置:位置+3]
            if 片段=='%2f' or (含反斜杠 and 片段=='%5c'):#%2f / %5c 是编码后的分隔符
                return True
            位置+=1
        return False


class 网址工具:
    '解析工具结果里的 URI 文本'

    @staticmethod
    def 解析网址(文本:str)->object:
        '非法 URL 没有地址'
        try:
            地址=urlparse(文本)
        except ValueError:
            return None
        if 地址.scheme=='':#相对引用没有地址
            return None
        return 地址


class 文件路径工具:
    '把 file URL 收成绝对路径'

    @staticmethod
    def 解析文件路径(地址:object,视窗:bool)->str|None:
        '按执行世界解码 file URL，畸形则没有路径'
        try:
            if 视窗:
                路径名=地址.path or ''
                if 编码分隔工具.含编码分隔(路径名,True):
                    raise ValueError('encoded separator')
                解码=unquote(路径名)
                主机=地址.hostname or ''
                if 主机!='':#带主机是 UNC
                    try:
                        主机名=主机.encode('ascii').decode('idna')
                    except Exception:#不是 punycode 就保持原文
                        主机名=主机
                    路径='\\\\'+主机名+解码.replace('/','\\')
                elif len(解码)<3 or 解码[2]!=':' or not 解码[1].isalpha():
                    raise ValueError('not absolute')
                else:
                    路径=解码[1:].replace('/','\\')#file URL 的路径带前导斜杠
            else:
                if (地址.hostname or '')!='':
                    raise ValueError('host')
                路径名=地址.path or ''
                if 编码分隔工具.含编码分隔(路径名,False):
                    raise ValueError('encoded separator')
                路径=unquote(路径名)
        except Exception:#畸形转义或权限段
            return None
        if '\0' in 路径:
            return None
        return 路径
