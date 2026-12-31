'DeepSeek 导出里的图片条目：按对话挑出、解压并交给附件服务'
from __future__ import annotations
lazy import re
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...附件.附件 import 保存图像附件,图像附件引用
lazy from .压缩包 import 导出遍
lazy from .异常 import 导入已停止,说明文本工具
if 仅类型检查:
    from threading import Event as 事件门闩
    from .压缩包 import 导出条目信息
    from .异常 import 导出条目错误
__all__=[
    '图像结局','已存图片结局','未存图片结局','已存图片','已存图片表',
    '图像工具','图像遍',
]

图像条目=re.compile(r'^chat_sessions/([^/]+)_files/[^/]+\Z')
图像文件标识=re.compile(
    r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}[_-]',
    re.IGNORECASE,
)
图像媒体表={
    '.png':'image/png',
    '.jpg':'image/jpeg',
    '.jpeg':'image/jpeg',
    '.webp':'image/webp',
    '.gif':'image/gif',
}


class 图像结局:
    '一遍图片处理里一条图片条目的结局。按子类区分已存与未存'


@数据类(frozen=True)
class 已存图片结局(图像结局):
    '图片已经存进附件服务，引用可以写进会话'
    引用:图像附件引用


@数据类(frozen=True)
class 未存图片结局(图像结局):
    '图片没有存下，原因是写进日志的说明'
    原因:str


@数据类(frozen=True)
class 已存图片:
    '一次转换可用的一张已存图片：导出文件标识与附件引用'
    文件标识:str
    引用:图像附件引用


@数据类(frozen=True)
class 已存图片表:
    '一次转换可用的已存图片对照表，按导出文件标识查找'
    条目:tuple

    def 取引用(自身,文件标识:str)->图像附件引用|None:
        '这个导出文件标识对应的附件引用；没有就是 None'
        for 条目 in 自身.条目:
            if 条目.文件标识==文件标识:
                return 条目.引用
        return None

    def 附件块(自身,文件标识:str)->dict|None:
        '这条图片在会话日志里的内容块；没有这张图时没有结果。会话日志是落盘边界'
        引用=自身.取引用(文件标识)
        if 引用 is None:
            return None
        return {'type':'image','attachment':引用.转字典()}


class 图像工具:
    '图片条目名到对话标识、媒体类型与显示名的纯解析'

    @staticmethod
    def 解析条目对话标识(名称:str)->str|None:
        '图片条目名里的对话标识'
        匹配=图像条目.fullmatch(名称)
        if 匹配 is None:
            return None
        return 匹配.group(1)

    @staticmethod
    def 解析条目媒体类型(名称:str)->str|None:
        '按扩展名认图片。不认识就没有结果'
        点位置=名称.rfind('.')
        if 点位置<0:
            return None
        return 图像媒体表.get(名称[点位置:].lower())

    @staticmethod
    def 解析条目显示名(名称:str)->str:
        '叶子名去掉前面的文件标识。导出用标识加下划线或减号接原名'
        return 图像文件标识.sub('',名称[名称.rfind('/')+1:],count=1)


class 图像遍(导出遍):
    '一遍只解选定对话的图片。对话标识集是这一遍要收图片的对话'
    def __init__(自身,附件服务:object,停止门闩:事件门闩,对话标识集:set):
        '记下附件服务、停止门闩与选中的对话标识'
        自身.附件服务=附件服务
        自身.停止门闩=停止门闩
        自身.对话标识集=对话标识集
        自身.已存={}

    def 选择条目(自身,条目:导出条目信息)->bool:
        '不认识的扩展名只记原因，不解压'
        标识=图像工具.解析条目对话标识(条目.名称)
        if 标识 is None or 标识 not in 自身.对话标识集:
            return False
        #扩展名不认识：这一条不解压，但要在对话遍里能报到原因
        if 图像工具.解析条目媒体类型(条目.名称) is None:
            自身.已存[条目.名称]=未存图片结局('不支持的图片类型')
            return False
        return True

    def 拒绝条目(自身,条目:导出条目信息,错误:导出条目错误):
        '超限或损坏的图片记原因'
        标识=图像工具.解析条目对话标识(条目.名称)
        if 标识 is None or 标识 not in 自身.对话标识集:
            return
        自身.已存[条目.名称]=未存图片结局(说明文本工具.生成说明文本(错误))

    def 收下条目(自身,条目:导出条目信息,数据:bytes):
        '存进附件服务。失败只影响这一张'
        try:
            引用=自身.附件服务.保存图像(保存图像附件(
                数据=数据,
                媒体类型=图像工具.解析条目媒体类型(条目.名称),
                名称=图像工具.解析条目显示名(条目.名称),
            ))
            自身.已存[条目.名称]=已存图片结局(引用)
        except 导入已停止:
            raise
        except Exception as 错误:
            #停止之后附件服务抛什么都算停止，不算这一张图片的失败
            if 自身.停止门闩.is_set():
                raise 导入已停止() from 错误
            自身.已存[条目.名称]=未存图片结局(说明文本工具.生成说明文本(错误))

    def 读取结局(自身,条目名:str)->图像结局|None:
        '这条图片条目的结局；这一遍没处理过就是 None'
        return 自身.已存.get(条目名)
