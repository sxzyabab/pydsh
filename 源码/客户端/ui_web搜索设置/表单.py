'网页搜索设置的表单暂存与凭据状态。模型是共享数据，动作由共享函数完成'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..ui_基础界面组件 import (
    设置表单模型,字段规格,密钥规格,
)
lazy from ...凭据.凭据 import 凭证工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '网页搜索命名空间','默认密钥引用','密钥字段','设置表单变了','凭据状态','网页搜索表单',
    '读表单','刷新凭据','注入','拆表单',
]

网页搜索命名空间='web-search-deepseek'
默认密钥引用='DEEPSEEK_API_KEY'
密钥字段='apiKey'
设置表单变了='ui-settings-form/changed'#共享设置表单模型.变了 广播，暂存与重读都叫它


@dataclass(frozen=True)
class 凭据状态:
    '这一页看到的凭据引用、是否已配置、是否可写'
    引用:str
    已配置:bool
    可写:bool


@dataclass
class 网页搜索表单:
    '一个命名空间的暂存与凭据状态'
    模型:设置表单模型
    作用域:object
    上下文:object
    凭据:凭据状态
    退订:可调用|None

    def 读(自身)->dict:
        '这一轮的设置快照'
        return 读表单(自身)

    @classmethod
    def 新建(类,作用域:object,上下文:上下文)->网页搜索表单:
        '绑定命名空间与凭据域，暂存与重读订阅跟着模型走'
        表单=类(
            模型=None,
            作用域=作用域,
            上下文=上下文,
            凭据=凭据状态(引用='',已配置=False,可写=True),
            退订=None,
        )

        def 写密钥(值:str)->bool:
            '把暂存密钥交给凭据域，再回读宿主是否持有'
            表单.上下文.credentials.设置(凭证工具.凭证引用(引用于(作用域.已接受值())),值)
            读凭据(表单)
            return 表单.凭据.已配置

        表单.模型=设置表单模型.新建(
            上下文,
            作用域,
            [字段规格.文本字段('baseURL'),字段规格.数字字段('maxUses')],
            [密钥规格.只写字段(密钥字段,写密钥)],
        )

        def 作用域变化():
            '作用域发布后重读凭据'
            读凭据(表单)
        表单.退订=上下文.configForms.订变化(作用域变化)
        读凭据(表单)
        return 表单


def 引用于(取值:object)->str:
    '本节点名的凭据引用。没写或空串时用提供方默认'
    声明=None
    if isinstance(取值,dict):
        声明=取值.get('apiKeyEnv')
    if isinstance(声明,str) and len(声明)>0:
        return 声明
    return 默认密钥引用


def 读表单(表单:网页搜索表单)->dict:
    '外壳叠上接口地址、搜索次数、密钥草稿和徽章。渲染期算一次，不缓存'
    模型=表单.模型
    凭据=表单.凭据
    return {
        **模型.外壳(),
        'baseURL':模型.字段('baseURL'),
        'maxUses':模型.字段('maxUses'),
        'apiKey':模型.字段(密钥字段),
        'apiKeyConfigured':凭据.已配置,
        'apiKeyWritable':凭据.可写,
    }


def 读凭据(表单:网页搜索表单):
    '按当前引用询问凭据域。引用已经变了的应答丢掉'
    模型=表单.模型
    引用=引用于(模型.作用域.已接受值())
    if 引用!=表单.凭据.引用:
        表单.凭据=凭据状态(引用=引用,已配置=False,可写=True)
        模型.变了()
    try:
        描述=表单.上下文.credentials.描述(凭证工具.凭证引用(引用))
    except Exception:
        return
    if 引用!=引用于(模型.作用域.已接受值()):
        return
    已配=描述.已配置
    可写=描述.可写
    if 已配==表单.凭据.已配置 and 可写==表单.凭据.可写:
        return
    表单.凭据=凭据状态(引用=引用,已配置=已配,可写=可写)
    模型.变了()


def 刷新凭据(表单:网页搜索表单,引用:object):
    '宿主报告本页正在看的引用变了，再读一次'
    if 引用!=表单.凭据.引用:
        return
    读凭据(表单)


def 注入(表单:网页搜索表单)->dict:
    '槽位登记用的表单对象，以及四个表单动作'
    return {'表单':表单,**表单.模型.动作()}


def 拆表单(表单:网页搜索表单):
    '释放重读订阅与表单暂存'
    退订=表单.退订
    表单.退订=None
    if 退订 is not None:
        退订()
    表单.模型.拆除()
