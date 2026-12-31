from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span,text
lazy from ....ui_基础界面组件 import 结构化块
lazy from ....ui_基础界面组件 import Markdown文本
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_渲染器 import 页面节点工具
lazy from ...markdown标签 import 标签表
lazy from .推理行 import 推理行
lazy from ..视图与流程.渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_助手Markdown import 样式模块,所有样式

__all__=['助手Markdown','所有样式']


@数据类(frozen=True)
class 助手块:
    '已归一的正文块。种类为 text、reasoning、image 或 json；图片是附件组，json 的载荷是原块。'
    种类:str='text'
    文本:str=''
    流式:bool=False
    图片:tuple=()
    载荷:object=None


@数据类(frozen=True)
class 助手规格:
    '一轮助手正文的只读形状。reasoning 与 response 各自筛块，tool-call 不画；图片并到第一处，因为图片槽一页只挂一份。'
    块表:tuple=()
    流式:bool=False
    中断:bool=False
    可见:bool=True
    停止:bool=False
    推理隐:bool=False
    翻译:object=None
    渲染槽:object=None
    载图:object=None
    呈现:object=None
    提及:object=None


class 助手规格读取:
    '一轮助手正文份额的归一'
    @staticmethod
    def 读助手规格(属性:dict)->助手规格:
        '份额只在这里读一次，渲染只读字段'
        #先收块表、流式、中断和槽
        原块表=属性['blocks'] if 'blocks' in 属性 else None
        块表=原块表 if type(原块表) is list else []
        流式=bool(属性.get('streaming'))
        中断=bool(属性.get('interrupted'))
        组部分=属性['groupPart'] if 'groupPart' in 属性 else None
        翻译=属性['t'] if 't' in 属性 else None
        if not callable(翻译):
            翻译=None
        渲染槽=属性['renderSlot'] if 'renderSlot' in 属性 else None
        呈现=属性['呈现'] if '呈现' in 属性 else None

        #按组部分筛块，连续图片并到第一处，tool-call 丢掉
        目标=[]
        有非推理=False
        图块序=None
        下标=0
        while 下标<len(块表):
            块=块表[下标]
            if type(块) is not dict:
                下标+=1
                continue
            种类=块['kind'] if 'kind' in 块 else None
            if 组部分=='reasoning' and 种类!='reasoning':
                下标+=1
                continue
            if 组部分=='response' and 种类=='reasoning':
                下标+=1
                continue
            if 种类=='text':
                原文本=块['text'] if 'text' in 块 else None
                目标.append(助手块(
                    种类='text',
                    文本=原文本 if type(原文本) is str else '',
                    流式=流式,
                ))
            elif 种类=='reasoning':
                原文本=块['text'] if 'text' in 块 else None
                if type(原文本) is str and 原文本.strip()!='':
                    目标.append(助手块(
                        种类='reasoning',
                        文本=原文本,
                        流式=流式 and 下标==len(块表)-1,
                    ))
            elif 种类=='image':
                组=[块]
                while 下标+1<len(块表):
                    下一个=块表[下标+1]
                    if type(下一个) is not dict:
                        break
                    if 'kind' not in 下一个 or 下一个['kind']!='image':
                        break
                    下标+=1
                    组.append(块表[下标])
                附件=tuple(项['attachment'] if 'attachment' in 项 else None for 项 in 组)
                if 图块序 is None:
                    图块序=len(目标)
                    目标.append(助手块(种类='image',图片=附件))
                else:
                    旧=目标[图块序]
                    目标[图块序]=助手块(种类='image',图片=旧.图片+附件)
            elif 种类=='tool-call':
                下标+=1
                continue
            else:
                目标.append(助手块(
                    种类='json',
                    载荷=块['block'] if 'block' in 块 else None,
                ))
            下标+=1

        #推理和工具调用以外还有块，才算有正文
        for 块 in 块表:
            if type(块) is not dict:
                continue
            种类=块['kind'] if 'kind' in 块 else None
            if 种类 not in ('reasoning','tool-call'):
                有非推理=True
                break

        #流式、中断或有正文才可见
        可见=流式 or 中断 or 有非推理
        停止=中断 and (组部分 is None or 组部分=='response' or not 有非推理)
        return 助手规格(
            块表=tuple(目标),
            流式=流式,
            中断=中断,
            可见=可见,
            停止=停止,
            推理隐=bool(属性.get('reasoningHidden')),
            翻译=翻译,
            渲染槽=渲染槽 if callable(渲染槽) else None,
            载图=属性.get('loadImage') if 'loadImage' in 属性 else None,
            呈现=呈现,
            提及=属性['mentions'] if 'mentions' in 属性 else None,
        )


