'模型列表编辑器的渲染块：目录行与候选对话框'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,input,label,li,p,section,span,ul
if 仅类型检查:
    from .模型列表编辑器组件 import 模型列表编辑
    from .模型设置规格 import 模型列表规格
lazy from ..ui_基础界面组件 import 图标
lazy from .模型表行 import 模型行
lazy from .编辑器页脚 import 样式模块

__all__=['模型列表','候选对话框','候选空态','候选清单']


class 模型列表(section):
    '目录头、每一行、添加钮与失败说明'

    def __init__(自身,状态:模型列表编辑,规格:模型列表规格):
        状态.读目录(规格)
        题子=[span({'class':'modelCatalogTitle','data-dsh-css':样式模块},
            '模型目录')]
        #已覆盖时标题旁注明正在用适配器默认模型
        if 规格.已覆盖 is not None:
            注文='正在使用适配器默认模型'
            if 规格.已覆盖 is True:
                注文='已自定义模型目录'
            题子.append(span(
                {'class':'modelCatalogMeta','data-dsh-css':样式模块},注文))
        头子=[div({'class':'modelCatalogHeading','data-dsh-css':样式模块},
            *题子)]
        if 规格.已覆盖 is True and 规格.重置 is not None:
            复属性={
                'type':'button',
                'class':'linkButton',
                'data-dsh-css':样式模块,
                '被点击时':状态.点击_恢复按钮,
            }
            if 规格.禁用 is True:
                复属性['disabled']=True
            头子.append(button(复属性,'恢复默认模型'))
        可问=规格.探询.可问()
        取属性={
            'type':'button',
            'class':'linkButton',
            'data-dsh-css':样式模块,
        }
        if 规格.禁用 is True or 状态.忙 is True or 可问 is False:
            取属性['disabled']=True
        if 规格.探询阻挡 != None:
            取属性['title']=规格.探询阻挡
        elif 可问 is False:
            取属性['title']='请先填写 API 地址，再获取。'
        取属性['被点击时']=状态.点击_选择按钮
        头子.append(button(
            取属性,'正在询问提供商…' if 状态.忙 is True else '获取可用模型'))
        子=[div({'class':'modelListHead','data-dsh-css':样式模块},*头子)]
        行节点=[]
        序号=0
        for 行 in 规格.模型列表.行列:
            行节点.append(模型行(状态.计算行属性(规格,行,序号)))
            序号=序号+1
        if len(行节点)==0:
            子.append(p({'class':'modelEmpty','data-dsh-css':样式模块},
                '模型选择器中将不显示任何模型；目录外 ID 仍可直接发送。'))
        else:
            子.append(div({'class':'modelList','data-dsh-css':样式模块},
                *行节点))
        加属性={
            'type':'button',
            'class':'addModelButton',
            'data-dsh-css':样式模块,
            '被点击时':状态.点击_添加按钮,
        }
        if 规格.禁用 is True:
            加属性['disabled']=True
        加子=[]
        加图=图标('plus-16',{'size':14})
        if 加图 is not None:
            加子.append(加图)
        加子.append('添加模型')
        子.append(button(加属性,*加子))
        if 状态.失败 is not None:
            子.append(p({'class':'error','data-dsh-css':样式模块},状态.失败))
        super().__init__({
            'class':'modelCatalog',
            'data-dsh-css':样式模块,
            'aria-label':'模型目录',
        },*子)


class 候选对话框(div):
    '候选对话框整棵。勾选与查询都在这一块里，随卡片一起换'

    def __init__(自身,状态:模型列表编辑):
        可见=状态.可见候选()
        #主体两种形状：没有匹配给一句话，否则逐项列复选框
        体子=[候选工具条(状态,可见,状态.全选着(可见))]
        if len(可见)==0:
            体子.append(候选空态())
        else:
            体子.append(候选清单(状态,可见))
        体=div({'class':'body','data-dsh-css':'modal'},*体子)
        脚=div({'class':'footer','data-dsh-css':'modal'},
            候选按钮('取消',False,状态.关候选),
            候选按钮('添加所选',False,状态.采纳候选))
        头子=[div({'class':'title','data-dsh-css':'modal'},
            '选择要添加的模型')]
        头子.append(button({
            'type':'button',
            'class':'close',
            'data-dsh-css':'modal',
            '被点击时':状态.关候选,
        },'关闭'))
        super().__init__({'class':'root','data-dsh-css':'modal'},
            div({'class':'mask','data-dsh-css':'modal','aria-hidden':'true'}),
            div({
                'class':'dialog fetchDialog',
                'data-dsh-css':'modal',
                'role':'dialog',
                'aria-modal':'true',
                'tabindex':'-1',
                'aria-label':'选择要添加的模型',
            },
                div({'class':'content','data-dsh-css':'modal'},
                    div({'class':'header','data-dsh-css':'modal'},*头子),
                    div({'class':'description','data-dsh-css':'modal'},
                        '以下是模型提供商的可用模型，勾选要添加的模型。'),
                    体,
                    脚,
                ),
            ),
        )


class 候选工具条(div):
    '搜索框与全选钮'

    def __init__(自身,状态:模型列表编辑,可见:tuple,全选:bool):
        搜属性={
            'class':'input candidateSearch',
            'data-dsh-css':样式模块,
            'type':'search',
            'value':状态.查询,
            'placeholder':'搜索模型',
            'aria-label':'搜索模型',
            '输入中时':状态.改查询,
        }
        super().__init__({'class':'candidateToolbar','data-dsh-css':样式模块},
            input(搜属性),
            候选按钮('取消全选' if 全选 is True else '全选',len(可见)==0,
                状态.切可见,附加类=''),
        )


class 候选空态(p):
    '没有匹配时给一句话'

    def __init__(自身):
        super().__init__(
            {'class':'candidateEmpty','data-dsh-css':样式模块,
             'role':'status'},
            '没有匹配的模型。',
        )


class 候选清单(ul):
    '逐项列复选框'

    def __init__(自身,状态:模型列表编辑,可见:tuple):
        行节点=[]
        for 项 in 可见:
            标识=项['id'] if 'id' in 项 else None
            名称=项['name'] if 'name' in 项 else None
            名文=标识 if 标识 is not None else ''
            题文=名称 if 名称 is not None else 名文
            行节点.append(li(
                {'class':'candidate','data-dsh-css':样式模块},
                label(
                    {'class':'candidateLabel','data-dsh-css':样式模块},
                    input(状态.计算勾属性(标识)),
                    span(
                        {'class':'candidateId','data-dsh-css':样式模块,
                         'title':题文},
                        名文,
                    ),
                ),
            ))
        super().__init__({'class':'candidateList','data-dsh-css':样式模块},
            *行节点)


class 候选按钮(button):
    '候选框里的一颗次级按钮'

    def __init__(自身,文本:str,禁用:bool,按下:可调用,附加类:str|None=None):
        属性={
            'type':'button',
            'class':'secondaryButton',
            'data-dsh-css':样式模块,
            '被点击时':按下,
        }
        if 附加类 != None and 附加类!='':
            属性['class']='secondaryButton '+附加类
        if 禁用 is True:
            属性['disabled']=True
        super().__init__(属性,文本)
