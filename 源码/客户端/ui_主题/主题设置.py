from __future__ import annotations
import re
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 枚举字段,整数字段,字符串字段,字段 as 模式字段
from ...配置.配置 import 页面策略
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '主题偏好表','主题设置命名空间','主题偏好字段','字号字段','默认偏好',
    '字号最小','字号最大','默认字号','字体角色','字号规格','字体族字段',
    '默认字号表','默认字体族','字体族变量','字号模式','主题设置模式',
    '是否字号','规范化字体族',
    '易失','配置','主题设置插件',
]

主题偏好表=('light','dark','system')
主题设置命名空间='ui-theme'
主题偏好字段='preference'
字号字段='fontSize'
默认偏好='system'
字号最小=10
字号最大=22
默认字号=14
字体角色=('text','code','terminal')


@数据类(frozen=True)
class 字号档:
    '一个字体角色的字号字段、CSS 变量和上下限'
    字段:str
    变量:str
    最小:int
    最大:int
    默认:int


字号规格={
    'text':字号档(字段=字号字段,变量='--dsh-content-font-size',最小=字号最小,最大=字号最大,默认=默认字号),
    'code':字号档(字段='codeFontSize',变量='--dsh-code-font-size',最小=10,最大=16,默认=11),
    'terminal':字号档(字段='terminalFontSize',变量='--dsh-terminal-font-size',最小=10,最大=20,默认=13),
}
字体族字段={
    'text':'textFontFamily',
    'code':'codeFontFamily',
    'terminal':'terminalFontFamily',
}
默认字号表={
    'text':字号规格['text'].默认,
    'code':字号规格['code'].默认,
    'terminal':字号规格['terminal'].默认,
}
默认字体族={'text':'','code':'','terminal':''}
通用字体族={
    'serif','sans-serif','monospace','cursive','fantasy','system-ui','ui-serif','ui-sans-serif',
    'ui-monospace','ui-rounded','emoji','math','fangsong','-apple-system','blinkmacsystemfont',
}
去掉字体名杂质=re.compile('["\'\\\\<>\x00-\x1f\x7f]')

def 字体族变量(角色:str)->str:
    '该角色的字体列表写到这个 CSS 变量，排在内置栈前面'
    return '--dsh-font-family-'+角色

def 字号模式(规格:字号档)->整数字段:
    '该角色字号的整数 px 模式'
    return 整数字段(最小=规格.最小,最大=规格.最大,默认值=规格.默认)

主题设置模式={
    主题偏好字段:枚举字段(*主题偏好表,默认值=默认偏好),
    字号字段:字号模式(字号规格['text']),
    字号规格['code'].字段:字号模式(字号规格['code']),
    字号规格['terminal'].字段:字号模式(字号规格['terminal']),
    字体族字段['text']:字符串字段(默认值=''),
    字体族字段['code']:字符串字段(默认值=''),
    字体族字段['terminal']:字符串字段(默认值=''),
}

def 是否字号(角色:str,像素:object)->bool:
    '该角色范围内的整数 px 才接受'
    if isinstance(像素,bool) or not isinstance(像素,int):
        return False
    规格=字号规格[角色]
    return 像素>=规格.最小 and 像素<=规格.最大

def 规范化字体族(值:str)->str:
    '逗号分隔；去掉引号与控制字符；非通用族加重引号。没有名字时返回空串'
    名表=[]
    for 名 in 值.split(','):
        名=去掉字体名杂质.sub('',名)
        名=re.sub(r'\s+',' ',名).strip()
        if 名=='':
            continue
        if 名.lower() in 通用字体族:
            名表.append(名)
        else:
            名表.append('"'+名+'"')
    return ', '.join(名表)

def 易失(字段:模式字段)->模式字段:
    '标记该字段运行中可更新'
    字段.meta={'volatile':True}
    return 字段

配置={
    'preference':易失(枚举字段(*主题偏好表,默认值=默认偏好)),
    'fontSize':易失(字号模式(字号规格['text'])),
    'codeFontSize':易失(字号模式(字号规格['code'])),
    'terminalFontSize':易失(字号模式(字号规格['terminal'])),
    'textFontFamily':易失(字符串字段(默认值='')),
    'codeFontFamily':易失(字符串字段(默认值='')),
    'terminalFontFamily':易失(字符串字段(默认值='')),
}

class 主题设置插件:
    '关掉设置自动呈现。页面由 pywebbridge 画，不往旧文档注入启动脚本'
    依赖=[]
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 接线(子上下文:上下文):
            '有 settings 时关掉自动呈现'
            def 挂()->可调用:
                'auto:false 绑到本纤程'
                return 子上下文.settings.登记页面策略(页面策略(False),上下文.纤程)
            子上下文.副作用(挂)
        上下文.依赖启动(['settings'],接线)

