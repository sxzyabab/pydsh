from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...配置.配置 import 页面策略,易变
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '主题偏好表','主题设置命名空间','主题偏好字段','字号字段','默认偏好',
    '字号最小','字号最大','默认字号','字体角色','字号规格','字体族字段',
    '默认字号表','默认字体族','主题设置工具','主题设置配置',
    '主题设置插件',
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

class 主题设置工具:
    '主题字号与字体族的判定和规范化'

    @staticmethod
    def 字体族变量(角色:str)->str:
        '该角色的字体列表写到这个 CSS 变量，排在内置栈前面'
        return '--dsh-font-family-'+角色

    @staticmethod
    def 是否字号(角色:str,像素:object)->bool:
        '该角色范围内的整数 px 才接受'
        if isinstance(像素,bool) or not isinstance(像素,int):
            return False
        规格=字号规格[角色]
        return 像素>=规格.最小 and 像素<=规格.最大

    @staticmethod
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


class 主题设置配置(BaseModel):
    '主题偏好、三个角色的字号与字体族。七个字段都运行中可更新'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    偏好:Annotated[Literal['light','dark','system'],易变()]=Field(默认偏好,alias=主题偏好字段,description='明暗偏好')
    正文字号:Annotated[int,易变()]=Field(
        字号规格['text'].默认,alias=字号字段,
        ge=字号规格['text'].最小,le=字号规格['text'].最大,description='正文的像素字号')
    代码字号:Annotated[int,易变()]=Field(
        字号规格['code'].默认,alias=字号规格['code'].字段,
        ge=字号规格['code'].最小,le=字号规格['code'].最大,description='代码的像素字号')
    终端字号:Annotated[int,易变()]=Field(
        字号规格['terminal'].默认,alias=字号规格['terminal'].字段,
        ge=字号规格['terminal'].最小,le=字号规格['terminal'].最大,description='终端的像素字号')
    正文字体:Annotated[str,易变()]=Field('',alias=字体族字段['text'],description='正文的字体族列表')
    代码字体:Annotated[str,易变()]=Field('',alias=字体族字段['code'],description='代码的字体族列表')
    终端字体:Annotated[str,易变()]=Field('',alias=字体族字段['terminal'],description='终端的字体族列表')


class 主题设置插件:
    '关掉设置自动呈现。页面由 pywebbridge 画，不往旧文档注入启动脚本'
    依赖=[]
    Config=主题设置配置

    def __init__(自身,上下文:上下文,配置值:主题设置配置):
        '记下上下文与已校验的配置'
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

