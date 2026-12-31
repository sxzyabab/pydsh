'提问卡共用的草稿形状、存储读取与描述渲染'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import re
lazy from dataclasses import dataclass
lazy from pywebbridge.元素 import button,div,footer,h2,header,p,span,text,textarea
lazy from ..ui_基础界面组件 import (
    描边图标集,
    具名图标,
)
lazy from ..ui_基础界面组件 import 样式_Markdown文本
lazy from ..ui_基础界面组件 import 定稿渲染器
lazy from ..ui_基础界面组件 import 视图描述器
lazy from ..ui_基础界面组件 import 按钮
lazy from .样式_提问撰写器 import 样式模块
lazy from .约定.槽位 import 倒计时,提问问题

__all__=[
    '标签展示','草稿项','存储进度','提问图标按钮',
    '推荐后缀','代码标签',
    '解析推荐标签','等待句','读存储项','读存储进度','提问流渲染',
]

推荐后缀=re.compile(r'\s*(?:\((?:recommended|推荐)\)|（(?:recommended|推荐)）)\s*$',re.I)

代码标签=frozendict({
    'copyLabel':'复制',
    'copiedLabel':'复制成功',
})


class 提问图标按钮(button):
    '问题卡上的圆形图标按钮。翻页与收起关闭共用'
    def __init__(自身,标签:str|None=None,按下:可调用|None=None,禁用:bool=False,子:object=None):
        属性={'type':'button','class':'iconButton','data-dsh-css':样式模块}
        if 标签 is not None:
            属性['aria-label']=标签
        if 按下 is not None:
            属性['被点击时']=按下
        if 禁用:
            属性['disabled']=True
        列=[]
        if 子 is not None:
            列=list(子) if type(子) in (list,tuple) else [子]
        super().__init__(属性,*列)


@dataclass(frozen=True)
class 标签展示:
    '一个选项标签的展示形态。推荐标记只影响展示，选中后送出的仍是原文'
    标签:str
    推荐:bool


@dataclass(frozen=True)
class 草稿项:
    '一道题的草稿。选择是选项原文标签'
    选择:tuple
    自定义:str
    跳过:bool

    def 作存储项(自身)->dict:
        '写进存储的形状。这些键名就是持久化格式，不能改'
        return {
            'selected':list(自身.选择),
            'custom':自身.自定义,
            'skipped':自身.跳过,
        }


@dataclass(frozen=True)
class 存储进度:
    '存储里这一条草稿。等待 缺席表示还没选过等待处置'
    题号:int
    草稿:tuple
    等待:str|None

def 解析推荐标签(标签:str)->标签展示:
    '拆掉末尾的推荐标记。选中后送出的仍是原来的标签'
    if 推荐后缀.search(标签) is None:
        return 标签展示(标签=标签,推荐=False)
    return 标签展示(标签=推荐后缀.sub('',标签),推荐=True)


def 等待句(倒计时:倒计时)->str:
    '倒计时或暂停。秒数按剩余毫秒向上取整'
    秒=int((倒计时.剩余毫秒+999)/1000)
    if 秒<0:
        秒=0
    if 倒计时.在走:
        return str(秒)+' 秒后继续工作'
    return '已暂停 · 剩余 '+str(秒)+' 秒'


def 读存储项(值:object)->草稿项|None:
    '一条存储里的草稿。字段不齐就返回 None，整条进度跟着作废'
    if type(值) is not dict:
        return None
    if 'selected' not in 值 or type(值['selected']) is not list:
        return None
    if 'custom' not in 值 or type(值['custom']) is not str:
        return None
    if 'skipped' not in 值 or type(值['skipped']) is not bool:
        return None
    选择=[]
    for 项 in 值['selected']:
        if type(项) is not str:
            return None
        选择.append(项)
    return 草稿项(选择=tuple(选择),自定义=值['custom'],跳过=值['skipped'])


def 读存储进度(值:object,题数:int)->存储进度|None:
    '''存储里这一条草稿只在这里读一次。
    值不是 dict、题号不是整数、草稿条数与题数不符、等待不是已知值时都返回 None，
    调用方按没有草稿处理。'''
    if type(值) is not dict:
        return None
    题号=值['index'] if 'index' in 值 else None
    if type(题号) is not int or 题号<0 or 题号>=题数:
        return None
    草稿=值['drafts'] if 'drafts' in 值 else None
    if type(草稿) is not list or len(草稿)!=题数:
        return None
    等待=None
    if 'wait' in 值:
        等待=值['wait']
        if 等待 is not None and 等待!='editing' and 等待!='waiting':
            return None
    项表=[]
    for 项 in 草稿:
        一条=读存储项(项)
        if 一条 is None:
            return None
        项表.append(一条)
    return 存储进度(题号=题号,草稿=tuple(项表),等待=等待)