class 助手Markdown(组件):
    '推理披露和回复 Markdown 放在同一壳里'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#正文块从节点数据来，父级重刷不带着子级走

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)

    def 子组件(自身)->tuple:
        '一段一块，标识按块序号。块种类变了，渲染器按类换掉那一格'
        规格=助手规格读取.读助手规格(自身.属性)
        行=[]
        for 序,块 in enumerate(规格.块表):
            if 块.种类=='text':
                行.append(('行'+str(序),Markdown文本,自身.文字属性(块,规格)))
            elif 块.种类=='reasoning':
                行.append(('行'+str(序),推理行,自身.推理属性(块,规格)))
            elif 块.种类=='json':
                行.append(('行'+str(序),结构化块,自身.未知块属性(块)))
        return tuple(行)

    def 渲染(自身)->object:
        '正文壳。图片由图片槽直接交节点，停止标记接在末尾'
        规格=助手规格读取.读助手规格(自身.属性)
        子=[]
        for 序,块 in enumerate(规格.块表):
            if 块.种类=='image':
                子.extend(自身.要图片(块,规格))
                continue
            坑=自身.取坑('行'+str(序))
            if 坑 != None:
                子.append(坑)
        if 规格.停止:
            子.append(span({
                'class':'stopped',
                'data-dsh-css':样式模块,
            },text('已停止')))
        return div({
            'class':'root','data-dsh-css':样式模块,
            'data-streaming':'true' if 规格.流式 else None,
            'hidden':True if not 规格.可见 else None,
        },div({'class':'body','data-dsh-css':样式模块},*子))

    def 文字属性(自身,块:助手块,规格:助手规格)->dict:
        'Markdown 的一份份额'
        return {
            'text':块.文本,
            'streaming':块.流式,
            'labels':标签表.markdown标签(规格.翻译),
            'fileMentions':规格.提及,
        }

    def 推理属性(自身,块:助手块,规格:助手规格)->dict:
        '推理行的份额'
        翻译=规格.翻译
        if not callable(翻译):
            def 翻译(键:str,参数:object=None)->str:
                '没有文字表时返回键'
                return 键

        return {
            'text':块.文本,
            'running':块.流式,
            '呈现':规格.呈现,
            'renderSlot':规格.渲染槽,
            't':翻译,
            'reasoningHidden':规格.推理隐,
        }

    def 要图片(自身,块:助手块,规格:助手规格)->list:
        '图片槽给的一组节点，槽缺席时留一个空位'
        槽=规格.渲染槽
        if not callable(槽):
            return [span({})]
        图列=[{'attachment':图} for 图 in 块.图片]
        产出=槽('conversation.chat.message.images',{
            'images':图列,
            'loadImage':规格.载图,
            'align':'start',
        })
        节点=页面节点工具.收集节点(产出)
        if len(节点)==0:
            return [span({})]
        return 节点

    def 未知块属性(自身,块:助手块)->dict:
        'JSON 块的份额，截断脚写总字符数'
        def 截断(总:int)->str:
            '截断脚'
            return '… 已截断，共 '+str(总)+' 字符'

        return {
            'label':'未知内容块',
            'payload':块.载荷,
            'truncatedLabel':截断,
        }
