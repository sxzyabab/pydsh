from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span,text
lazy from ....ui_基础界面组件 import 具名图标
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_基础界面组件 import 披露前导
lazy from ....ui_基础界面组件 import 披露行样式模块 as 披露模块,披露行样式表 as 披露样式
lazy from ....ui_基础界面组件 import 文字闪烁样式模块 as 闪烁模块,文字闪烁所有样式 as 闪烁样式
lazy from ..视图与流程.上下文体 import 正文画法,所有样式 as 上下文体样式
lazy from ..视图与流程.渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_上下文注入行 import 样式模块,所有样式 as 注入样式

__all__=['系统提示行','系统提示节点视图','所有样式']

所有样式=[*注入样式,*披露样式,*闪烁样式,*上下文体样式]#复用上下文正文的样式


@数据类(frozen=True)
class 系统提示规格:
    '系统提示只读形状。text 缺席为空串，update 为真时标题写更新。'
    文本:str=''
    更新过:bool=False


class 系统提示规格读取:
    '系统提示份额的归一'
    @staticmethod
    def 读系统提示规格(属性:dict)->系统提示规格:
        '份额只在这里读一次'
        原文本=属性['text'] if 'text' in 属性 else None
        文本=原文本 if type(原文本) is str else ''
        更新过=bool(属性.get('update'))
        return 系统提示规格(文本=文本,更新过=更新过)


class 系统提示行(组件):
    '完整系统提示。展开后用同一套不透明上下文正文'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#提示文本从节点数据来

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，开合留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False

    def 规格源(自身)->dict:
        '交给 读系统提示规格 的那一份。节点视图覆盖这里'
        return 自身.属性

    def 渲染(自身)->object:
        '头里是标题，展开后接正文'
        规格=系统提示规格读取.读系统提示规格(自身.规格源())
        子=[自身.计算头(规格,自身.打开)]
        if 自身.打开:
            子.append(div({
                'class':'body',
                'data-dsh-css':样式模块,
                'data-system-prompt-body':'',
            },*正文画法.不透明体(
                None,
                None,
                None,
                [{'type':'text','text':规格.文本}],
                None,
            )))
        return div({
            'class':'root','data-dsh-css':样式模块,
            'data-open':'true' if 自身.打开 else None,
        },*子)

    def 计算头(自身,规格:系统提示规格,打开:bool)->object:
        '图标、标题与箭头'
        前导=披露前导(打开,not 打开,具名图标.浏览16({}),None,'chevron')
        题='系统提示词更新' if 规格.更新过 else '系统提示词'
        行=div({
            'class':'row',
            'data-dsh-css':披露模块,
            'data-disclosure-row':'',
            'role':'button',
            'tabIndex':0,
            'aria-expanded':'true' if 打开 else 'false',
            '被点击时':自身.切换,
            '键按下时':自身.键按下,
        },
            前导,
            span({'class':'root','data-dsh-css':闪烁模块},
                span({
                    'class':'root title',
                    'data-dsh-css':披露模块,
                },text(题))))
        return div({
            'class':'header',
            'data-dsh-css':披露模块,
            'data-disclosure-header':'',
        },行)

    def 切换(自身,事件:object=None):
        '翻转开合'
        自身.打开=not 自身.打开
        自身.刷新()

    def 键按下(自身,事件:object):
        '回车和空格也切换'
        if 事件 == None:
            return
        键=事件.key
        if 键!='Enter' and 键!=' ':
            return
        if 事件.preventDefault != None:
            事件.preventDefault()
        自身.切换()


class 系统提示节点视图(系统提示行):
    '系统提示键'

    def 规格源(自身)->dict:
        '从节点数据里取出文本与更新标记'
        属性=自身.属性
        节点=属性['node'] if 'node' in 属性 and type(属性['node']) is dict else {}
        数据=节点['data'] if 'data' in 节点 and type(节点['data']) is dict else {}
        return {
            'text':数据['text'] if 'text' in 数据 else None,
            'update':数据['update'] if 'update' in 数据 else None,
        }
