'刷新后按会话和页标识找回上次打开的任务。记忆留在这一份实例上'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from ....工具.值 import 解析数据类,字段
lazy from .任务标签目标 import 任务标签目标

__all__=['任务标签绑定','任务页档','任务页条目']


@解析数据类(错误=TypeError)
class 任务页档:
    '右栏一张签的身份：签号、种类与内容标识。种类或内容标识对不上就不是同一页'
    签号:str=字段(键名='id')
    种类:str=字段(键名='kind')
    内容标识:str=字段(键名='contentId')

    @classmethod
    def 从页面(类,页:dict)->任务页档:
        '按页的三字段造一份档'
        return 类.解析({
            'id':页['id'],'kind':页['kind'],'contentId':页['contentId'],})


@数据类(frozen=True)
class 任务页条目:
    '一页记住的任务：页身份加上它当时看的会话与任务'
    页:任务页档
    目标:任务标签目标


class 任务标签绑定:
    '进程内的任务页绑定。活动页标识用来在写入时丢掉已经关掉的页'

    def __init__(自身,活动页标识:可调用|None=None):
        '记下活动页查询与这一窗口的记忆'
        自身.活动页标识=活动页标识
        自身.记忆={}

    def 读取(自身,会话标识:str,页:dict)->任务标签目标|None:
        '种类或内容标识对不上就当没有'
        条目=自身.记忆.get(会话标识,{}).get(页['id'])
        if 条目 is None:
            return None
        if 条目.页.种类!=页['kind'] or 条目.页.内容标识!=页['contentId']:
            return None
        return 条目.目标

    def 丢掉不配(自身,会话标识:str,页:dict):
        '读完之后再删种类对不上的条目'
        条目=自身.记忆.get(会话标识,{}).get(页['id'])
        if 条目 is None:
            return
        if 条目.页.种类==页['kind'] and 条目.页.内容标识==页['contentId']:
            return
        自身.忘记(会话标识,页)

    def 写入(自身,会话标识:str,页:dict,目标:任务标签目标):
        '记下这一页正在看的任务'
        条目=dict(自身.记忆.get(会话标识,{}))
        条目[页['id']]=任务页条目(页=任务页档.从页面(页),目标=目标)
        自身.落定(会话标识,条目)

    def 忘记(自身,会话标识:str,页:dict):
        '任务已经不在，删掉这一页的条目'
        条目=dict(自身.记忆.get(会话标识,{}))
        if 页['id'] in 条目:
            del 条目[页['id']]
        自身.落定(会话标识,条目)

    def 清空(自身):
        '放下这一窗口的缓存'
        自身.记忆={}

    def 落定(自身,会话标识:str,条目:dict):
        '非空的活动页名单会丢掉已经关掉的页。空文档整格删掉'
        活动=None
        if 自身.活动页标识 is not None:
            活动=自身.活动页标识(会话标识)
        if 活动 is None or len(活动)==0:
            留下=条目
        else:
            留下={}
            for 页标识,值 in 条目.items():
                if 页标识 in 活动:
                    留下[页标识]=值
        if len(留下)==0:
            自身.记忆.pop(会话标识,None)
        else:
            自身.记忆[会话标识]=留下