class 提问流渲染:
    '逐题卡片的描述渲染。状态、提交与动作留在 提问流'

    def 计算头(自身)->object:
        '眉题、标题，以及倒计时、慢慢回答、收起和关闭'
        #眉题和题干先摆在左边
        问题=自身.问题
        帽=[]
        if 问题.眉题 is not None:
            帽.append(div({'class':'eyebrow','data-dsh-css':样式模块},
                text(问题.眉题)))
        帽.append(h2({'class':'title','data-dsh-css':样式模块,'id':自身.标题标识()},
            text(问题.题干)))

        #倒计时、继续、已回答，以及收起和关闭摆在右边
        子=[]
        倒计时=自身.快照.倒计时
        if 倒计时 is not None and 自身.快照.等待态 not in ('waiting','editing','continued'):
            子.append(span({'class':'waitStatus','data-dsh-css':样式模块},
                text(等待句(倒计时))))
            子.append(按钮(
                '慢慢回答',
                变体='outline',
                附加类='waitButton',
                按下=自身.点击_慢慢答按钮,
                额外属性={'data-dsh-css':样式模块},
            ))
        if 自身.快照.状态=='continued':
            子.append(span({'class':'waitStatus','data-dsh-css':样式模块},
                text('已继续工作，仍可回答')))
        if 倒计时 is not None and 自身.快照.等待态 in ('waiting','editing'):
            子.append(span({'class':'waitStatus','data-dsh-css':样式模块},
                text('会一直等你回答')))
        if 自身.审阅中:
            子.append(span({'class':'waitStatus','data-dsh-css':样式模块},
                text('已回答')))
        子.append(卡片图标按钮(
            '展开问题卡片' if 自身.收起 else '收起问题卡片',
            自身.切换收起,
            自身.忙碌,
            具名图标.上chevron14({}) if 自身.收起 else 描边图标集.下箭头({}),
            展开态=False if 自身.收起 else True,
        ))
        子.append(卡片图标按钮(
            '收起问题面板，可从工具调用重新打开' if 自身.待答.dismissal=='hide' else '放弃整组问题',
            自身.收起流,
            自身.忙碌,
            描边图标集.关闭描边({'size':15}),
            None,
        ))
        return header({'class':'header','data-dsh-css':样式模块},
            div({'class':'headingBlock','data-dsh-css':样式模块},*帽),
            div({'class':'headerActions','data-dsh-css':样式模块},*子))

    def 计算体(自身)->object:
        '问题细节、选项与自定义输入'
        问题=自身.问题
        草稿=自身.草稿[自身.下标]
        子=[]
        细节=自身.计算细节()
        if 细节 is not None:
            子.append(div({'class':'detail','data-dsh-css':样式模块},细节))
        子.append(自身.计算选项(问题,草稿))
        return div({
            'class':'body',
            'data-dsh-css':样式模块,
        },*子)

    def 计算细节(自身)->object|None:
        '问题细节的 Markdown。内容全部来自份额，每轮直接摊成描述'
        文=自身.问题.细节
        if 文 is None:
            return None
        return div({
            'class':'markdown',
            'data-dsh-css':样式_Markdown文本.样式模块,
        },*视图描述器.描述视图(定稿渲染器.定稿渲染(文,代码标签)))

    def 计算选项(自身,问题:提问问题,草稿:草稿项)->object:
        '选项一次建成，外加自定义行或成块输入'
        #每个选项一次建成按钮
        选项子=[]
        序=0
        for 选项 in 问题.选项:
            选中=选项.标签 in 草稿.选择
            展示=解析推荐标签(选项.标签)
            钮类='option'
            if 选中 and not 问题.多选:
                钮类='option optionSelected'
            钮属性={
                'type':'button',
                'class':钮类,
                'data-dsh-css':样式模块,
                'role':'checkbox' if 问题.多选 else 'radio',
                'aria-checked':'true' if 选中 else 'false',
                'aria-label':展示.标签,
                '被点击时':自身.点击_选项(选项.标签),
                '键按下时':自身.选项按键,
            }
            if 自身.锁定:
                钮属性['disabled']=True
            前缀=计算选项前缀(问题,选中,序)
            行子=[span({'class':'optionLabel','data-dsh-css':样式模块},
                text(展示.标签))]
            if 展示.推荐:
                行子.append(span({'class':'badge','data-dsh-css':样式模块},
                    text('推荐')))
            if 选项.说明 is not None:
                行子.append(span({
                    'class':'description',
                    'data-dsh-css':样式模块,
                },text(选项.说明)))
            文=span({'class':'optionCopy','data-dsh-css':样式模块},
                span({'class':'optionLine','data-dsh-css':样式模块},*行子))
            选项子.append(button(钮属性,前缀,文))
            序=序+1

        #审阅里被跳过的题加一句；有选项时自定义跟在行后
        if 自身.审阅中 and 草稿.跳过:
            选项子.append(p({'class':'reviewNote','data-dsh-css':样式模块},
                text('这道问题当时被跳过。')))
        有选项=len(问题.选项)>0
        显示自定义=not 自身.审阅中 or 草稿.自定义!=''
        if 显示自定义 and 有选项:
            行类=['customRow']
            if 草稿.自定义!='':
                行类.append('customRowActive')
            if not 问题.多选 and len(草稿.选择)>0:
                行类.append('customRowYielded')
            标记=计算自定义标记(问题,草稿)
            选项子.append(div({'class':' '.join(行类),'data-dsh-css':样式模块},
                标记,自身.计算答案字段('inline',草稿)))
        elif 显示自定义:
            选项子.append(自身.计算答案字段('block',草稿))
        return div({
            'class':'options',
            'data-dsh-css':样式模块,
            'role':'group' if 问题.多选 else 'radiogroup',
        },*选项子)

    def 计算答案字段(自身,变体:str,草稿:草稿项)->object:
        '镜子和答案框同占一格，高度由镜子决定。两样都由这一轮的草稿直接算'
        根类='field customInline' if 变体=='inline' else 'field customBlock'
        框属性={
            'class':'fieldInput',
            'data-dsh-css':样式模块,
            'rows':1,
            'placeholder':'输入你的答案',
            '输入中时':自身.改自定义,
            '键按下时':自身.自定义按键,
        }
        if 自身.锁定:
            框属性['disabled']=True
        return div({'class':根类,'data-dsh-css':样式模块},
            div({'class':'fieldMirror','data-dsh-css':样式模块,'aria-hidden':'true'},
                text(草稿.自定义+'\n')),
            textarea(框属性,text(草稿.自定义)))

    def 计算脚(自身)->object:
        '翻页、反馈，以及跳过和下一题。只读卡没有送出按钮'
        #上一题、进度、下一题和反馈先放上
        上=提问图标按钮('上一题',自身.上一题,
            禁用=自身.下标==0 or 自身.忙碌 is not None,子=具名图标.左chevron14({}))
        最后=自身.下标==len(自身.问题列表)-1
        下=提问图标按钮('下一题',自身.下一题,
            禁用=最后 or 自身.忙碌 is not None,子=具名图标.右chevron14({}))
        反馈文=自身.反馈文()
        反馈属性={
            'class':'feedback',
            'data-dsh-css':样式模块,
            'role':'status',
        }
        if 反馈文=='':
            反馈=div(反馈属性)
        else:
            反馈=div(反馈属性,text(反馈文))
        脚子=[
            div({'class':'pager','data-dsh-css':样式模块},
                上,
                span({'class':'progress','data-dsh-css':样式模块},
                    text(str(自身.下标+1)+' / '+str(len(自身.问题列表)))),
                下),
            反馈,
        ]

        #还在答才放跳过和送出
        if not 自身.审阅中:
            跳钮=按钮(
                '跳过',
                变体='outline',
                禁用=自身.忙碌 is not None,
                按下=自身.跳过,
            )
            if 自身.忙碌=='answer':
                文='正在提交…'
            elif 最后:
                文='提交'
            else:
                文='下一题'
            禁用=自身.忙碌 is not None or not 自身.已答(自身.草稿[自身.下标])
            if 最后 and not 自身.可提交:
                禁用=True
            进钮=按钮(
                文,
                变体='primary',
                禁用=禁用,
                按下=自身.继续,
            )
            脚子.append(div({'class':'footerActions','data-dsh-css':样式模块},
                跳钮,进钮))
        return footer({'class':'footer','data-dsh-css':样式模块},*脚子)

    def 反馈文(自身)->str:
        '这一轮要显示的那句话。没有就是空串'
        return '' if 自身.错误 is None else 自身.错误


