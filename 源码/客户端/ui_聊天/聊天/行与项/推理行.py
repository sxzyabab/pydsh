from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span,text
lazy from ....ui_基础界面组件 import 具名图标
lazy from ....ui_基础界面组件 import 披露前导
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_基础界面组件 import 披露行样式模块 as 披露模块,披露行样式表 as 披露样式
lazy from ....ui_基础界面组件 import 文字闪烁样式模块 as 闪烁模块,文字闪烁所有样式 as 闪烁样式
lazy from ....ui_渲染器 import 页面节点工具
lazy from ..钩子.用披露 import 披露席位工厂
lazy from ..视图与流程.渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_推理行 import 样式模块,所有样式 as 推理行样式
lazy from ..样式_无障碍 import 样式模块 as 无障碍模块,所有样式 as 无障碍样式

__all__=['推理行','所有样式']

所有样式=[*推理行样式,*披露样式,*闪烁样式,*无障碍样式]#头、正文、无障碍三张表
段落分隔=re.compile(r'\r?\n(?:[\t ]*\r?\n)+')#空行分段


class 推理行文本:
    '推理文本的分段与摘要'
    @staticmethod
    def 首行(文本:str)->str:
        '第一个换行之前'
        位=文本.find('\n')
        if 位<0:
            return 文本
        return 文本[:位]

    @staticmethod
    def 最近完成段首行(文本:str)->str:
        '流式时只展示已经写完第一行的段落'
        摘要=''
        起点=0
        for 匹配 in 段落分隔.finditer(文本):
            段尾=匹配.start()+匹配.group(0).find('\n')
            换行=文本.find('\n',起点)
            if 换行!=-1 and 换行<=段尾:
                候选=文本[起点:换行].strip()
                if 候选!='':
                    摘要=候选
            起点=匹配.end()
        换行=文本.find('\n',起点)
        if 换行!=-1:
            候选=文本[起点:换行].strip()
            if 候选!='':
                摘要=候选
        return 摘要


@数据类(frozen=True)
class 推理行规格:
    '推理行只读形状。text 缺席为空；reasoningHidden 仅 True 才显隐，流式摘要取已写完的段。'
    文本:str=''
    运行:bool=False
    摘要:str=''
    隐藏:bool=False
    呈现:object=None
    渲染槽:object=None


class 推理行规格读取:
    '推理行份额的归一'
    @staticmethod
    def 读推理行规格(属性:dict)->推理行规格:
        '份额只在这里读一次'
        原文本=属性['text'] if 'text' in 属性 else None
        文本=原文本 if type(原文本) is str else ''
        运行=bool(属性.get('running'))
        摘要=(推理行文本.最近完成段首行(文本) if 运行 else 推理行文本.首行(文本)).replace('**','')
        隐藏=bool(属性.get('reasoningHidden'))
        呈现=属性.get('呈现')
        渲染槽=属性['renderSlot'] if 'renderSlot' in 属性 else None
        if not callable(渲染槽):
            渲染槽=None
        return 推理行规格(文本=文本,运行=运行,摘要=摘要,隐藏=隐藏,
            呈现=呈现,渲染槽=渲染槽)


class 推理行(组件):
    '助手推理。收起时给一行预览，展开后走推理正文槽'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#正文与流式标记从节点数据来
    必需份额=('text',)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次。开合席位留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.席位=披露席位工厂.用披露()

    def 要预览(自身,规格:推理行规格,展开:bool)->bool:
        '收起且有摘要时，流式或策略允许才预览'
        if 展开 or 规格.摘要=='':
            return False
        呈现=规格.呈现
        if 呈现 is None:
            return 规格.运行

        def 选预览(策略:object)->bool:
            '策略是呈现快照，结算档才允许预览'
            允许=策略.结算推理预览
            return 规格.运行 or 允许

        return bool(选预览(呈现.读快照()))

    def 渲染(自身)->object:
        '运行状态与披露壳。壳上带 data-open，展开时头才吸顶'
        #运行中先放只给读屏的状态
        规格=推理行规格读取.读推理行规格(自身.属性)
        展开=自身.席位.是否展开()
        子=[]
        if 规格.运行:
            子.append(span({
                'class':'visuallyHidden',
                'data-dsh-css':无障碍模块,
                'role':'status',
            },text('运行中')))
        内子=[自身.计算头(规格,展开)]

        #展开才向推理正文槽要节点
        if 展开:
            槽=规格.渲染槽
            体=() if not callable(槽) else tuple(页面节点工具.收集节点(槽('conversation.chat.reasoning.body',{
                'text':规格.文本,
                'running':规格.运行,
            })))
            内子.append(div({
                'class':'thinkBody',
                'data-dsh-css':样式模块,
            },*体))
        内属性={'data-open':'true'} if 展开 else {}
        子.append(div(内属性,*内子))

        #根上同时标运行、展开、显隐和预览
        return div({
            'class':'root',
            'data-dsh-css':样式模块,
            'data-variant':'think',
            'data-state':'running' if 规格.运行 else 'ok',
            'data-expanded':'true' if 展开 else None,
            'data-turn-process-inline':'true' if 规格.隐藏 else None,
            'data-preview':'true' if 自身.要预览(规格,展开) else None,
        },*子)

    def 计算头(自身,规格:推理行规格,展开:bool)->object:
        '前导图标、标题、间隔点与摘要'
        前导=披露前导(展开,not 展开,具名图标.思考14({}))

        #流式摘要才加闪烁
        摘要属性={
            'class':'summary',
            'data-dsh-css':样式模块,
        }
        if 规格.运行:
            摘要属性['data-streaming']='true'
        折叠位=span({},
            span({
                'class':'separator',
                'data-dsh-css':样式模块,
                'data-shimmer-decoration':'',
                'aria-hidden':'true',
            }),
            span(摘要属性,
                span({
                    'class':'root summaryText',
                    'data-dsh-css':样式模块,
                },text(规格.摘要))))

        #这一行是按钮，运行中外壳闪
        行属性={
            'class':'row',
            'data-dsh-css':披露模块,
            'data-disclosure-row':'',
            'role':'button',
            'tabIndex':0,
            'aria-expanded':'true' if 展开 else 'false',
            '被点击时':自身.切换,
            '键按下时':自身.键按下,
        }
        壳属性={
            'class':'root',
            'data-dsh-css':闪烁模块,
        }
        if 规格.运行:
            壳属性['data-shimmer']='true'
        行=div(行属性,
            前导,
            span(壳属性,
                span({
                    'class':'root title',
                    'data-dsh-css':披露模块,
                },text('思考')),
                折叠位))
        return div({
            'class':'header',
            'data-dsh-css':披露模块,
            'data-disclosure-header':'',
        },行)

    def 切换(自身,事件:object=None):
        '翻转披露并换自己'
        自身.席位.切换()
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
