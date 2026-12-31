from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ....ui_基础界面组件 import Markdown文本
lazy from ....ui_基础界面组件 import 组件
lazy from ...markdown标签 import 标签表

__all__=['推理内容','默认推理体','所有样式']

所有样式=Markdown文本.__样式表__#正文的样式随子组件一起装


@数据类(frozen=True)
class 推理内容规格:
    '紧凑推理正文只读形状。text 缺席为空串，running 按 False，labels 缺席用中文标签表。'
    文本:str=''
    运行:bool=False
    标签:object=None


class 推理内容规格读取:
    '紧凑推理正文份额的归一'
    @staticmethod
    def 读推理内容规格(属性:dict)->推理内容规格:
        '份额只在这里读一次，渲染只读字段'
        原文本=属性['text'] if 'text' in 属性 else None
        文本=原文本 if type(原文本) is str else ''
        原运行=属性['running'] if 'running' in 属性 else False
        运行=bool(原运行)
        原标签=属性['labels'] if 'labels' in 属性 else None
        标签=原标签 if 原标签 is not None else 标签表.markdown标签()
        return 推理内容规格(文本=文本,运行=运行,标签=标签)


class 推理内容(组件):
    '紧凑推理正文。根不占布局，正文交给共享 Markdown'
    __样式表__=所有样式
    必需份额=('text',)

    def 子组件(自身)->tuple:
        '正文是一个受控 Markdown。紧凑档不写围栏工具栏'
        规格=推理内容规格读取.读推理内容规格(自身.属性)
        return (('正文',Markdown文本,{
            'text':规格.文本,
            'streaming':规格.运行,
            'labels':规格.标签,
            'variant':'compact',
        }),)

    def 渲染(自身)->object:
        '只放正文的坑，根不产生盒子'
        坑=自身.取坑('正文')
        子=[] if 坑 == None else [坑]
        return div({'style':'display:contents'},*子)


@数据类(frozen=True)
class 推理体规格:
    '默认推理体的只读形状。text 缺席或不是字符串时为空串，running 只认 True'
    文本:str=''
    运行:bool=False


class 推理体规格读取:
    '默认推理体份额的归一'
    @staticmethod
    def 读推理体规格(属性:dict)->推理体规格:
        '份额只在这里读一次'
        原文本=属性['text'] if 'text' in 属性 else None
        文本=原文本 if type(原文本) is str else ''
        运行=bool(属性.get('running'))
        return 推理体规格(文本=文本,运行=运行)


class 默认推理体(组件):
    '默认推理体只是再画一次官方推理内容工厂'
    必需份额=('renderFactorySlot',)

    def 渲染(自身)->object:
        '工厂画的坑原样放进描述。工厂还没登记时这一轮是空的'
        规格=推理体规格读取.读推理体规格(自身.属性)
        节点=自身.属性['renderFactorySlot']('conversation.chat.reasoning.content',{
            'text':规格.文本,
            'running':规格.运行,
        })
        return div({'style':'display:contents'}) if 节点 == None else div(
            {'style':'display:contents'},节点)