class 卡片图标按钮(button):
    '问题卡上的圆形图标按钮。收起与关闭共用'

    def __init__(自身,标签:str,按下:可调用,忙碌:object,子:object,展开态:bool|None):
        属性={
            'type':'button',
            'class':'iconButton',
            'data-dsh-css':样式模块,
            'aria-label':标签,
            'title':标签,
            '被点击时':按下,
        }
        if 展开态 is not None:
            属性['aria-expanded']='true' if 展开态 else 'false'
        if 忙碌 is not None:
            属性['disabled']=True
        super().__init__(属性,子)


def 计算选项前缀(问题:提问问题,选中:bool,序:int)->object:
    '多选是勾选框，单选是序号'
    if not 问题.多选:
        return span({'class':'number','data-dsh-css':样式模块},
            text(str(序+1)))
    框={'class':'checkbox','data-dsh-css':样式模块,'aria-hidden':'true'}
    if 选中:
        框['class']='checkbox checkboxChecked'
        return span(框,描边图标集.勾描边({'size':12}))
    return span(框)


def 计算自定义标记(问题:提问问题,草稿:草稿项)->object:
    '多选的自定义也用勾选框，单选用铅笔'
    if not 问题.多选:
        return span({
            'class':'number',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        },具名图标.编辑16({'size':12}))
    框={'class':'checkbox','data-dsh-css':样式模块,'aria-hidden':'true'}
    if 草稿.自定义!='':
        框['class']='checkbox checkboxChecked'
        return span(框,描边图标集.勾描边({'size':12}))
    return span(框)
